<script setup lang="ts">
import { computed, nextTick, onMounted, ref, watch } from 'vue'
import AnswerView from './AnswerView.vue'
import AppIcon from './AppIcon.vue'
import MachinePanel from './MachinePanel.vue'
import { askQuestion, type Citation } from './api'
import { loadTurns, previousQuestionId, storeTurns, type Turn } from './conversation'

const props = defineProps<{ machineId: string; examples: string[] }>()
defineEmits<{ open: [citation: Citation] }>()

const NOT_HELPED = 'Bunların hiçbiri işe yaramadı'

const turns = ref<Turn[]>(loadTurns(props.machineId))
const message = ref('')
const loading = ref(false)
const field = ref<HTMLTextAreaElement>()
const thread = ref<HTMLElement>()
const started = computed(() => turns.value.length > 0)
let currentAsk = 0

watch(turns, (value) => storeTurns(props.machineId, value), { deep: true })
watch(message, () => nextTick(fitField))
onMounted(() => {
  if (started.value) showLastTurn('instant')
})

/** Kutu yazdıkça büyür, sınırı style içindeki max-height'tır. */
function fitField() {
  if (!field.value) return
  field.value.style.height = 'auto'
  field.value.style.height = `${field.value.scrollHeight}px`
}

async function showLastTurn(behavior: ScrollBehavior) {
  await nextTick()
  thread.value?.lastElementChild?.scrollIntoView({ block: 'start', behavior })
}

async function ask(text: string) {
  const question = text.trim()
  if (question.length < 3 || loading.value) return
  const previousId = previousQuestionId(turns.value)
  turns.value.push({ question })
  const turn = turns.value.at(-1)!
  message.value = ''
  loading.value = true
  field.value?.blur() // Telefon klavyesi cevabı kapatmasın
  showLastTurn('smooth')
  const thisAsk = ++currentAsk
  try {
    const answer = await askQuestion(props.machineId, question, previousId)
    if (thisAsk === currentAsk) turn.answer = answer
  } catch (reason) {
    if (thisAsk === currentAsk) turn.error = (reason as Error).message
  }
  if (thisAsk === currentAsk) loading.value = false
}

function retry() {
  const failed = turns.value.pop()
  if (failed) ask(failed.question)
}

/** Yanlış yazılan soru beklenmeden düzeltilebilir. */
function stop() {
  currentAsk++
  loading.value = false
  message.value = turns.value.pop()?.question ?? ''
  field.value?.focus()
}

function startOver() {
  currentAsk++
  loading.value = false
  turns.value = []
  message.value = ''
  window.scrollTo({ top: 0 })
}

defineExpose({ started, startOver })
</script>

<template>
  <div class="chat">
    <section v-if="!started" class="welcome">
      <h2 class="title">Sorun ne?</h2>
      <p class="soft">Kılavuzda ve bu makinedeki usta kayıtlarında arar, kaynağını gösteririm.</p>
      <MachinePanel :machine-id="machineId" />
      <a v-if="!examples.length" class="button" :href="`/m/${machineId}/usta`">
        <AppIcon name="mic" />Ustası önce arızaları anlatsın
      </a>
    </section>

    <div v-else ref="thread" class="thread" role="log">
      <article v-for="(turn, index) in turns" :key="index" class="turn">
        <h2 class="question">{{ turn.question }}</h2>
        <template v-if="turn.error">
          <p class="error" role="alert">{{ turn.error }}</p>
          <button v-if="index === turns.length - 1" class="button" @click="retry">Tekrar sor</button>
        </template>
        <AnswerView
          v-else-if="turn.answer"
          v-model:saved="turn.saved"
          v-model:results="turn.results"
          :answer="turn.answer"
          :questions-url="`/m/${machineId}/sorular`"
          @open="$emit('open', $event)"
          @ask="ask"
          @exhausted="ask(NOT_HELPED)"
        >
          <button
            v-if="turn.answer.checks.length && index === turns.length - 1"
            type="button"
            class="chip"
            @click="ask(NOT_HELPED)"
          >
            Hiçbiri işe yaramadı
          </button>
        </AnswerView>
        <p v-else class="waiting" role="status">
          <AppIcon name="page" />Kaynaklara bakıyorum<span class="dots" aria-hidden="true"><i /><i /><i /></span>
        </p>
      </article>
    </div>

    <form class="dock" @submit.prevent="ask(message)">
      <template v-if="!started">
        <button
          v-for="example in examples"
          :key="example"
          type="button"
          class="chip example"
          @click="ask(example)"
        >
          {{ example }}<AppIcon name="next" />
        </button>
      </template>
      <div class="composer">
        <textarea
          ref="field"
          v-model="message"
          rows="1"
          maxlength="300"
          enterkeyhint="send"
          aria-label="Mesajın"
          :placeholder="started ? 'Devam et ya da yeni sorun yaz' : 'Sorunu yaz ya da söyle'"
          @keydown.enter.exact.prevent="ask(message)"
        />
        <button v-if="loading" type="button" class="send" aria-label="Durdur" @click="stop">
          <AppIcon name="stop" />
        </button>
        <button v-else class="send" aria-label="Gönder" :disabled="message.trim().length < 3">
          <AppIcon name="send" />
        </button>
      </div>
    </form>
  </div>
