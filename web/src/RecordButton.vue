<script setup lang="ts">
import SavedRecord from './SavedRecord.vue'

defineProps<{ savedId?: string; disabled: boolean }>()
defineEmits<{ save: []; undone: [] }>()
</script>

<template>
  <SavedRecord v-if="savedId" :id="savedId" @undone="$emit('undone')" />
  <button
    v-else
    type="button"
    class="button button--tonal button--small"
    :disabled="disabled"
    @click="$emit('save')"
  >
    İşe yaradı
  </button>
</template>
