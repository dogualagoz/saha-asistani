<script setup lang="ts">
import { ref } from 'vue'
import AppIcon from './AppIcon.vue'
import { saveNote, undoRecord } from './api'

const props = defineProps<{ id: string }>()
const emit = defineEmits<{ undone: [] }>()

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
    <form v-if="noteOpen" @submit.prevent="addNote">
      <label :for="`note-${id}`">Not</label>
      <textarea :id="`note-${id}`" v-model="note" class="field" rows="2" maxlength="500" />
      <button class="button button--tonal" :disabled="busy">Notu kaydet</button>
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
  padding-left: 0.875rem;
  border-radius: 12px;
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
