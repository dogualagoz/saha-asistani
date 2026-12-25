<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import AnswerView from './AnswerView.vue'
import AppIcon from './AppIcon.vue'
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
let currentAsk = 0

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
  const thisAsk = ++currentAsk
  try {
    const found = await askQuestion(machineId, trimmed)
    if (thisAsk === currentAsk) answer.value = found
  } catch (reason) {
    if (thisAsk === currentAsk) error.value = (reason as Error).message
  }
  if (thisAsk !== currentAsk) return // Beklerken geri dönüldü
  loading.value = false
  await nextTick()
  result.value?.focus({ preventScroll: true })
}

function startOver() {
  currentAsk++
  loading.value = false
  asked.value = ''
  question.value = ''
  answer.value = undefined
  error.value = ''
  window.scrollTo({ top: 0 })
  countOpenQuestions()
}
</script>

<template>
  <header v-if="machine" class="bar screen-only">
    <div class="bar-content">
      <button v-if="asked" type="button" class="back" aria-label="Yeni soru sor" @click="startOver">
        <AppIcon name="back" />
      </button>
      <a v-else-if="view" class="back" :href="`/m/${machineId}`" aria-label="Soru ekranına dön">
        <AppIcon name="back" />
      </a>
      <div class="machine">
        <h1>{{ machine.name }}</h1>
        <p>{{ machine.model }}</p>
      </div>
      <span v-if="machine.is_sample" class="sample">Örnek veri</span>
    </div>
  </header>

  <main>
    <section v-if="!machineId" class="start">
      <h1 class="title">Saha Asistanı</h1>
      <p class="soft">Makinenin üstündeki QR kodu telefonunun kamerasıyla okut.</p>
      <div class="buttons">
        <a class="button button--primary" href="/m/pres-3">Örnek makineyi aç</a>
        <a class="button button--quiet" href="/m/pres-3/qr">QR etiketini yazdır</a>
      </div>
    </section>

    <LoginForm v-else-if="locked" class="start" @done="openMachine" />

    <p v-else-if="machineError" class="error" role="alert">{{ machineError }}</p>

    <OpenQuestions
      v-else-if="machine && view === 'sorular'"
      :machine-id="machineId"
      @open="openCitation = $event"
    />

    <QrLabel v-else-if="machine && view === 'qr'" :machine="machine" />

    <form v-else-if="machine && !asked" @submit.prevent="ask(question)">
      <label class="title" for="question">Sorun ne?</label>
      <div class="composer">
        <textarea
          id="question"
          v-model="question"
          rows="3"
          maxlength="300"
          enterkeyhint="send"
          placeholder="Yaz ya da klavyedeki mikrofonla söyle"
          @keydown.enter.exact.prevent="ask(question)"
        />
        <button class="button button--primary button--small" :disabled="question.trim().length < 3">
          Sor
        </button>
      </div>

      <h2 id="examples" class="examples-title">Örnek sorular</h2>
      <ul class="rows" aria-labelledby="examples">
        <li v-for="example in EXAMPLES" :key="example">
          <button type="button" class="link-row" @click="ask(example)">
            {{ example }}
            <AppIcon name="next" />
          </button>
        </li>
      </ul>

      <a v-if="openCount" class="button waiting" :href="`/m/${machineId}/sorular`">
        Ustaya sorulacaklar
        <span class="count">{{ openCount }}</span>
      </a>
    </form>

    <section v-else-if="asked" class="answer">
      <h2 ref="result" class="title asked" tabindex="-1">{{ asked }}</h2>

      <div v-if="loading" class="loading" role="status">
        <p class="soft">Kılavuz okunuyor. Birkaç saniye sürer.</p>
        <div aria-hidden="true"><span /><span /><span /><span /><span /></div>
      </div>
      <template v-else-if="error">
        <p class="error" role="alert">{{ error }}</p>
        <button class="button button--primary" @click="ask(asked)">Tekrar sor</button>
      </template>
      <AnswerView v-else-if="answer" :answer="answer" @open="openCitation = $event" />

      <button v-if="!loading" class="button button--quiet" @click="startOver">Yeni soru sor</button>
    </section>
  </main>

  <ManualSheet v-if="openCitation" :citation="openCitation" @close="openCitation = undefined" />
</template>

<style scoped>
.bar {
  position: sticky;
  top: 0;
  z-index: 1;
  padding-top: env(safe-area-inset-top);
  border-bottom: 1px solid var(--line);
  background: var(--page);
}

.bar-content {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  max-width: 40rem;
  min-height: 64px;
  margin: 0 auto;
  padding: 0.5rem 1.25rem;
}

.back {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  margin: 0 -0.5rem 0 -0.875rem;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: var(--ink);
}

.back:active {
  background: var(--surface);
}

.back svg {
  width: 1.5rem;
  height: 1.5rem;
}

.machine {
  flex: 1;
  min-width: 0;
}

.machine h1 {
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.3;
}

.machine p {
  color: var(--ink-soft);
  font-size: 0.875rem;
  line-height: 1.3;
}

.sample {
  padding: 0.1875rem 0.625rem;
  border-radius: 999px;
  background: var(--surface);
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-weight: 600;
  white-space: nowrap;
}

main {
  max-width: 40rem;
  margin: 0 auto;
  padding: 1.75rem 1.25rem calc(2rem + env(safe-area-inset-bottom));
}

.start {
  max-width: 24rem;
  margin: 12vh auto 0;
}

.start > .soft {
  margin-top: 0.5rem;
}

.buttons {
  display: grid;
  gap: 0.5rem;
  margin-top: 1.75rem;
}

.composer {
  margin-top: 1rem;
  padding: 0.375rem;
  border: 1px solid var(--field-line);
  border-radius: 18px;
}

.composer:focus-within {
  border-color: var(--accent);
  outline: 1px solid var(--accent);
}

.composer textarea {
  display: block;
  width: 100%;
  padding: 0.625rem 0.75rem;
  border: 0;
  outline: 0;
  background: transparent;
  resize: none;
}

.composer textarea::placeholder {
  color: var(--ink-soft);
  opacity: 1;
}

.composer .button {
  min-width: 5.5rem;
  margin-left: auto;
}

.examples-title {
  margin: 2rem 0 0.25rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 600;
}

.link-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  width: 100%;
  min-height: 56px;
  padding: 0.5rem 0;
  border: 0;
  background: transparent;
  text-align: left;
}

.link-row svg {
  color: var(--ink-soft);
}

.link-row:active {
  color: var(--accent);
}

.waiting {
  justify-content: space-between;
  margin-top: 1.75rem;
}

.count {
  min-width: 1.75rem;
  padding: 0.0625rem 0.5rem;
  border-radius: 999px;
  background: var(--accent);
  color: #fff;
  font-size: 0.875rem;
}

.answer {
  display: grid;
  gap: 1.75rem;
}

.asked {
  font-size: 1.5rem;
}

.asked:focus {
  outline: none;
}

/* Cevabın geleceği yeri gösterir, sayfa sonradan zıplamaz */
.loading div {
  display: grid;
  gap: 0.75rem;
  margin-top: 1.25rem;
}

.loading span {
  height: 1rem;
  border-radius: 8px;
  background: #e9eded;
  animation: pulse 1.4s ease-in-out infinite alternate;
}

.loading span:first-child {
  height: 6rem;
  margin-bottom: 0.75rem;
  border-radius: var(--radius);
}

.loading span:nth-child(3) {
  width: 70%;
  margin-bottom: 0.75rem;
}

.loading span:last-child {
  width: 55%;
}

@keyframes pulse {
  to {
    opacity: 0.45;
  }
}
</style>
