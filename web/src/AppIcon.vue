<script setup lang="ts">
const PATHS = {
  back: 'M15 5l-7 7 7 7',
  next: 'M9 5l7 7-7 7',
  close: 'M6 6l12 12M18 6L6 18',
  check: 'M5 12.5l4.5 4.5L19 7.5',
  plus: 'M12 5v14M5 12h14',
  undo: 'M9 6L4 11l5 5M4 11h10a5.5 5.5 0 0 1 0 11h-2',
  send: 'M12 19V5M6 11l6-6 6 6',
  stop: 'M7 7h10v10H7zM7 10h10M7 14h10',
  menu: 'M4 8.5h16M4 15.5h16',
  page: 'M7 3h7l4 4v14H7zM14 3v4h4M10 12h5M10 16h5',
  list: 'M4 6h1M9 6h11M4 12h1M9 12h11M4 18h1M9 18h11',
  mic: 'M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3zM5.5 11a6.5 6.5 0 0 0 13 0M12 17.5V21',
  help: 'M4 5h16v11H11l-4 4v-4H4zM10 8.8a2 2 0 1 1 2 2.2M12 13.4v.1',
  chart: 'M4 4v16h16M8.5 16v-4M12.5 16V8M16.5 16v-6',
  qr: 'M4 4h6v6H4zM14 4h6v6h-6zM4 14h6v6H4zM14 14h2.5v2.5M20 14v6h-6',
  warning: 'M12 4L2.8 20h18.4zM12 10v4.5M12 17.2v.3',
}

export type IconName = keyof typeof PATHS

defineProps<{ name: IconName }>()
</script>

<template>
  <svg viewBox="0 0 24 24" aria-hidden="true"><path :d="PATHS[name]" /></svg>
</template>

<style scoped>
svg {
  flex-shrink: 0;
  width: 1.25rem;
  height: 1.25rem;
  fill: none;
  stroke: currentColor;
  stroke-width: 1.75;
  stroke-linecap: round;
  stroke-linejoin: round;
}
</style>
