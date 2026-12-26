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
  <section>
    <h2 class="title">Ustaya sorulacaklar</h2>
    <p v-if="questions?.length" class="intro soft">
      Bunların cevabı kılavuzda yok. Bu arızayı giderdiysen ne yaptığını yaz, aynı sorun tekrar
      sorulunca usta kaydı olarak çıksın.
    </p>
    <p v-else-if="questions" class="intro soft">Cevap bekleyen soru yok.</p>

    <ul v-if="questions?.length" class="rows frame">
      <li v-for="question in questions" :key="question.question_id">
        <div>
          <h3 class="heading">{{ question.text }}</h3>
          <p v-if="question.count > 1" class="soft mono">{{ question.count }} kez soruldu</p>
        </div>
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
  </section>
</template>

<style scoped>
.intro {
  margin: 0.5rem 0 1rem;
}

li {
  display: grid;
  gap: 0.75rem;
  padding: 1rem;
}

h3 {
  overflow-wrap: anywhere;
}
</style>
