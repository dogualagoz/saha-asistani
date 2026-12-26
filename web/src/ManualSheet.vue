<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import { manualPageUrl, type Citation } from './api'

const props = defineProps<{ citation: Citation }>()
const emit = defineEmits<{ close: [] }>()

const dialog = ref<HTMLDialogElement>()
const viewer = ref<HTMLElement>()
const zoomed = ref(false)
const failed = ref(false)
const url = manualPageUrl(props.citation)
const close = () => emit('close')

// Telefonun geri tuşu sayfadan çıkmasın, yalnızca kılavuzu kapatsın.
onMounted(() => {
  history.pushState({ manual: true }, '')
  addEventListener('popstate', close)
  dialog.value?.showModal()
})
onBeforeUnmount(() => removeEventListener('popstate', close))

function toggleZoom(event: MouseEvent) {
  const image = event.currentTarget as HTMLElement
  const x = event.offsetX / image.clientWidth
  const y = event.offsetY / image.clientHeight
  zoomed.value = !zoomed.value
  requestAnimationFrame(() => {
    const box = viewer.value
    box?.scrollTo(box.scrollWidth * x - box.clientWidth / 2, box.scrollHeight * y - box.clientHeight / 2)
  })
}

const goBack = () => history.back()
</script>

<template>
  <dialog ref="dialog" aria-labelledby="manual-title" @cancel.prevent="goBack">
    <header>
      <h2 id="manual-title" class="heading">{{ citation.label }}<span class="mono">s.{{ citation.page }}</span></h2>
      <button type="button" class="button button--small" @click="goBack">
        <AppIcon name="close" />Kapat
      </button>
    </header>
    <div class="quotes">
      <blockquote v-for="quote in citation.quotes" :key="quote" lang="en">
        <mark>{{ quote }}</mark>
      </blockquote>
    </div>
    <p v-if="failed" class="error" role="alert">Sayfa açılamadı. İnternetini kontrol edip tekrar dene.</p>
    <div v-else ref="viewer" class="viewer">
      <img
        :src="url"
        :class="{ zoomed }"
        :alt="`Kılavuzun ${citation.page}. sayfası, dayanılan cümle sarıyla işaretli`"
        width="1224"
        height="1584"
        @click="toggleZoom"
        @error="failed = true"
      />
    </div>
    <p v-if="!failed" class="hint">{{ zoomed ? 'Küçültmek' : 'Büyütmek' }} için sayfaya dokun</p>
  </dialog>
</template>

<style scoped>
dialog {
  width: 100%;
  max-width: 48rem;
  height: 100dvh;
  max-height: none;
  margin: 0 auto;
  padding: 0;
  border: 0;
  background: var(--page);
  color: var(--ink);
}

dialog[open] {
  display: flex;
  flex-direction: column;
}

header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  padding: calc(0.5rem + env(safe-area-inset-top)) 1rem 0.5rem;
}

h2 .mono {
  margin-left: 0.5rem;
  padding: 0.125rem 0.4375rem;
  border: 1px solid var(--line-strong);
  border-radius: 6px;
  white-space: nowrap;
}

/* Uzun alıntı kılavuz sayfasını ekrandan itmesin */
.quotes {
  display: grid;
  flex-shrink: 0;
  gap: 0.5rem;
  max-height: 30dvh;
  padding: 0.25rem 1rem 1rem;
  overflow: auto;
}

mark {
  padding: 0.0625rem 0.1875rem;
  border-radius: 3px;
  background: var(--marker);
  color: inherit;
  box-decoration-break: clone;
  -webkit-box-decoration-break: clone;
}

.error {
  margin: 0 1rem;
}

.viewer {
  flex: 1;
  min-height: 0;
  border-top: 1px solid var(--line);
  background: var(--surface);
  overflow: auto;
}

img {
  display: block;
  width: 100%;
  height: auto;
  background: #fff;
  cursor: zoom-in;
}

img.zoomed {
  width: 250%;
  max-width: none;
  cursor: zoom-out;
}

.hint {
  padding: 0.625rem 1rem calc(0.625rem + env(safe-area-inset-bottom));
  border-top: 1px solid var(--line);
  color: var(--ink-soft);
  font-size: 0.9375rem;
  text-align: center;
}
</style>
