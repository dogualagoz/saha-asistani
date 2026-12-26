<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import FaultCard from './FaultCard.vue'
import {
  deleteDocument,
  fetchDocuments,
  fetchFaults,
  readMap,
  uploadDocument,
  type Citation,
  type Document,
  type Fault,
} from './api'

const props = defineProps<{ machineId: string }>()
defineEmits<{ open: [citation: Citation] }>()

const REFRESH = 3000

const documents = ref<Document[]>()
const faults = ref<Fault[]>([])
const file = ref<File>()
const title = ref('')
const uploading = ref(false)
const deleting = ref<string>()
const error = ref('')
const picker = ref<HTMLInputElement>()
let timer: ReturnType<typeof setTimeout> | undefined

const megabytes = (bytes: number) =>
  (bytes / 1024 / 1024).toLocaleString('tr', { maximumFractionDigits: 1 })
const faultsOf = (id: string) => faults.value.filter((fault) => fault.document === id)
const firstWaiting = computed(() => faults.value.find((f) => f.document && !f.approved)?.id)

onMounted(load)
onBeforeUnmount(() => clearTimeout(timer))

async function run(action: () => Promise<unknown>) {
  error.value = ''
  try {
    await action()
  } catch (reason) {
    error.value = (reason as Error).message
  }
}

/** Belge okunurken sayfa kendiliğinden yenilenir. */
function load() {
  clearTimeout(timer)
  return run(async () => {
    const id = props.machineId
    ;[documents.value, faults.value] = await Promise.all([fetchDocuments(id), fetchFaults(id)])
    if (documents.value.some((item) => item.status === 'reading')) timer = setTimeout(load, REFRESH)
  })
}

function choose(event: Event) {
  file.value = (event.target as HTMLInputElement).files?.[0]
  title.value = file.value?.name.replace(/\.pdf$/i, '').slice(0, 80) ?? ''
  error.value = ''
}

function cancel() {
  file.value = undefined
  if (picker.value) picker.value.value = ''
}

async function upload() {
  if (!file.value || uploading.value) return
  uploading.value = true
  await run(async () => {
    await uploadDocument(props.machineId, title.value.trim(), file.value!)
    cancel()
    await load()
  })
  uploading.value = false
}

const read = (id: string) => run(async () => (await readMap(id), await load()))
const remove = (id: string) =>
  run(async () => {
    await deleteDocument(id)
    deleting.value = undefined
    await load()
  })

function progress(id: string) {
  const all = faultsOf(id)
  const waiting = all.filter((fault) => !fault.approved).length
  if (!all.length) return 'Bu belgede arıza anlatımı bulamadım. Bilgi soruları yine cevaplanır.'
  return waiting ? `${all.length} arıza çıktı, ${waiting} tanesi onay bekliyor` : `${all.length} arıza onaylı`
}
</script>

<template>
  <section>
    <h2 class="title">Belgeler</h2>
    <p class="intro soft">
      Belgeyi okuyup içindeki arızaları listeye çeviririm. Sen onaylayınca sohbette adım adım sorarım.
    </p>

    <form class="upload" @submit.prevent="upload">
      <label v-if="!file" class="button button--primary">
        <AppIcon name="send" />PDF yükle
        <input ref="picker" type="file" accept="application/pdf,.pdf" @change="choose" />
      </label>
      <template v-else>
        <label for="document-title">Belgenin adı</label>
        <input id="document-title" v-model="title" class="field" maxlength="80" />
        <p class="soft">{{ file.name }}, {{ megabytes(file.size) }} MB</p>
        <div class="buttons">
          <button type="button" class="button" :disabled="uploading" @click="cancel">Vazgeç</button>
          <button class="button button--primary" :disabled="uploading || !title.trim()">
            {{ uploading ? 'Yükleniyor' : 'Yükle ve oku' }}
          </button>
        </div>
      </template>
      <p class="hint soft">
        Yazısı seçilebilen PDF, en çok 25 MB. Deneme sürümünde gizli belge yükleme, Google içeriği
        ürünlerini geliştirmek için kullanabilir.
      </p>
    </form>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <p v-if="documents && !documents.length" class="panel">
      Bu makinenin belgesi yok. Ustası arızaları
      <a :href="`/m/${machineId}/usta`">kendi anlatabilir</a>.
    </p>

    <article v-for="item in documents" :key="item.id" class="document">
      <header>
        <AppIcon name="page" />
        <div>
          <h3 class="heading">{{ item.title }}</h3>
          <p class="soft">{{ item.page_count }} sayfa</p>
        </div>
        <button
          v-if="deleting !== item.id && item.status !== 'reading'"
          type="button"
          class="button button--small"
          @click="deleting = item.id"
        >
          Sil
        </button>
      </header>

      <div v-if="deleting === item.id" class="panel">
        <p>Belge ve ondan çıkan arızalar silinsin mi? Geri alınamaz.</p>
        <div class="buttons">
          <button type="button" class="button button--tonal" @click="deleting = undefined">Vazgeç</button>
          <button type="button" class="button danger" @click="remove(item.id)">Sil</button>
        </div>
      </div>

      <p v-if="item.status === 'reading'" class="reading" role="status">
        <span class="spinner" aria-hidden="true" />Okunuyor, yaklaşık yarım dakika sürer
      </p>
      <template v-else-if="item.status === 'ready'">
        <p class="soft">{{ progress(item.id) }}</p>
        <ul class="rows">
          <li v-for="fault in faultsOf(item.id)" :key="fault.id">
            <FaultCard
              :fault="fault"
              :open="fault.id === firstWaiting"
              @open="$emit('open', $event)"
              @changed="load"
            />
          </li>
        </ul>
      </template>
      <template v-else>
        <p v-if="item.status === 'failed'" class="error">Belge okunamadı. Bir dakika sonra yeniden dene.</p>
        <button type="button" class="button button--tonal" @click="read(item.id)">
          {{ item.status === 'failed' ? 'Yeniden dene' : 'Arızaları çıkar' }}
        </button>
      </template>
    </article>
  </section>
</template>

<style scoped>
section {
  display: grid;
  gap: 1rem;
}

.upload {
  display: grid;
  gap: 0.625rem;
}

.upload input[type='file'] {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}

.upload label.button:focus-within {
  outline: 2px solid var(--accent);
  outline-offset: 2px;
}

.upload label:not(.button) {
  font-weight: 600;
}

.hint {
  font-size: 0.875rem;
}

.panel a {
  color: var(--accent);
  font-weight: 600;
}

.document {
  display: grid;
  gap: 0.75rem;
  padding-top: 1.25rem;
  border-top: 1px solid var(--line);
}

header {
  display: flex;
  align-items: flex-start;
  gap: 0.75rem;
}

header > div {
  flex: 1;
  min-width: 0;
  overflow-wrap: anywhere;
}

header > svg {
  margin-top: 0.125rem;
  color: var(--accent);
}

.buttons {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.625rem;
}

.panel .buttons {
  margin-top: 0.75rem;
}

.danger {
  background: var(--alarm);
  color: #fff;
}

.reading {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  color: var(--ink-soft);
}

.spinner {
  width: 1.25rem;
  height: 1.25rem;
  border: 3px solid var(--accent-soft);
  border-top-color: var(--accent);
  border-radius: 50%;
  animation: turn 0.9s linear infinite;
}

@keyframes turn {
  to {
    transform: rotate(1turn);
  }
}
</style>
