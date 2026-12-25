<script setup lang="ts">
import { isLocalOnly, machineUrl, qrPath } from './qr'
import type { Machine } from './api'

const props = defineProps<{ machine: Machine }>()

// Kod, bu sayfanın açıldığı adresi taşır: telefonlar hangi adresi açacaksa oradan basılmalı.
const url = machineUrl(location.origin, props.machine.id)
const { size, path } = qrPath(url)
const print = () => window.print()
</script>

<template>
  <section class="qr">
    <div class="label">
      <h2>{{ machine.name }}</h2>
      <svg :viewBox="`0 0 ${size} ${size}`" role="img" :aria-label="`${machine.name} QR kodu`">
        <rect width="100%" height="100%" fill="#fff" />
        <path :d="path" fill="#000" shape-rendering="crispEdges" />
      </svg>
      <p>Sorun olunca okut</p>
    </div>

    <p v-if="isLocalOnly(url)" class="error screen-only" role="alert">
      Bu kod yalnızca bu bilgisayarda açılır. Sayfayı telefonun da açabildiği adresten açıp öyle
      yazdır.
    </p>
    <p class="address screen-only">{{ url }}</p>
    <button type="button" class="button button--primary screen-only" @click="print">Yazdır</button>
  </section>
</template>

<style scoped>
.qr {
  display: grid;
  gap: 1rem;
}

.label {
  justify-self: center;
  width: min(100%, 20rem);
  padding: 1.25rem 1rem;
  border: 2px solid #000;
  border-radius: 16px;
  background: #fff;
  color: #000;
  text-align: center;
}

h2 {
  font-size: 2.25rem;
  font-weight: 800;
  line-height: 1.1;
  letter-spacing: -0.02em;
}

svg {
  display: block;
  width: 100%;
}

.label p {
  font-size: 1.25rem;
  font-weight: 700;
}

.address {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  text-align: center;
  overflow-wrap: anywhere;
}

@media print {
  .label {
    width: 8cm;
  }
}
</style>
