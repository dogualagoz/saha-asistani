<script setup lang="ts">
import { computed } from 'vue'
import { citationsOf, type Citation, type Step } from './api'

const props = defineProps<{ step: Step }>()
defineEmits<{ open: [citation: Citation] }>()

const citations = computed(() => citationsOf(props.step))
const general = computed(() => props.step.sources.filter((source) => source.page === null))
</script>

<template>
  <div class="sources">
    <button
      v-for="citation in citations"
      :key="citation.page"
      type="button"
      @click="$emit('open', citation)"
    >
      {{ citation.label }}, s. {{ citation.page }}
    </button>
    <span v-for="source in general" :key="source.label">Kaynak: {{ source.label }}</span>
  </div>
</template>

<style scoped>
.sources {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
  margin-top: 0.5rem;
  font-size: 1rem;
}

button {
  min-height: 48px;
  padding: 0.25rem 0.875rem;
  border: 1.5px solid currentColor;
  border-radius: 6px;
  background: transparent;
  color: var(--paint-dark);
  font-weight: 600;
}

button:active {
  background: var(--paint-dark);
  color: #fff;
}
</style>
