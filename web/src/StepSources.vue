<script setup lang="ts">
import { computed } from 'vue'
import AppIcon from './AppIcon.vue'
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
      <AppIcon name="page" />{{ citation.label }}, s. {{ citation.page }}
    </button>
    <span v-for="source in general" :key="source.label">Kaynak: {{ source.label }}</span>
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
