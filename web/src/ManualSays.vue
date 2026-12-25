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
  margin-top: 0.75rem;
  padding: 0.75rem 0.875rem 0.125rem;
  border: 1px solid var(--line);
  border-radius: 12px;
  background: var(--page);
}

h4 {
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 600;
}
</style>
