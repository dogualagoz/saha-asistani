<script setup lang="ts">
import { computed, ref } from 'vue'
import OwnStepForm from './OwnStepForm.vue'
import RecordButton from './RecordButton.vue'
import SavedRecord from './SavedRecord.vue'
import StepSources from './StepSources.vue'
import { saveRecord, type Answer, type Citation, type NewRecord } from './api'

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
  <section v-if="answer.found" class="safety" aria-labelledby="safety">
    <h3 id="safety">Önce güvenlik</h3>
    <ul>
      <li v-for="step in answer.safety" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.past_fixes.length" aria-labelledby="past">
    <h3 id="past">Bu makinede işe yaradı</h3>
    <ul class="cards">
      <li v-for="(fix, index) in answer.past_fixes" :key="fix.id">
        <p>{{ fix.text }}</p>
        <p class="strength">Usta kaydı: {{ fix.count }} kez işe yaradı</p>
        <StepSources :step="fix" @open="$emit('open', $event)" />
        <RecordButton
          class="record"
          :saved-id="saved?.past_fix_index === index ? saved.id : undefined"
          :disabled="saving || !!saved"
          @save="save({ past_fix_index: index })"
          @undone="saved = undefined"
        />
      </li>
    </ul>
  </section>

  <p v-if="answer.unsolved_count" class="card">
    Bu arıza bu makinede daha önce {{ answer.unsolved_count }} kez kaydedildi, çözümü yazılmadı.
  </p>

  <section v-if="answer.checks.length" aria-labelledby="checks">
    <h3 id="checks">Sırayla kontrol et</h3>
    <ol class="cards">
      <li v-for="(step, index) in answer.checks" :key="step.text" class="numbered">
        <span class="number" aria-hidden="true">{{ index + 1 }}</span>
        <div>
          <p>{{ step.text }}</p>
          <StepSources :step="step" @open="$emit('open', $event)" />
        </div>
        <RecordButton
          class="record"
          :saved-id="saved?.check_index === index ? saved.id : undefined"
          :disabled="saving || !!saved"
          @save="save({ check_index: index })"
          @undone="saved = undefined"
        />
      </li>
    </ol>
  </section>

  <section v-else class="card">
    <h3>{{ answer.found ? 'Kılavuzda cevabı yok' : 'Bulamadım' }}</h3>
    <p v-if="!answer.found">
      Bu sorunun cevabı kılavuzda yok. Tahmin yürütmüyorum, ustana danış.
    </p>
    <template v-if="answer.nearest.length">
      <h4>Kılavuzdaki en yakın bölüm</h4>
      <div v-for="step in answer.nearest" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </div>
    </template>
  </section>

  <p v-if="error" class="error" role="alert">{{ error }}</p>
  <OwnStepForm v-if="!saved" :saving="saving" @save="save" />
  <section v-else-if="ownRecord" class="card own">
    <p>{{ saved.own_step ?? 'Arıza kaydedildi, çözümü yazılmadı.' }}</p>
    <SavedRecord :id="saved.id" @undone="saved = undefined" />
  </section>
</template>

<style scoped>
h3 {
  margin: 0 0 0.75rem;
  font: 700 1.5rem/1.1 var(--display);
}

h4 {
  margin: 1.25rem 0 0.25rem;
  font-size: 1.125rem;
}

ul,
ol {
  display: grid;
  list-style: none;
}

.safety {
  padding: 1rem;
  border: 3px solid var(--ink);
  border-radius: 6px;
  background: var(--warning);
}

.safety ul {
  gap: 1rem;
}

.safety p {
  font-weight: 600;
}

.cards {
  gap: 0.625rem;
}

.card,
.cards li {
  padding: 1rem;
  border-radius: 6px;
  background: var(--sheet);
}

.numbered {
  display: grid;
  grid-template-columns: 2.25rem 1fr;
}

.number {
  font: 700 1.75rem/0.95 var(--display);
  color: var(--paint);
}

.strength {
  color: var(--paint);
  font-weight: 600;
}

.record {
  grid-column: 1 / -1;
  margin-top: 0.875rem;
}

.own > p {
  margin-bottom: 0.75rem;
}
</style>
