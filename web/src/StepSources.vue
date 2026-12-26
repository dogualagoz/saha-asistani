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
      <button type="button" @click="$emit('open', citation)">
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

/* Etiket küçük görünür, basılan alanı 48 px'tir */
button {
  display: flex;
  align-items: center;
  max-width: 100%;
  min-height: 48px;
  padding: 0;
  border: 0;
  background: transparent;
}

.tag {
  display: flex;
  align-items: center;
  gap: 0.375rem;
  min-width: 0;
  padding: 0.3125rem 0.5625rem 0.3125rem 0.4375rem;
  border: 1px solid var(--line-strong);
  border-radius: 7px;
  background: var(--raised);
  font-weight: 500;
  overflow-wrap: anywhere;
  text-align: left;
}

.tag b {
  padding-left: 0.4375rem;
  border-left: 1px solid var(--line-strong);
  font-weight: 600;
  white-space: nowrap;
}

svg {
  width: 1rem;
  height: 1rem;
  color: var(--ink-soft);
}

button:active .tag {
  background: var(--line);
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
  margin-top: 0.1875rem;
}
</style>