</template>

<style scoped>
.chat {
  display: flex;
  flex-direction: column;
  min-height: calc(100dvh - var(--bar-height) - 1px - env(safe-area-inset-top));
}

.welcome {
  flex: 1;
  display: grid;
  align-content: center;
  gap: 0.5rem;
  padding: 1.5rem 1rem 1.25rem;
}

.welcome .frame {
  margin-top: 1rem;
}

.welcome .button {
  margin-top: 0.5rem;
}

.thread {
  flex: 1;
  padding: 0 1rem;
}

.turn {
  display: grid;
  align-content: start;
  gap: 1rem;
  padding: 1rem 0 1.5rem;
  scroll-margin-top: calc(var(--bar-height) + env(safe-area-inset-top));
}

/* Yeni soru ekranın üstüne çıkar, cevap altına gelir, sayfa sonradan zıplamaz */
.turn:last-child {
  min-height: calc(100dvh - var(--bar-height) - 6rem - env(safe-area-inset-top));
}

.question {
  justify-self: end;
  max-width: 85%;
  padding: 0.625rem 0.9375rem;
  border-radius: 16px;
  background: var(--surface);
  font-size: 1rem;
  font-weight: 500;
  overflow-wrap: anywhere;
}

.waiting {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  min-height: 48px;
  padding: 0 1rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-small);
  box-shadow: var(--shadow);
  font-size: 0.9375rem;
  font-weight: 500;
}

.waiting svg {
  color: var(--ink-soft);
}

.dots {
  display: flex;
  gap: 0.25rem;
  margin-left: auto;
}

.dots i {
  width: 0.375rem;
  height: 0.375rem;
  border-radius: 50%;
  background: var(--accent);
  animation: pulse 0.6s ease-in-out infinite alternate;
}

.dots i:nth-child(2) {
  animation-delay: 0.2s;
}

.dots i:nth-child(3) {
  animation-delay: 0.4s;
}

@keyframes pulse {
  to {
    opacity: 0.2;
  }
}

.dock {
  position: sticky;
  bottom: 0;
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  padding: 0.5rem 1rem calc(0.75rem + env(safe-area-inset-bottom));
  background: var(--page);
}

.example {
  justify-content: space-between;
  width: 100%;
}

.example svg {
  width: 1rem;
  height: 1rem;
  color: var(--ink-soft);
}

/* Kayıt veya not yazılırken ekranda tek yazı kutusu kalır */
.chat:has(.field) .dock {
  display: none;
}

.composer {
  display: flex;
  align-items: flex-end;
  gap: 0.25rem;
  width: 100%;
  margin-top: 0.25rem;
  padding: 0.25rem;
  border: 1px solid var(--field-line);
  border-radius: 14px;
  background: var(--page);
  box-shadow: 0 8px 24px -12px rgb(13 17 23 / 22%);
}

.composer:focus-within {
  border-color: var(--ink);
  outline: 1px solid var(--ink);
}

.composer textarea {
  flex: 1;
  min-width: 0;
  max-height: 9rem;
  padding: 0.75rem 0.25rem 0.75rem 0.75rem;
  border: 0;
  outline: 0;
  background: transparent;
  resize: none;
}

.composer textarea::placeholder {
  color: var(--ink-soft);
  opacity: 1;
}

.send {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 48px;
  height: 48px;
  border: 0;
  border-radius: var(--radius-small);
  background: var(--ink);
  color: #fff;
}

.send:disabled {
  background: var(--surface);
  color: var(--ink-soft);
  cursor: default;
}

.send:active:enabled {
  filter: brightness(1.4);
}
</style>
