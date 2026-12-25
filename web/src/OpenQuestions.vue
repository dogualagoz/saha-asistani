<script setup lang="ts">
import { onMounted, reactive, ref } from 'vue'
import OwnRecord from './OwnRecord.vue'
import OwnStepForm from './OwnStepForm.vue'
import {
  fetchOpenQuestions,
  saveRecord,
  type Citation,
  type NewRecord,
  type OpenQuestion,
} from './api'

const props = defineProps<{ machineId: string }>()
defineEmits<{ open: [citation: Citation] }>()

const questions = ref<OpenQuestion[]>()
const saved = reactive(new Map<string, { id: string; text?: string }>())
const saving = ref(false)
const error = ref('')

async function run(action: () => Promise<void>) {
  error.value = ''
  try {
    await action()
  } catch (reason) {
    error.value = (reason as Error).message
  }
}

onMounted(() =>
  run(async () => {
    questions.value = await fetchOpenQuestions(props.machineId)
  }),
)

async function save(questionId: string, record: NewRecord) {
  if (saving.value) return
  saving.value = true
  await run(async () => {
    const { id } = await saveRecord(questionId, record)
    saved.set(questionId, { id, text: record.own_step })
  })
  saving.value = false
}
</script>

<template>
  <section class="open-questions">
    <h2>Ustaya sorulacaklar</h2>
    <p v-if="questions?.length">
      Bunların cevabı kılavuzda yok. Bu arızayı giderdiysen ne yaptığını yaz, aynı sorun tekrar
      sorulunca usta kaydı olarak çıksın.
    </p>
    <p v-else-if="questions">Cevap bekleyen soru yok.</p>

    <ul v-if="questions?.length">
      <li v-for="question in questions" :key="question.question_id">
        <h3>{{ question.text }}</h3>
        <p v-if="question.count > 1">{{ question.count }} kez soruldu</p>
        <OwnRecord
          v-if="saved.has(question.question_id)"
          v-bind="saved.get(question.question_id)!"
          @open="$emit('open', $event)"
          @undone="saved.delete(question.question_id)"
        />
        <OwnStepForm
          v-else
          label="Ben çözdüm"
          required
          :saving="saving"
          @save="save(question.question_id, $event)"
        />
      </li>
    </ul>

    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <a class="button" :href="`/m/${machineId}`">Yeni soru</a>
  </section>
</template>

<style scoped>
.open-questions,
ul {
  display: grid;
  gap: 1rem;
}

h2 {
  font: 700 1.875rem/1.1 var(--display);
}

ul {
  list-style: none;
}

li {
  display: grid;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: 6px;
  background: var(--sheet);
}

/* Form ve kayıt kartın içinde, ikinci bir kart gibi görünmesinler. */
li :deep(form),
li :deep(.own) {
  padding: 0;
}

h3 {
  margin: 0;
  font: 700 1.5rem/1.1 var(--display);
  overflow-wrap: anywhere;
}

li > p {
  color: var(--ink-soft);
}
</style>
