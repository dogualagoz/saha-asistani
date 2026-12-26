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
      <blockquote v-if="quotes" lang="en" class="mono">{{ citation.quotes.join('\n') }}</blockquote>
      <button type="button" class="tag-hit" @click="$emit('open', citation)">
        <span class="mono tag"><AppIcon name="page" />{{ citation.label }}<b>s.{{ citation.page }}</b></span>
      </button>
    </template>
    <template v-for="source in general" :key="source.quote">
      <p v-if="source.quote" class="told"><AppIcon name="mic" />“{{ source.quote }}”</p>
      <p v-else class="mono">Kaynak: {{ source.label }}</p>
    </template>
  </div>
</template>

<style scoped>
.sources {
  display: flex;
  flex-wrap: wrap;
  gap: 0 0.5rem;
}

blockquote {
  width: 100%;
  margin-top: 0.5rem;
  padding: 0.5rem 0.75rem;
  border-radius: 8px;
  background: var(--surface);
  color: var(--ink-soft);
  line-height: 1.55;
  overflow-wrap: anywhere;
  white-space: pre-line;
}

p {
  padding: 0.375rem 0;
  overflow-wrap: anywhere;
}

.told {
  display: flex;
  gap: 0.4375rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.told svg {
  width: 1rem;
  height: 1rem;
  margin-top: 0.1875rem;
}
</style>
