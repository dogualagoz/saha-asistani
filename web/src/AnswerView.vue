<script setup lang="ts">
import { computed, ref } from 'vue'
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
    <h3 id="safety">Önce güvenlik</h3>
    <ul>
      <li v-for="step in answer.safety" :key="step.text">
        <p>{{ step.text }}</p>
        <StepSources :step="step" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.warnings.length" aria-labelledby="warnings">
    <h3 id="warnings">Çözüm sayılmayan kayıtlar</h3>
    <ul class="cards">
      <li v-for="fix in answer.warnings" :key="fix.id" :class="{ danger: fix.relation === 'unsafe' }">
        <p v-if="fix.relation === 'unsafe'" class="ban">Bunu yapma</p>
        <p>{{ fix.text }}</p>
        <p class="strength">Usta kaydı: bu makinede {{ fix.count }} kez yazıldı</p>
        <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
      </li>
    </ul>
  </section>

  <section v-if="answer.past_fixes.length" aria-labelledby="past">
    <h3 id="past">Bu makinede işe yaradı</h3>
    <ul class="cards">
      <li v-for="(fix, index) in answer.past_fixes" :key="fix.id">
        <p>{{ fix.text }}</p>
        <p class="strength">Usta kaydı: bu makinede {{ fix.count }} kez işe yaradı</p>
        <p :class="['relation', fix.relation]">{{ RELATION_LABEL[fix.relation] }}</p>
        <StepSources :step="fix" @open="$emit('open', $event)" />
        <ManualSays v-if="fix.manual" :step="fix.manual" @open="$emit('open', $event)" />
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

  <section v-else-if="!answer.found || answer.nearest.length" class="card">
    <h3>{{ answer.found ? 'Kılavuzda cevabı yok' : 'Bulamadım' }}</h3>
    <p v-if="!answer.found">
      Bu sorunun cevabı kılavuzda yok, tahmin yürütmüyorum. Soruyu ustaya sorulacaklara ekledim.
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
  <OwnRecord
    v-else-if="ownRecord"
    :id="saved.id"
    :text="saved.own_step"
    @open="$emit('open', $event)"
    @undone="saved = undefined"
  />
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

.danger {
  border: 3px solid var(--alarm);
}

.ban {
  font: 700 1.5rem/1.2 var(--display);
  color: var(--alarm);
}

.record {
  grid-column: 1 / -1;
  margin-top: 0.875rem;
}
</style>
