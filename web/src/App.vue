<script setup lang="ts">
import { onMounted, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import ChatView from './ChatView.vue'
import DocumentsView from './DocumentsView.vue'
import ExpertView from './ExpertView.vue'
import LoginForm from './LoginForm.vue'
import ManualSheet from './ManualSheet.vue'
import OpenQuestions from './OpenQuestions.vue'
import QrLabel from './QrLabel.vue'
import SummaryView from './SummaryView.vue'
import { fetchMachine, LoginRequired, type Citation, type Machine } from './api'

// QR kod /m/<makine> adresini açar, o adres sohbettir. Öbür ekranlar /m/<makine>/<ekran> adresindedir.
const SCREENS = [
  ['belgeler', 'Belgeler'],
  ['usta', 'Usta anlatsın'],
  ['sorular', 'Ustaya sorulacaklar'],
  ['ozet', 'Özet'],
  ['qr', 'QR etiketi'],
]
const [, machineId = '', view] = location.pathname.match(/^\/m\/([^/]+)(?:\/([^/]+))?/) ?? []

const machine = ref<Machine>()
const machineError = ref('')
const locked = ref(false)
const openCitation = ref<Citation>()
const chat = ref<InstanceType<typeof ChatView>>()

onMounted(openMachine)

async function openMachine() {
  if (!machineId) return
  locked.value = false
  try {
    machine.value = await fetchMachine(machineId)
    document.title = `${machine.value.name} · Saha Asistanı`
  } catch (reason) {
    if (reason instanceof LoginRequired) locked.value = true
    else machineError.value = (reason as Error).message
  }
}
</script>

<template>
  <header v-if="machine" class="bar screen-only">
    <div class="bar-content">
      <a v-if="view" class="icon back" :href="`/m/${machineId}`" aria-label="Sohbete dön">
        <AppIcon name="back" />
      </a>
      <div class="machine">
        <h1>{{ machine.name }}</h1>
        <p><span v-if="machine.is_sample" class="sample">Örnek veri</span>{{ machine.model }}</p>
      </div>
      <button
        v-if="chat?.started"
        type="button"
        class="button button--small"
        aria-label="Yeni sohbet"
        @click="chat.startOver()"
      >
        Yeni
      </button>
      <button type="button" class="icon" popovertarget="menu" aria-label="Menü">
        <AppIcon name="menu" />
      </button>
      <nav id="menu" popover>
        <a v-for="[path, label] in SCREENS" :key="path" :href="`/m/${machineId}/${path}`">{{ label }}</a>
      </nav>
    </div>
  </header>

  <main>
    <section v-if="!machineId" class="start">
      <h1 class="title">Saha Asistanı</h1>
      <p class="soft">Makinenin üstündeki QR kodu telefonunun kamerasıyla okut.</p>
      <div class="buttons">
        <a class="button button--primary" href="/m/pres-3">Örnek presi aç</a>
        <a class="button" href="/m/capak-1">Kılavuzu olmayan örnek makineyi aç</a>
        <a class="button button--quiet" href="/m/pres-3/qr">QR etiketini yazdır</a>
      </div>
    </section>

    <LoginForm v-else-if="locked" class="start" @done="openMachine" />

    <p v-else-if="machineError" class="error" role="alert">{{ machineError }}</p>

    <template v-else-if="machine">
      <OpenQuestions
        v-if="view === 'sorular'"
        :machine-id="machineId"
        @open="openCitation = $event"
      />
      <DocumentsView
        v-else-if="view === 'belgeler'"
        :machine-id="machineId"
        @open="openCitation = $event"
      />
      <ExpertView
        v-else-if="view === 'usta'"
        :machine-id="machineId"
        @open="openCitation = $event"
      />
      <SummaryView v-else-if="view === 'ozet'" :machine-id="machineId" />
      <QrLabel v-else-if="view === 'qr'" :machine="machine" />
      <ChatView
        v-else
        ref="chat"
        :machine-id="machineId"
        :examples="machine.examples"
        @open="openCitation = $event"
      />
    </template>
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
  max-width: 44rem;
  height: var(--bar-height);
  margin: 0 auto;
  padding: 0 1.25rem;
}

.icon {
  display: grid;
  flex-shrink: 0;
  place-items: center;
  width: 48px;
  height: 48px;
  margin-right: -0.875rem;
  padding: 0;
  border: 0;
  border-radius: 12px;
  background: transparent;
  color: var(--ink);
}

.back {
  margin: 0 -0.5rem 0 -0.875rem;
}

.icon:active {
  background: var(--surface);
}

.icon svg {
  width: 1.5rem;
  height: 1.5rem;
}

#menu {
  position: fixed;
  inset: calc(var(--bar-height) + env(safe-area-inset-top) + 0.25rem) 0.75rem auto auto;
  width: 16rem;
  padding: 0.5rem;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--page);
  color: var(--ink);
  box-shadow: 0 8px 24px rgb(0 0 0 / 12%);
}

#menu a {
  display: flex;
  align-items: center;
  min-height: 52px;
  padding: 0 0.875rem;
  border-radius: 10px;
  color: inherit;
  font-weight: 600;
  text-decoration: none;
}

#menu a:active {
  background: var(--surface);
}

.machine {
  flex: 1;
  min-width: 0;
}

.machine h1,
.machine p {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.machine h1 {
  font-size: 1.0625rem;
  font-weight: 700;
  line-height: 1.3;
}

.machine p {
  color: var(--ink-soft);
  font-size: 0.8125rem;
  line-height: 1.5;
}

.sample {
  margin-right: 0.25rem;
  padding: 0.0625rem 0.375rem;
  border-radius: 999px;
  background: var(--surface);
  color: var(--ink);
  font-size: 0.75rem;
  font-weight: 600;
}

main {
  max-width: 44rem;
  margin: 0 auto;
  padding: 1.75rem 1.25rem calc(2rem + env(safe-area-inset-bottom));
}

/* Sohbet kendi boşluklarını verir, soru kutusu ekranın altına yapışır */
main:has(> .chat) {
  padding: 0;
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
</style>
