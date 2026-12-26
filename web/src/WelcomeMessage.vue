<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AppIcon, { type IconName } from './AppIcon.vue'
import AssistantName from './AssistantName.vue'
import {
  fetchDocuments,
  fetchFaults,
  fetchSummary,
  type Document,
  type Fault,
  type Summary,
} from './api'

const props = defineProps<{ machineId: string; known: boolean }>()

const documents = ref<Document[]>()
const faults = ref<Fault[]>()
const summary = ref<Summary>()

// Biri gelmezse etiketi çıkmaz, soru sormak yine çalışır.
onMounted(() => {
  const id = props.machineId
  fetchDocuments(id).then((value) => (documents.value = value), () => {})
  fetchFaults(id).then((value) => (faults.value = value), () => {})
  fetchSummary(id).then((value) => (summary.value = value), () => {})
})

interface Tag {
  icon: IconName
  text: string
  path: string
  waiting?: boolean
}

const mapPath = (fault: Fault) => (fault.document ? 'belgeler' : 'usta')

const tags = computed<Tag[]>(() => {
  const all = faults.value ?? []
  const approved = all.filter((fault) => fault.approved)
  const waiting = all.filter((fault) => !fault.approved)
  const { days, faults: recorded = [], open_questions: questions } = summary.value ?? {}
  const records = recorded.reduce((total, fault) => total + fault.count, 0)

  const list: Tag[] = (documents.value ?? []).map(({ title }) => ({
    icon: 'page',
    text: title,
    path: 'belgeler',
  }))
  if (approved[0])
    list.push({ icon: 'list', text: `${approved.length} bilinen arıza`, path: mapPath(approved[0]) })
  if (records) list.push({ icon: 'check', text: `Son ${days} günde ${records} kayıt`, path: 'ozet' })
  if (waiting[0])
    list.push({
      icon: 'list',
      text: `${waiting.length} arıza onay bekliyor`,
      path: mapPath(waiting[0]),
      waiting: true,
    })
  if (questions)
    list.push({ icon: 'help', text: `${questions} soru cevap bekliyor`, path: 'sorular', waiting: true })
  return list
})
</script>

<template>
  <section class="welcome">
    <AssistantName />
    <template v-if="known || documents?.length">
      <h2 class="hello">Merhaba, sorun ne?</h2>
      <p>Yaz ya da söyle, nedenini adım adım birlikte bulalım. Her adımın kaynağını gösteririm.</p>
    </template>
    <template v-else>
      <h2 class="hello">Merhaba, bu makineyi henüz tanımıyorum.</h2>
      <p>Ustası sık çıkan arızaları anlatsın ya da kılavuzunu yükle, sonra sorunları birlikte bulalım.</p>
      <div class="start">
        <a class="button" :href="`/m/${machineId}/usta`"><AppIcon name="mic" />Usta anlatsın</a>
        <a class="button" :href="`/m/${machineId}/belgeler`"><AppIcon name="page" />Kılavuz yükle</a>
      </div>
    </template>

    <!-- Cevaplardaki kaynak etiketleriyle aynı: nereye baktığım, sarıysa ne beklediği -->
    <div class="tags">
      <a
        v-for="tag in tags"
        :key="tag.text"
        class="tag-hit"
        :href="`/m/${machineId}/${tag.path}`"
      >
        <span :class="['mono', 'tag', { waiting: tag.waiting }]">
          <AppIcon :name="tag.icon" />{{ tag.text }}
        </span>
      </a>
    </div>
  </section>
</template>

<style scoped>
.welcome {
  display: grid;
  gap: 0.375rem;
  padding: 1rem 0 0.75rem;
}

.hello {
  margin-top: 0.25rem;
  font-size: 1.375rem;
  font-weight: 600;
  line-height: 1.3;
  letter-spacing: -0.025em;
}

.start {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.5rem;
  margin-top: 0.5rem;
}

.tags {
  display: flex;
  flex-wrap: wrap;
  column-gap: 0.5rem;
}
</style>
