<script setup lang="ts">
import { ref } from 'vue'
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
      <p role="status">Kaydedildi{{ noteSaved ? ', notun da eklendi' : '' }}</p>
      <button type="button" :disabled="busy" @click="undo">Geri al</button>
    </div>
    <form v-if="noteOpen" @submit.prevent="addNote">
      <label :for="`note-${id}`">Not</label>
      <textarea :id="`note-${id}`" v-model="note" class="field" rows="2" maxlength="500" />
      <button class="button" :disabled="busy">Notu kaydet</button>
    </form>
    <button v-else type="button" class="button button--quiet" @click="noteOpen = true">
      {{ noteSaved ? 'Notu değiştir' : 'Not ekle' }}
    </button>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
  </div>
</template>

<style scoped>
.line {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: 0.375rem 0.375rem 0.375rem 1rem;
  border-radius: 6px;
  background: var(--paint);
  color: #fff;
  font-weight: 600;
}

.line button {
  min-height: 52px;
  padding: 0 1rem;
  border: 2px solid #fff;
  border-radius: 6px;
  background: transparent;
  font-weight: 600;
}

.line button:focus-visible {
  outline-color: #fff;
}

form {
  display: grid;
  gap: 0.5rem;
  margin-top: 0.75rem;
}

label {
  font-weight: 600;
}
</style>
