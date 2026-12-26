<script setup lang="ts">
import { onMounted, ref } from 'vue'
import AppIcon, { type IconName } from './AppIcon.vue'
import AppMark from './AppMark.vue'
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
const SCREENS: [path: string, label: string, icon: IconName][] = [
  ['belgeler', 'Belgeler', 'page'],
  ['usta', 'Usta anlatsın', 'mic'],
  ['sorular', 'Ustaya sorulacaklar', 'help'],
  ['ozet', 'Özet', 'chart'],
  ['qr', 'QR etiketi', 'qr'],
]
const [, machineId = '', view] = location.pathname.match(/^\/m\/([^/]+)(?:\/([^/]+))?/) ?? []
const screen = SCREENS.find(([path]) => path === view)?.[1] ?? 'Sohbet'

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
      <AppMark v-else />
      <div class="machine">
        <h1>
          {{ machine.name }}<AppIcon name="next" /><span>{{ screen }}</span>
        </h1>
        <p class="mono">
          <span v-if="machine.is_sample" class="sample">Örnek veri</span>{{ machine.model }}
        </p>
      </div>
      <button
        v-if="chat?.started"
        type="button"
        class="button button--small new"
        aria-label="Yeni sohbet"
        @click="chat.startOver()"
      >
        <AppIcon name="plus" />Yeni
      </button>
      <button type="button" class="icon" popovertarget="menu" aria-label="Menü">
        <AppIcon name="menu" />
      </button>
      <nav id="menu" popover>
        <a
          v-for="[path, label, icon] in SCREENS"
          :key="path"
          :href="`/m/${machineId}/${path}`"
          :aria-current="path === view ? 'page' : undefined"
        >
          <AppIcon :name="icon" />{{ label }}
        </a>
      </nav>
    </div>
  </header>

  <main>
    <section v-if="!machineId" class="start">
      <AppMark />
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
  background: rgb(255 255 255 / 88%);
  -webkit-backdrop-filter: blur(14px);
  backdrop-filter: blur(14px);
}

.bar-content {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  max-width: 44rem;
  height: var(--bar-height);
  margin: 0 auto;
  padding: 0 1rem;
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
  border-radius: var(--radius-small);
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
  box-shadow:
    0 1px 2px rgb(13 17 23 / 6%),
    0 16px 40px -12px rgb(13 17 23 / 28%);
}

#menu a {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  min-height: 48px;
  padding: 0 0.75rem;
  border-radius: 8px;
  color: inherit;
  font-size: 0.9375rem;
  font-weight: 500;
  text-decoration: none;
}

#menu svg {
  color: var(--ink-soft);
}

#menu a:active,
#menu a[aria-current] {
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
  font-size: 0.9375rem;
  font-weight: 600;
  line-height: 1.4;
  letter-spacing: -0.01em;
}

.machine h1 svg {
  width: 0.875rem;
  height: 0.875rem;
  margin: 0 0.25rem -0.125rem;
  color: var(--ink-soft);
}

.machine h1 span {
  color: var(--ink-soft);
  font-weight: 500;
}

.machine p {
  color: var(--ink-soft);
  font-size: 0.75rem;
  line-height: 1.5;
}

.sample {
  margin-right: 0.4375rem;
  padding: 0 0.3125rem;
  border: 1px solid var(--line-strong);
  border-radius: 5px;
  color: var(--ink);
  font-weight: 500;
}

/* Görünen boyu 40 px, basılan alanı 48 px */
.new {
  position: relative;
  gap: 0.25rem;
  min-height: 40px;
  padding: 0 0.75rem 0 0.5rem;
}

.new::after {
  content: '';
  position: absolute;
  inset: -4px;
}

.new svg {
  width: 1.125rem;
  height: 1.125rem;
}

main {
  max-width: 44rem;
  margin: 0 auto;
  padding: 1.5rem 1rem calc(2rem + env(safe-area-inset-bottom));
}

/* Sohbet kendi boşluklarını verir, soru kutusu ekranın altına yapışır */
main:has(> .chat) {
  padding: 0;
}

.start {
  max-width: 24rem;
  margin: 12vh auto 0;
}

.start > svg {
  width: 3rem;
  height: 3rem;
  margin-bottom: 1.25rem;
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
