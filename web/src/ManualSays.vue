<script setup lang="ts">
import StepSources from './StepSources.vue'
import type { Citation, Step } from './api'

defineProps<{ step: Step }>()
defineEmits<{ open: [citation: Citation] }>()
</script>

<template>
  <div class="manual">
    <h4>Kılavuz ne diyor</h4>
    <p>{{ step.text }}</p>
    <StepSources :step="step" @open="$emit('open', $event)" />
  </div>
</template>

<style scoped>
.manual {
  margin-top: 0.5rem;
  padding: 0.625rem 0.875rem 0.125rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-small);
  background: var(--raised);
}

h4 {
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-weight: 500;
}
</style>
