<script setup lang="ts">
import { ref } from 'vue'
import OwnStepForm from './OwnStepForm.vue'
import SavedRecord from './SavedRecord.vue'
import StepSources from './StepSources.vue'
import { saveRecord, type Answer, type Citation, type NewRecord } from './api'

const props = defineProps<{ answer: Answer }>()
defineEmits<{ open: [citation: Citation] }>()

const saved = ref<NewRecord & { id: string }>()
const saving = ref(false)
const error = ref('')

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
  <template v-if="answer.found">
    <section class="safety" aria-labelledby="safety">
      <h3 id="safety">Önce güvenlik</h3>
      <ul>
        <li v-for="step in answer.safety" :key="step.text">
          <p>{{ step.text }}</p>
          <StepSources :step="step" @open="$emit('open', $event)" />
        </li>
      </ul>
    </section>

    <section aria-labelledby="checks">
      <h3 id="checks">Sonra sırayla kontrol et</h3>
      <ol>
        <li v-for="(step, index) in answer.checks" :key="step.text">
          <span class="number" aria-hidden="true">{{ index + 1 }}</span>
          <div>
            <p>{{ step.text }}</p>
            <StepSources :step="step" @open="$emit('open', $event)" />
          </div>
          <SavedRecord
            v-if="saved?.check_index === index"
            :id="saved.id"
            class="record"
            @undone="saved = undefined"
          />
          <button
            v-else
            type="button"
            class="button button--primary record"
            :disabled="saving || !!saved"
            @click="save({ check_index: index })"
          >
            Bu işe yaradı
          </button>
        </li>
      </ol>
    </section>
  </template>

  <section v-else class="missing">
    <h3>Bulamadım</h3>
    <p>Bu sorunun cevabı kılavuzda yok. Tahmin yürütmüyorum, ustana danış.</p>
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
  <section v-else-if="saved.check_index === undefined" class="own">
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

ol {
  gap: 0.625rem;
}

ol li {
  display: grid;
  grid-template-columns: 2.25rem 1fr;
  padding: 1rem;
  border-radius: 6px;
  background: var(--sheet);
}

.number {
  font: 700 1.75rem/0.95 var(--display);
  color: var(--paint);
}

.record {
  grid-column: 1 / -1;
  margin-top: 0.875rem;
}

.own > p {
  margin-bottom: 0.75rem;
}

.own,
.missing {
  padding: 1rem;
  border-radius: 6px;
  background: var(--sheet);
}
</style>
