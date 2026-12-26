<script setup lang="ts">
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
import { citationsOf, type Citation, type Step } from './api'

/** quotes: kaynağın kendi cümlesi de yazılır, onaylayan kişi çeviriyi karşılaştırır. */
const props = defineProps<{ step: Step; quotes?: boolean }>()
defineEmits<{ open: [citation: Citation] }>()

const citations = computed(() => citationsOf(props.step))
const general = computed(() => props.step.sources.filter((source) => source.page === null))
</script>

<template>
  <div class="sources">
    <template v-for="citation in citations" :key="`${citation.document}/${citation.page}`">
      <p v-if="quotes">{{ citation.quotes.join(' ') }}</p>
      <button type="button" @click="$emit('open', citation)">
        <AppIcon name="page" />{{ citation.label }}, s.&nbsp;{{ citation.page }}
      </button>
    </template>
    <span v-for="source in general" :key="source.quote">
      {{ source.quote ? `Usta anlatımı: “${source.quote}”` : `Kaynak: ${source.label}` }}
    </span>
  </div>
</template>

<style scoped>
.sources {
  display: flex;
  flex-wrap: wrap;
  gap: 0 1rem;
  color: var(--accent);
  font-size: 0.9375rem;
}

p {
  width: 100%;
  padding-top: 0.25rem;
  color: var(--ink-soft);
  overflow-wrap: anywhere;
}

span {
  padding: 0.5rem 0;
  overflow-wrap: anywhere;
}

button {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  min-height: 48px;
  padding: 0;
  border: 0;
  background: transparent;
  color: inherit;
  font-weight: 600;
}

button:active {
  text-decoration: underline;
}
</style>
