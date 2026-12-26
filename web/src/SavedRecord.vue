<script setup lang="ts">
import { ref } from 'vue'
import AppIcon from './AppIcon.vue'
import { duration, saveMinutes, saveNote, undoRecord } from './api'

const props = defineProps<{ id: string }>()
const emit = defineEmits<{ undone: [] }>()

const DURATIONS = [5, 15, 30, 60, 120, 240]

const minutes = ref<number | null>(null)
const note = ref('')
const noteOpen = ref(false)
const noteSaved = ref(false)
const busy = ref(false)
const error = ref('')

async function run(action: () => Promise<unknown>, done: () => void) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
    done()
  } catch (reason) {
    error.value = (reason as Error).message
  } finally {
    busy.value = false
  }
}

/** Seçili süreye yeniden dokununca silinir. */
function setMinutes(value: number) {
  const next = minutes.value === value ? null : value
  return run(
    () => saveMinutes(props.id, next),
    () => (minutes.value = next),
  )
}

const undo = () => run(() => undoRecord(props.id), () => emit('undone'))
const addNote = () =>
  run(
    () => saveNote(props.id, note.value),
    () => {
      noteOpen.value = false
      noteSaved.value = note.value.trim() !== ''
    },
  )
</script>

<template>
  <div class="saved">
    <div class="line">
      <p role="status"><AppIcon name="check" />Kaydedildi</p>
      <button v-if="!noteOpen" type="button" @click="noteOpen = true">
        {{ noteSaved ? 'Notu değiştir' : 'Not ekle' }}
      </button>
      <button type="button" :disabled="busy" @click="undo">Geri al</button>
    </div>
    <div class="durations" role="group" aria-label="Kaç dakika sürdü">
      <p class="soft">Ne kadar sürdü?</p>
      <button
        v-for="value in DURATIONS"
        :key="value"
        type="button"
        class="chip mono"
        :aria-pressed="minutes === value"
        :disabled="busy"
        @click="setMinutes(value)"
      >
        {{ duration(value) }}
      </button>
    </div>
    <form v-if="noteOpen" @submit.prevent="addNote">
      <label :for="`note-${id}`">Not</label>
      <textarea :id="`note-${id}`" v-model="note" class="field" rows="2" maxlength="500" />
      <button class="button" :disabled="busy">Notu kaydet</button>
    </form>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.saved {
  flex-basis: 100%;
}

.line {
  display: flex;
  align-items: center;
  padding-left: 0.75rem;
  border: 1px solid var(--accent-line);
  border-radius: var(--radius-small);
  background: var(--accent-soft);
  color: var(--accent);
  font-size: 0.9375rem;
  font-weight: 600;
}

.line p {
  display: flex;
  flex: 1;
  align-items: center;
  gap: 0.375rem;
}

.line button {
  min-height: 48px;
  padding: 0 0.75rem;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-weight: 500;
}

.durations {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
  margin-top: 0.75rem;
}

.durations p {
  grid-column: 1 / -1;
  font-size: 0.9375rem;
}

.chip {
  justify-content: center;
  font-size: 0.9375rem;
}

.chip[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: #fff;
}

form {
  display: grid;
  gap: 0.625rem;
  margin-top: 0.875rem;
}

label {
  font-weight: 600;
}

.error {
  margin-top: 0.75rem;
}
</style>
