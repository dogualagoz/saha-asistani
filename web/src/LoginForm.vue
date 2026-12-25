<script setup lang="ts">
import { ref } from 'vue'
import { logIn } from './api'

const emit = defineEmits<{ done: [] }>()

const password = ref('')
const busy = ref(false)
const error = ref('')

async function submit() {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await logIn(password.value)
    emit('done')
  } catch (reason) {
    error.value = (reason as Error).message
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <form @submit.prevent="submit">
    <label for="password">Şifre</label>
    <input
      id="password"
      v-model="password"
      class="field"
      type="password"
      autocomplete="current-password"
      enterkeyhint="go"
      autofocus
    />
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button class="button button--primary" :disabled="busy || !password.trim()">Gir</button>
  </form>
</template>

<style scoped>
form {
  display: grid;
  gap: 1rem;
}

label {
  font: 700 1.875rem/1.1 var(--display);
}
</style>
