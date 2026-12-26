<script setup lang="ts">
import { computed, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import DiagnosisView from './DiagnosisView.vue'
import ManualSays from './ManualSays.vue'
import OwnRecord from './OwnRecord.vue'
import OwnStepForm from './OwnStepForm.vue'
import RecordButton from './RecordButton.vue'
import StepSources from './StepSources.vue'
import { RELATION_LABEL, saveRecord, type Answer, type Citation, type NewRecord } from './api'
import type { Result, Saved } from './conversation'

const props = defineProps<{ answer: Answer; questionsUrl: string }>()
defineEmits<{ open: [citation: Citation]; ask: [text: string]; exhausted: [] }>()

const saved = defineModel<Saved>('saved')
const results = defineModel<Result[]>('results')
const saving = ref(false)
const error = ref('')
const numbered = computed(() => props.answer.intent === 'job' && props.answer.info.length > 1)
// Bilgi sorusunda işe yarayacak bir iş yoktur. Cevabı bulunamayan soruya usta her zaman yazabilir.
const canRecord = computed(
  () => props.answer.question_id && (props.answer.intent === 'fault' || !props.answer.found),
)
// Başka bir adım işe yaradıysa kalan nedenler sorulmaz.
const diagnosis = computed(() =>
  saved.value && saved.value.cause_index === undefined ? null : props.answer.diagnosis,
)
const ownRecord = computed(
  () =>
    saved.value?.cause_index === undefined &&
    saved.value?.check_index === undefined &&
    saved.value?.past_fix_index === undefined,
)

async function save(record: NewRecord) {
  if (saving.value || !props.answer.question_id) return
  saving.value = true
  error.value = ''
  try {
    const { id } = await saveRecord(props.answer.question_id, record)
    saved.value = { id, ...record }
  } catch (reason) {
    error.value = `Kaydedilemedi. ${(reason as Error).message}`
  } finally {
    saving.value = false
  }
}
</script>

<template>
  <p v-if="answer.intent === 'other' && !answer.found">
    Makinede ne olduğunu ya da neyi merak ettiğini yaz, kılavuza ve usta kayıtlarına bakayım.
  </p>

  <section v-if="answer.choices.length">
    <h3 class="heading">Hangisi?</h3>
    <div class="choices">
      <button
        v-for="choice in answer.choices"
        :key="choice"
        type="button"
        class="chip"
        @click="$emit('ask', choice)"
      >
        {{ choice }}<AppIcon name="next" />
      </button>
    </div>
  </section>

  <section v-if="answer.safety.length" class="safety">
    <h3 class="heading"><AppIcon name="warning" />Önce güvenlik</h3>
    <ul>
      <li v-for="step in answer.safety" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.warnings.length">
    <h3 class="heading">Çözüm sayılmayan kayıtlar</h3>
    <ul class="notes">
      <li
        v-for="fix in answer.warnings"
        :key="fix.id"
        :class="['panel', { danger: fix.relation === 'unsafe' }]"
      >
        <p v-if="fix.relation === 'unsafe'" class="ban"><AppIcon name="warning" />Bunu yapma</p>
        <p class="step">{{ fix.text }}</p>
        <div class="proof">
          <p class="mono">Usta kaydı: {{ fix.count }} kez yazıldı</p>
          <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        </div>
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.info.length">
    <ol class="rows frame">
      <li v-for="(step, index) in answer.info" :key="step.text" :class="{ numbered }">
        <span v-if="numbered" class="number" aria-hidden="true">{{ index + 1 }}</span>
        <p class="step">{{ step.text }}</p>
        <div class="actions">
          <StepSources :step="step" @open="$emit('open', $event)" />
        </div>
      </li>
    </ol>
    <p v-if="answer.incomplete" class="panel">
      Bir adımı kılavuzda doğrulayamadığım için yazmadım. Başlamadan kılavuz sayfasını aç.
    </p>
  </section>

  <section
    v-if="answer.past_fixes.length"
    :class="['frame', { worked: answer.past_fixes.some((fix) => fix.relation !== 'conflicts') }]"
  >
    <div class="frame-head">
      <AppIcon name="check" />
      <h3 class="heading">Bu makinede işe yaradı</h3>
    </div>
    <ul class="rows">
      <li v-for="(fix, index) in answer.past_fixes" :key="fix.id">
        <p class="step">{{ fix.text }}</p>
        <div class="proof">
          <p class="mono">Usta kaydı: {{ fix.count }} kez işe yaradı</p>
          <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        </div>
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
        <div class="actions">
          <StepSources :step="fix" @open="$emit('open', $event)" />
          <RecordButton
            v-if="!saved || saved.past_fix_index === index"
            :relation="fix.relation"
            :saved-id="saved?.id"
            :disabled="saving"
            @save="save({ past_fix_index: index })"
            @undone="saved = undefined"
          />
        </div>
      </li>
    </ul>
  </section>

  <p v-if="answer.unsolved_count" class="panel">
    Bu arıza bu makinede daha önce {{ answer.unsolved_count }} kez kaydedildi, çözümü yazılmadı.
  </p>

  <DiagnosisView
    v-if="diagnosis"
    v-model:results="results"
    :diagnosis="diagnosis"
    :closed="saved !== undefined"
    @open="$emit('open', $event)"
    @exhausted="$emit('exhausted')"
  >
    <template #found="{ index }">
      <RecordButton
        v-if="!saved || saved.cause_index === index"
        :relation="diagnosis.causes[index]?.relation"
        :saved-id="saved?.id"
        :disabled="saving"
        @save="save({ cause_index: index })"
        @undone="saved = undefined"
      />
    </template>
  </DiagnosisView>

  <section v-else-if="answer.checks.length" class="frame">
    <div class="frame-head">
      <h3 class="heading">Sırayla kontrol et</h3>
      <p class="mono">{{ answer.checks.length }} adım</p>
    </div>
    <ol class="rows">
      <li v-for="(step, index) in answer.checks" :key="step.text" class="numbered">
        <span class="number" aria-hidden="true">{{ index + 1 }}</span>
        <p class="step">{{ step.text }}</p>
        <div class="actions">
          <StepSources :step="step" @open="$emit('open', $event)" />
          <RecordButton
            v-if="!saved || saved.check_index === index"
            :saved-id="saved?.id"
            :disabled="saving"
            @save="save({ check_index: index })"
            @undone="saved = undefined"
          />
        </div>
      </li>
    </ol>
  </section>

  <section
    v-else-if="
      answer.intent !== 'other' &&
      !answer.choices.length &&
      !answer.diagnosis &&
      (!answer.found || answer.nearest.length)
    "
  >
    <h3 class="heading">{{ answer.found ? 'Kılavuzda cevabı yok' : 'Bulamadım' }}</h3>
    <p v-if="!answer.found" class="reason">
      Kılavuzda bunun cevabını bulamadım, tahmin yürütmüyorum. Soruyu
      <a :href="questionsUrl">ustaya sorulacaklara</a> ekledim.
    </p>
    <div v-if="answer.nearest.length" class="panel nearest">
      <h4>Kılavuzdaki en yakın bölüm</h4>
      <div v-for="step in answer.nearest" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </div>
    </div>
  </section>

  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <OwnStepForm v-if="!saved && canRecord && !answer.choices.length" :saving="saving" @save="save"><slot /></OwnStepForm>
  <OwnRecord
    v-else-if="saved && ownRecord"
    :id="saved.id"
    :text="saved.own_step"
    @open="$emit('open', $event)"
    @undone="saved = undefined"
  />
</template>

<style scoped>
.safety {
  padding: 0.875rem 1rem 0.5rem;
  border: 1px solid var(--warning-line);
  border-radius: var(--radius);
  background: var(--warning);
}

.safety .heading,
.ban {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.safety .heading {
  color: var(--warning-ink);
}

.safety li {
  margin-top: 0.5rem;
}

.safety li > p {
  font-size: 1.0625rem;
  font-weight: 500;
}

.safety :deep(.sources) {
  color: var(--warning-ink);
}

.safety :deep(.tag) {
  border-color: var(--warning-line);
  background: rgb(255 255 255 / 55%);
}

.safety :deep(svg) {
  color: inherit;
}

.worked .frame-head {
  background: var(--accent-soft);
  border-color: var(--accent-line);
}

.worked {
  border-color: var(--accent-line);
}

.worked .frame-head svg {
  color: var(--accent);
}

.numbered {
  display: grid;
  grid-template-columns: 1.75rem 1fr;
  column-gap: 0.75rem;
}

/* Kaynak etiketi numaranın değil adımın altına hizalanır */
.numbered .actions {
  grid-column: 2;
}

.number {
  display: grid;
  place-items: center;
  height: 1.75rem;
  border: 1px solid var(--line-strong);
  border-radius: 7px;
  background: var(--raised);
  font-family: var(--mono);
  font-size: 0.8125rem;
  font-weight: 600;
}

.step {
  font-size: 1.0625rem;
  overflow-wrap: anywhere;
}

.proof {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 0.625rem;
  margin-top: 0.375rem;
}

.proof .mono {
  color: var(--ink-soft);
}

.choices {
  display: grid;
  gap: 0.5rem;
  margin-top: 0.625rem;
}

.choices .chip {
  justify-content: space-between;
  min-height: 52px;
  box-shadow: var(--shadow);
  font-size: 1rem;
}

.choices svg {
  width: 1rem;
  height: 1rem;
  color: var(--ink-soft);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0 0.5rem;
  min-height: 48px;
  margin-top: 0.25rem;
}

.frame + .panel {
  margin-top: 0.75rem;
}

.notes {
  display: grid;
  gap: 0.75rem;
  margin-top: 0.625rem;
}

.danger {
  border-color: var(--alarm-line);
  background: var(--alarm-soft);
}

.ban {
  margin-bottom: 0.25rem;
  color: var(--alarm);
  font-weight: 600;
}

.reason {
  margin-top: 0.25rem;
}

.reason a {
  color: inherit;
  font-weight: 600;
  text-underline-offset: 3px;
}

.nearest {
  margin-top: 0.875rem;
  padding-bottom: 0.375rem;
}

h4 {
  margin-bottom: 0.25rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 500;
}
</style>
