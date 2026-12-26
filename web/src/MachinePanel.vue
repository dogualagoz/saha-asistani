<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import AppIcon, { type IconName } from './AppIcon.vue'
import {
  fetchDocuments,
  fetchFaults,
  fetchSummary,
  type Document,
  type Fault,
  type Summary,
} from './api'

const props = defineProps<{ machineId: string }>()

const documents = ref<Document[]>()
const faults = ref<Fault[]>()
const summary = ref<Summary>()

// Biri gelmezse satırı boş kalır, soru sormak yine çalışır.
onMounted(() => {
  const id = props.machineId
  fetchDocuments(id).then((value) => (documents.value = value), () => {})
  fetchFaults(id).then((value) => (faults.value = value), () => {})
  fetchSummary(id).then((value) => (summary.value = value), () => {})
})

interface Row {
  icon: IconName
  label: string
  path: string
  value?: string
  waiting?: boolean
}

const rows = computed<Row[]>(() => {
  const waiting = faults.value?.filter((fault) => !fault.approved) ?? []
  const records = summary.value?.faults.reduce((total, fault) => total + fault.count, 0)
  const open = summary.value?.open_questions
  const [first, ...others] = documents.value ?? []
  return [
    {
      icon: 'page',
      label: 'Belge',
      path: 'belgeler',
      value: documents.value && (others.length ? String(others.length + 1) : (first?.title ?? 'yok')),
    },
    {
      icon: 'list',
      label: 'Bilinen arıza',
      path: (waiting.length ? waiting.every((f) => !f.document) : !first) ? 'usta' : 'belgeler',
      value:
        faults.value &&
        (waiting.length ? `${waiting.length} onay bekliyor` : `${faults.value.length} onaylı`),
      waiting: waiting.length > 0,
    },
    {
      icon: 'chart',
      label: 'Usta kaydı',
      path: 'ozet',
      value: summary.value && `son ${summary.value.days} günde ${records}`,
    },
    {
      icon: 'help',
      label: 'Ustaya sorulacak',
      path: 'sorular',
      value: open?.toString(),
      waiting: !!open,
    },
  ]
})
</script>

<template>
  <ul class="frame">
    <li v-for="row in rows" :key="row.label">
      <a :href="`/m/${machineId}/${row.path}`">
        <AppIcon :name="row.icon" />
        <span class="label">{{ row.label }}</span>
        <span :class="['mono', { waiting: row.waiting }]">{{ row.value }}</span>
        <AppIcon class="arrow" name="next" />
      </a>
    </li>
  </ul>
</template>

<style scoped>
li + li {
  border-top: 1px solid var(--line);
}

a {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-height: 48px;
  padding: 0 0.75rem 0 1rem;
  color: var(--ink);
  font-size: 0.9375rem;
  text-decoration: none;
}

a:active {
  background: var(--surface);
}

svg {
  color: var(--ink-soft);
}

.label {
  font-weight: 500;
  white-space: nowrap;
}

.mono {
  flex: 1;
  min-width: 0;
  overflow: hidden;
  color: var(--ink-soft);
  text-align: right;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.waiting {
  color: var(--warning-ink);
  font-weight: 600;
}

.arrow {
  width: 1rem;
  height: 1rem;
  margin-left: -0.375rem;
}
</style>
