<script setup lang="ts">
import { onMounted, ref } from 'vue'
import ManualSays from './ManualSays.vue'
import SavedRecord from './SavedRecord.vue'
import { reviewRecord, type Citation, type Relation, type Review } from './api'

const props = defineProps<{ id: string; text?: string }>()
defineEmits<{ undone: []; open: [citation: Citation] }>()

const RESULT: Record<Relation, string> = {
  supports: 'Kılavuzla uyumlu.',
  absent: 'Kılavuzda geçmiyor. Usta kaydı olarak gösterilecek.',
  conflicts: 'Kılavuzla çelişiyor. Kaydın duruyor, kılavuzun dediğiyle yan yana gösterilecek.',
  unsafe: 'Güvenlik kuralına aykırı. Kaydın duruyor ama çözüm olarak değil, uyarı olarak çıkacak.',
  unchecked: 'Şu an kılavuzla karşılaştıramadım. Kaydın duruyor, sonra yeniden denenecek.',
}

const review = ref<Review>()

// Kayıt çoktan bitti. Karşılaştırma uzun sürse de hata verse de kaydı etkilemez.
onMounted(async () => {
  if (!props.text) return
  try {
    review.value = await reviewRecord(props.id)
  } catch {
    review.value = { relation: 'unchecked', manual: null }
  }
})
</script>

<template>
  <section class="own frame">
    <p class="step">{{ text ?? 'Arıza kaydedildi, çözümü yazılmadı.' }}</p>
    <SavedRecord :id="id" @undone="$emit('undone')" />
    <div v-if="text" role="status">
      <p v-if="!review" class="soft">Kılavuzla karşılaştırılıyor</p>
      <template v-else>
        <p :class="['result', review.relation]">{{ RESULT[review.relation] }}</p>
        <ManualSays v-if="review.manual" :step="review.manual" @open="$emit('open', $event)" />
      </template>
    </div>
  </section>
</template>

<style scoped>
.own {
  display: grid;
  gap: 0.75rem;
  padding: 1rem;
  overflow-wrap: anywhere;
}

.step {
  font-size: 1.0625rem;
  font-weight: 500;
}

.result {
  padding: 0.625rem 0.75rem;
  border: 1px solid var(--line);
  border-radius: var(--radius-small);
  background: var(--raised);
  font-size: 0.9375rem;
  font-weight: 500;
}

.supports {
  border-color: var(--accent-line);
  background: var(--accent-soft);
  color: var(--accent);
}

.conflicts,
.unsafe {
  border-color: var(--alarm-line);
  background: var(--alarm-soft);
  color: var(--alarm);
}
</style>
