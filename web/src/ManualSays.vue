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
  padding: 0.75rem;
  border: 1.5px solid var(--line);
  border-radius: 6px;
}

h4 {
  margin: 0;
  font-size: 1rem;
  color: var(--ink-soft);
}
</style>
