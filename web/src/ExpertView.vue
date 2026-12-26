<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from 'vue'
import FaultCard from './FaultCard.vue'
import { fetchFaults, tellStory, type Citation, type Fault } from './api'

const props = defineProps<{ machineId: string }>()
defineEmits<{ open: [citation: Citation] }>()

const REFRESH = 3000
const MAX_REFRESH = 10 // Karşılaştırma bitmezse sonraki soruda yeniden denenir, beklenmez

const faults = ref<Fault[]>([])
const story = ref('')
const busy = ref(false)
const error = ref('')
const told = computed(() => faults.value.filter((fault) => fault.document === null))
const waiting = computed(() => told.value.filter((fault) => !fault.approved))
const approved = computed(() => told.value.filter((fault) => fault.approved))
let timer: ReturnType<typeof setTimeout> | undefined

onMounted(() => load())
onBeforeUnmount(() => clearTimeout(timer))

/** Onaylanan anlatım arka planda kılavuzla karşılaştırılır, sonucu gelince ekran yenilenir. */
async function load(refreshed = 0) {
  clearTimeout(timer)
  try {
    faults.value = await fetchFaults(props.machineId)
  } catch (reason) {
    error.value = (reason as Error).message
    return
  }
  const pending = approved.value.some((fault) =>
    fault.causes.some((cause) => cause.text && cause.relation === 'unchecked'),
  )
  if (pending && refreshed < MAX_REFRESH) timer = setTimeout(() => load(refreshed + 1), REFRESH)
}

async function tell() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await tellStory(props.machineId, story.value.trim())
    story.value = ''
    await load()
  } catch (reason) {
    error.value = (reason as Error).message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <section>
    <h2 class="title">Usta anlatsın</h2>
    <p class="soft">
      En sık çıkan arızayı anlat: ne oluyor, önce neye bakıyorsun, sorun oysa ne yapıyorsun?
    </p>

    <form @submit.prevent="tell">
      <textarea
        v-model="story"
        class="field"
        rows="6"
        maxlength="2000"
        aria-label="Arızayı anlat"
        placeholder="Yaz ya da klavyedeki mikrofonla söyle. Örnek: Hat durunca önce sensöre bakarım, kirliyse silerim. Olmadıysa kayışa bakarım."
      />
      <button class="button button--primary" :disabled="busy || story.trim().length < 10">
        {{ busy ? 'Listeye çevriliyor' : 'Listeye çevir' }}
      </button>
    </form>
    <p v-if="error" class="error" role="alert">{{ error }}</p>

    <div v-if="waiting.length" class="frame">
      <div class="frame-head">
        <h3 class="heading">Doğru anladım mı?</h3>
      </div>
      <ul class="rows">
        <li v-for="fault in waiting" :key="fault.id">
          <FaultCard :fault="fault" open @open="$emit('open', $event)" @changed="load()" />
        </li>
      </ul>
    </div>

    <div v-if="approved.length" class="frame">
      <div class="frame-head">
        <h3 class="heading">Ustanın anlattıkları</h3>
        <p class="mono">{{ approved.length }} arıza</p>
      </div>
      <ul class="rows">
        <li v-for="fault in approved" :key="fault.id">
          <FaultCard :fault="fault" @open="$emit('open', $event)" @changed="load()" />
        </li>
      </ul>
    </div>
  </section>
</template>

<style scoped>
section,
form {
  display: grid;
  gap: 1rem;
}

.title + .soft {
  margin-top: -0.5rem;
}

.frame > .rows > li {
  padding: 0 1rem;
}
</style>
