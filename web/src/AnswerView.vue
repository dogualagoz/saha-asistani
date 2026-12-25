<script setup lang="ts">
import { computed, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import ManualSays from './ManualSays.vue'
import OwnRecord from './OwnRecord.vue'
import OwnStepForm from './OwnStepForm.vue'
import RecordButton from './RecordButton.vue'
import StepSources from './StepSources.vue'
import { RELATION_LABEL, saveRecord, type Answer, type Citation, type NewRecord } from './api'

const props = defineProps<{ answer: Answer }>()
defineEmits<{ open: [citation: Citation] }>()

const saved = ref<NewRecord & { id: string }>()
const saving = ref(false)
const error = ref('')
const ownRecord = computed(
  () => saved.value?.check_index === undefined && saved.value?.past_fix_index === undefined,
)

async function save(record: NewRecord) {
  if (saving.value) return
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
  <section v-if="answer.safety.length" class="safety" aria-labelledby="safety">
    <h3 id="safety" class="heading"><AppIcon name="warning" />Önce güvenlik</h3>
    <ul>
      <li v-for="step in answer.safety" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.warnings.length" aria-labelledby="warnings">
    <h3 id="warnings" class="heading">Çözüm sayılmayan kayıtlar</h3>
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

  <section v-if="answer.past_fixes.length" aria-labelledby="past">
    <h3 id="past" class="heading">Bu makinede işe yaradı</h3>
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

  <section v-if="answer.checks.length" aria-labelledby="checks">
    <h3 id="checks" class="heading">Sırayla kontrol et</h3>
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

  <section v-else-if="!answer.found || answer.nearest.length">
    <h3 class="heading">{{ answer.found ? 'Kılavuzda cevabı yok' : 'Bulamadım' }}</h3>
    <p v-if="!answer.found" class="reason">
      Bu sorunun cevabı kılavuzda yok, tahmin yürütmüyorum. Soruyu ustaya sorulacaklara ekledim.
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
  <OwnStepForm v-if="!saved" :saving="saving" @save="save" />
  <OwnRecord
    v-else-if="ownRecord"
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
