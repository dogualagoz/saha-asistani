<script setup lang="ts">
import SavedRecord from './SavedRecord.vue'
import type { Relation } from './api'

defineProps<{
  savedId?: string
  disabled: boolean
  /** Kılavuzla çelişen çözümün düğmesi yeşil olmaz, onaylanmış gibi görünür. */
  relation?: Relation
}>()
defineEmits<{ save: []; undone: [] }>()
</script>

<template>
  <SavedRecord v-if="savedId" :id="savedId" @undone="$emit('undone')" />
  <button
    v-else
    type="button"
    :class="['button', 'button--small', { 'button--success': relation !== 'conflicts' }]"
    :disabled="disabled"
    @click="$emit('save')"
  >
    İşe yaradı
  </button>
</template>
