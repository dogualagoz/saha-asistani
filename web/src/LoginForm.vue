<script setup lang="ts">
import AppMark from './AppMark.vue'
import { ref } from 'vue'
import { logIn } from './api'

const emit = defineEmits<{ done: [] }>()

const password = ref('')
const visible = ref(false)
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
    <AppMark />
    <h1 class="title">Saha Asistanı</h1>
    <label for="password" class="soft">Devam etmek için ortak şifreyi yaz.</label>
    <div class="password">
      <input
        id="password"
        v-model="password"
        class="field"
        :type="visible ? 'text' : 'password'"
        autocomplete="current-password"
        autocapitalize="none"
        spellcheck="false"
        enterkeyhint="go"
        autofocus
      />
      <button type="button" :aria-pressed="visible" @click="visible = !visible">
        {{ visible ? 'Gizle' : 'Göster' }}
      </button>
    </div>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <button class="button button--primary" :disabled="busy || !password.trim()">Gir</button>
  </form>
</template>

<style scoped>
form {
  display: grid;
  gap: 0.875rem;
}

svg {
  width: 3rem;
  height: 3rem;
  margin-bottom: 0.375rem;
}

label {
  margin-top: -0.375rem;
}

.password {
  position: relative;
}

.field {
  min-height: 52px;
  padding-right: 5rem;
}

.password button {
  position: absolute;
  inset: 0 0 0 auto;
  padding: 0 1rem;
  border: 0;
  background: transparent;
  color: var(--ink);
  font-size: 0.9375rem;
  font-weight: 600;
}
</style>
