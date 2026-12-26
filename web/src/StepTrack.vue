<script setup lang="ts">
/** Kaç adımın nerede olduğunu gösteren bölmeli çizgi. Aynı bilgi yanında yazıyla da durur. */
export type TrackState = 'next' | 'current' | 'out' | 'skipped' | 'done'

defineProps<{ states: TrackState[] }>()
</script>

<template>
  <div class="track" aria-hidden="true"><i v-for="(state, index) in states" :key="index" :class="state" /></div>
</template>

<style scoped>
.track {
  display: flex;
  gap: 4px;
}

i {
  flex: 1;
  height: 4px;
  border-radius: 2px;
  background: var(--line);
  transition: background-color 0.2s;
}

.out {
  background: var(--ink);
}

.skipped {
  background: repeating-linear-gradient(90deg, var(--ink) 0 4px, var(--line) 4px 8px);
}

.done {
  background: var(--accent);
}

/* Yeşil yalnızca bulunan nedendir, sorulan adım gridir */
.current {
  background: var(--field-line);
  animation: blink 1.1s ease-in-out infinite alternate;
}

@keyframes blink {
  to {
    opacity: 0.35;
  }
}
</style>
