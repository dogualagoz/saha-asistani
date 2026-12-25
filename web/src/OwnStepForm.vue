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
  field.value?.focus({ preventScroll: true })
  field.value?.form?.scrollIntoView({ block: 'center', behavior: 'smooth' })
}

const submit = () => emit('save', text.value.trim() ? { own_step: text.value.trim() } : {})
</script>

<template>
  <div v-if="!open" class="chips">
    <button type="button" class="chip" @click="show">{{ label }}</button>
    <slot />
  </div>
  <form v-else @submit.prevent="submit">
    <label class="heading" :for="fieldId">Ne yaptın?</label>
    <textarea
      :id="fieldId"
      ref="field"
      v-model="text"
      class="field"
      rows="3"
      maxlength="300"
      placeholder="Yaz ya da klavyedeki mikrofonla söyle"
    />
    <p v-if="!required" class="soft">Boş bırakıp da kaydedebilirsin.</p>
    <div class="buttons">
      <button type="button" class="button" @click="open = false">Vazgeç</button>
      <button class="button button--primary" :disabled="saving || (required && !text.trim())">
        Kaydet
      </button>
    </div>
  </form>
</template>

<style scoped>
form {
  display: grid;
  gap: 0.75rem;
}

.chips {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.soft {
  font-size: 0.9375rem;
}

.buttons {
  display: grid;
  grid-template-columns: 1fr 2fr;
  gap: 0.625rem;
}
</style>
