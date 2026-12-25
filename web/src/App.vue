<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import AnswerView from './AnswerView.vue'
import LoginForm from './LoginForm.vue'
import ManualSheet from './ManualSheet.vue'
import OpenQuestions from './OpenQuestions.vue'
import QrLabel from './QrLabel.vue'
import {
  askQuestion,
  fetchMachine,
  fetchOpenQuestions,
  LoginRequired,
  type Answer,
  type Citation,
  type Machine,
} from './api'

// QR kod /m/<makine> adresini açar. /sorular ustaya sorulacakları, /qr basılacak etiketi gösterir.
const [, machineId = '', view] = location.pathname.match(/^\/m\/([^/]+)(?:\/([^/]+))?/) ?? []
const EXAMPLES = ['Basınç yavaş düşüyor', 'Pompalıyorum, basınç oluşmuyor', 'Piston geri inmiyor']

const machine = ref<Machine>()
const machineError = ref('')
const locked = ref(false)
const question = ref('')
const asked = ref('')
const answer = ref<Answer>()
const error = ref('')
const loading = ref(false)
const openCount = ref(0)
const openCitation = ref<Citation>()
const result = ref<HTMLElement>()

onMounted(openMachine)

async function openMachine() {
  if (!machineId) return
  locked.value = false
  try {
    machine.value = await fetchMachine(machineId)
    document.title = `${machine.value.name} · Saha Asistanı`
    await countOpenQuestions()
  } catch (reason) {
    if (reason instanceof LoginRequired) locked.value = true
    else machineError.value = (reason as Error).message
  }
}

async function countOpenQuestions() {
  // Liste sorulamazsa soru sormak yine çalışmalı.
  openCount.value = await fetchOpenQuestions(machineId).then(
    (questions) => questions.length,
    () => 0,
  )
}

async function ask(text: string) {
  const trimmed = text.trim()
  if (trimmed.length < 3 || loading.value) return
  asked.value = trimmed
  answer.value = undefined
  error.value = ''
  loading.value = true
  window.scrollTo({ top: 0 })
  try {
    answer.value = await askQuestion(machineId, trimmed)
  } catch (reason) {
    error.value = (reason as Error).message
  } finally {
    loading.value = false
    await nextTick()
    result.value?.focus({ preventScroll: true })
  }
}

function startOver() {
  asked.value = ''
  question.value = ''
  answer.value = undefined
  error.value = ''
  window.scrollTo({ top: 0 })
  countOpenQuestions()
}
</script>

<template>
  <header class="plate screen-only">
    <template v-if="machine">
      <h1>{{ machine.name }}</h1>
      <p>{{ machine.model }}</p>
      <span v-if="machine.is_sample" class="sample">Örnek veri</span>
    </template>
    <h1 v-else>Saha Asistanı</h1>
  </header>

  <main>
    <section v-if="!machineId" class="stack">
      <p>Makinenin üstündeki QR kodu telefonunun kamerasıyla okut.</p>
      <a class="button" href="/m/pres-3">Örnek makineyi aç</a>
      <a class="button button--quiet" href="/m/pres-3/qr">QR etiketini yazdır</a>
    </section>

    <LoginForm v-else-if="locked" @done="openMachine" />

    <p v-else-if="machineError" class="error" role="alert">{{ machineError }}</p>

    <OpenQuestions
      v-else-if="machine && view === 'sorular'"
      :machine-id="machineId"
      @open="openCitation = $event"
    />

    <QrLabel v-else-if="machine && view === 'qr'" :machine="machine" />

    <form v-else-if="machine && !asked" class="stack" @submit.prevent="ask(question)">
      <label for="question">Sorun ne?</label>
      <textarea
        id="question"
        class="field"
        v-model="question"
        rows="3"
        maxlength="300"
        enterkeyhint="send"
        placeholder="Yaz ya da klavyedeki mikrofonla söyle"
        @keydown.enter.exact.prevent="ask(question)"
      />
      <button class="button button--primary" :disabled="question.trim().length < 3">Sor</button>

      <h2 id="examples">Ya da birine dokun</h2>
      <ul class="examples" aria-labelledby="examples">
        <li v-for="example in EXAMPLES" :key="example">
          <button type="button" class="button" @click="ask(example)">{{ example }}</button>
        </li>
      </ul>

      <a v-if="openCount" class="button button--quiet" :href="`/m/${machineId}/sorular`">
        Ustaya sorulacaklar ({{ openCount }})
      </a>
    </form>

    <section v-else-if="asked" class="stack">
      <h2 ref="result" class="asked" tabindex="-1">{{ asked }}</h2>

      <div v-if="loading" class="loading" role="status">
        <p>Kılavuz okunuyor</p>
        <span aria-hidden="true" />
      </div>
      <template v-else-if="error">
        <p class="error" role="alert">{{ error }}</p>
        <button class="button button--primary" @click="ask(asked)">Tekrar sor</button>
      </template>
      <AnswerView v-else-if="answer" :answer="answer" @open="openCitation = $event" />

      <button v-if="!loading" class="button" @click="startOver">Yeni soru</button>
    </section>
  </main>

  <ManualSheet v-if="openCitation" :citation="openCitation" @close="openCitation = undefined" />
</template>

<style scoped>
.plate {
  position: relative;
  padding: calc(1rem + env(safe-area-inset-top)) 1.25rem 1rem;
  background: var(--paint);
  color: #fff;
}

.plate h1 {
  font: 700 2.5rem/1 var(--display);
}

.plate p {
  margin-top: 0.25rem;
}

.sample {
  position: absolute;
  right: 1.25rem;
  bottom: 1.125rem;
  padding: 0.125rem 0.5rem;
  border: 1.5px solid currentColor;
  border-radius: 4px;
  font-size: 0.9375rem;
  font-weight: 600;
}

main {
  max-width: 40rem;
  margin: 0 auto;
  padding: 1.25rem 1.25rem calc(2rem + env(safe-area-inset-bottom));
}

.stack {
  display: grid;
  gap: 1rem;
}

label,
.asked {
  font: 700 1.875rem/1.1 var(--display);
  overflow-wrap: anywhere;
}

.asked:focus {
  outline: none;
}

.button--primary:disabled {
  border-color: var(--line);
  background: var(--line);
  color: var(--ink-soft);
  opacity: 1;
}

#examples {
  margin-top: 0.5rem;
  font-size: 1.125rem;
  font-weight: 600;
}

.examples {
  display: grid;
  gap: 0.625rem;
  list-style: none;
}

.examples .button {
  border-color: var(--line);
  text-align: left;
}

.loading span {
  display: block;
  height: 6px;
  margin-top: 0.75rem;
  border-radius: 3px;
  background: linear-gradient(90deg, var(--line) 35%, var(--paint) 50%, var(--line) 65%) 0 0 / 300% 100%;
  animation: read 1.4s linear infinite;
}

@keyframes read {
  from {
    background-position: 100% 0;
  }
  to {
    background-position: 0 0;
  }
}

@media (prefers-reduced-motion: reduce) {
  .loading span {
    animation: none;
  }
}
</style>
