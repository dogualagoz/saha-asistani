<script setup lang="ts">
import { nextTick, ref, useId } from 'vue'
import type { NewRecord } from './api'

const { label = 'Başka bir şey yaptım', required = false } = defineProps<{
  saving: boolean
  label?: string
  /** Boş bırakılıp yarım kayıt yapılamaz. */
  required?: boolean
}>()
const emit = defineEmits<{ save: [record: NewRecord] }>()

const fieldId = useId()
const open = ref(false)
const text = ref('')
const field = ref<HTMLTextAreaElement>()

async function show() {
  open.value = true
  await nextTick()
  field.value?.focus()
}

const submit = () => emit('save', text.value.trim() ? { own_step: text.value.trim() } : {})
</script>

<template>
  <button v-if="!open" type="button" class="button" @click="show">{{ label }}</button>
  <form v-else @submit.prevent="submit">
    <label :for="fieldId">Ne yaptın?</label>
    <textarea
      :id="fieldId"
      ref="field"
      v-model="text"
      class="field"
      rows="2"
      maxlength="300"
      placeholder="Yaz ya da klavyedeki mikrofonla söyle"
    />
    <p v-if="!required">Boş bırakıp da kaydedebilirsin.</p>
    <button class="button button--primary" :disabled="saving || (required && !text.trim())">
      Kaydet
    </button>
    <button type="button" class="button button--quiet" @click="open = false">Vazgeç</button>
  </form>
</template>

<style scoped>
form {
  display: grid;
  gap: 0.75rem;
  padding: 1rem;
  border-radius: 6px;
  background: var(--sheet);
}

label {
  font: 700 1.5rem/1.1 var(--display);
}

p {
  color: var(--ink-soft);
}
</style>
