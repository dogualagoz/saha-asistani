<template>
  <!-- Basınç göstergesi: ibre yeşil bölgede -->
  <svg viewBox="0 0 32 32" aria-hidden="true">
    <rect width="32" height="32" rx="8" fill="#0d1117" />
    <path d="M8.2 21.5a9 9 0 1 1 15.6 0" stroke="#fff" stroke-width="2.25" />
    <path d="M16 17l4.4-5" stroke="#3ddc97" stroke-width="2.25" />
    <circle cx="16" cy="17" r="1.9" fill="#3ddc97" />
  </svg>
</template>

<style scoped>
svg {
  flex-shrink: 0;
  width: 2rem;
  height: 2rem;
  fill: none;
  stroke-linecap: round;
}
</style>
