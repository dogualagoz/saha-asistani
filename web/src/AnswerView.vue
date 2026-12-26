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
        {{ choice }}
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
        <p class="strength">Usta kaydı: bu makinede {{ fix.count }} kez yazıldı</p>
        <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.info.length">
    <ol class="rows">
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

  <section v-if="answer.past_fixes.length">
    <h3 class="heading">Bu makinede işe yaradı</h3>
    <ul class="rows">
      <li v-for="(fix, index) in answer.past_fixes" :key="fix.id">
        <p class="step">{{ fix.text }}</p>
        <p class="strength">Usta kaydı: bu makinede {{ fix.count }} kez işe yaradı</p>
        <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
        <div class="actions">
          <StepSources :step="fix" @open="$emit('open', $event)" />
          <RecordButton
            v-if="!saved || saved.past_fix_index === index"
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
        :saved-id="saved?.id"
        :disabled="saving"
        @save="save({ cause_index: index })"
        @undone="saved = undefined"
      />
    </template>
  </DiagnosisView>

  <section v-else-if="answer.checks.length">
    <h3 class="heading">Sırayla kontrol et</h3>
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
  padding: 1rem 1.125rem;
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
  margin-top: 0.625rem;
}

.safety li > p {
  font-weight: 600;
}

.safety :deep(.sources) {
  color: var(--warning-ink);
}

.rows > li {
  padding: 1rem 0 0.75rem;
}

.rows > li:last-child {
  padding-bottom: 0;
}

.numbered {
  display: grid;
  grid-template-columns: 1.75rem 1fr;
  column-gap: 0.75rem;
}

/* Kaynağın simgesi numaranın, yazısı adımın altına hizalanır */
.numbered .actions {
  grid-column: 1 / -1;
}

.numbered :deep(.sources button) {
  gap: 0.75rem;
}

.numbered :deep(.sources svg) {
  width: 1.75rem;
}

.number {
  display: grid;
  place-items: center;
  height: 1.75rem;
  border-radius: 50%;
  background: var(--surface);
  font-size: 0.9375rem;
  font-weight: 700;
}

.step {
  overflow-wrap: anywhere;
}

.strength {
  margin: 0.25rem 0 0.5rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.choices {
  display: grid;
  gap: 0.5rem;
  margin-top: 0.75rem;
}

.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0 0.5rem;
  min-height: 48px;
  margin-top: 0.375rem;
}

.notes {
  display: grid;
  gap: 0.75rem;
  margin-top: 0.75rem;
}

.danger {
  background: var(--alarm-soft);
}

.danger .relation {
  padding: 0;
  background: none;
}

.ban {
  margin-bottom: 0.25rem;
  color: var(--alarm);
  font-weight: 700;
}

.reason {
  margin-top: 0.375rem;
}

.reason a {
  color: var(--accent);
  font-weight: 600;
}

.nearest {
  margin-top: 1rem;
}

h4 {
  margin-bottom: 0.25rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 600;
}
</style>
