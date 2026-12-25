<script setup lang="ts">
import { onBeforeUnmount, onMounted, ref } from 'vue'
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
      <h2 id="manual-title">{{ citation.label }}, s. {{ citation.page }}</h2>
      <button type="button" @click="goBack">Kapat</button>
    </header>
    <div class="quotes">
      <blockquote v-for="quote in citation.quotes" :key="quote" lang="en">{{ quote }}</blockquote>
    </div>
    <p v-if="failed" role="alert">Sayfa açılamadı. İnternetini kontrol edip tekrar dene.</p>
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
  background: var(--floor);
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
  padding: calc(0.5rem + env(safe-area-inset-top)) 0.75rem 0.5rem 1.25rem;
  background: var(--paint);
  color: #fff;
}

h2 {
  font: 700 1.5rem/1.1 var(--display);
}

header button {
  min-height: 52px;
  padding: 0 1rem;
  border: 2px solid #fff;
  border-radius: 6px;
  background: transparent;
  font-weight: 600;
}

header button:focus-visible {
  outline-color: #fff;
}

/* Uzun alıntı kılavuz sayfasını ekrandan itmesin */
.quotes {
  flex-shrink: 0;
  max-height: 30dvh;
  overflow: auto;
}

blockquote {
  margin: 0.875rem 1.25rem 0;
  padding: 0.125rem 0 0.125rem 0.75rem;
  border-left: 6px solid var(--warning);
}

p {
  padding: 1rem 1.25rem;
}

.viewer {
  flex: 1;
  min-height: 0;
  margin-top: 0.875rem;
  overflow: auto;
}

img {
  display: block;
  width: 100%;
  height: auto;
  background: var(--sheet);
  cursor: zoom-in;
}

img.zoomed {
  width: 250%;
  max-width: none;
  cursor: zoom-out;
}

.hint {
  padding: 0.5rem 1.25rem calc(0.625rem + env(safe-area-inset-bottom));
  color: var(--ink-soft);
  font-size: 1rem;
  text-align: center;
}
</style>
