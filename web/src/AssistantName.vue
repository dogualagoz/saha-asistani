<script setup lang="ts">
import AppMark from './AppMark.vue'
</script>

<template>
  <p class="name"><AppMark />Saha Asistanı</p>
</template>

<style scoped>
.name {
  display: flex;
  align-items: center;
  gap: 0.5rem;
  font-size: 0.875rem;
  font-weight: 600;
  letter-spacing: -0.01em;
}

svg {
  width: 1.5rem;
  height: 1.5rem;
}
</style>
