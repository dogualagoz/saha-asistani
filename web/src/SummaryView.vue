<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { duration, fetchSummary, type Summary } from './api'

const props = defineProps<{ machineId: string }>()

const summary = ref<Summary>()
const error = ref('')

const sum = (values: (number | null)[]) => values.reduce<number>((a, b) => a + (b ?? 0), 0)
const count = computed(() => sum(summary.value?.faults.map((fault) => fault.count) ?? []))
const timed = computed(() => sum(summary.value?.faults.map((fault) => fault.timed) ?? []))
const total = computed(() => sum(summary.value?.faults.map((fault) => fault.total_minutes) ?? []))

onMounted(async () => {
  try {
    summary.value = await fetchSummary(props.machineId)
  } catch (reason) {
    error.value = (reason as Error).message
  }
})
</script>

<template>
  <section>
    <h2 class="title">Özet</h2>
    <p v-if="error" class="error" role="alert">{{ error }}</p>
    <template v-if="summary">
      <p class="soft">Son {{ summary.days }} günde kaydedilen arızalar</p>

      <dl>
        <div>
          <dt>Arıza</dt>
          <dd>{{ count }}</dd>
        </div>
        <div>
          <dt>Ortalama süre</dt>
          <dd>{{ timed ? duration(total / timed) : '–' }}</dd>
        </div>
        <div>
          <dt>Toplam süre</dt>
          <dd>{{ timed ? duration(total) : '–' }}</dd>
        </div>
      </dl>
      <p v-if="count" class="soft note">Süre, {{ count }} kaydın {{ timed }} tanesinde yazılı.</p>
      <p v-else class="panel">Henüz kayıt yok. İşe yarayan adıma dokununca burada görünür.</p>

      <div v-if="summary.faults.length">
        <h3 class="heading">En çok tekrarlayan</h3>
        <ol class="rows">
          <li v-for="fault in summary.faults" :key="fault.text">
            <div class="line">
              <p class="fault">{{ fault.text }}</p>
              <p class="times">{{ fault.count }} kez</p>
            </div>
            <p v-if="fault.average_minutes" class="soft">
              Ortalama {{ duration(fault.average_minutes) }}, toplam {{ duration(fault.total_minutes!) }}
            </p>
            <p v-if="fault.last_fix" class="soft">Son çözüm: {{ fault.last_fix }}</p>
          </li>
        </ol>
      </div>

      <a v-if="summary.open_questions" class="button" :href="`/m/${machineId}/sorular`">
        Cevabı olmayan {{ summary.open_questions }} soru var
      </a>
    </template>
  </section>
</template>

<style scoped>
section {
  display: grid;
  gap: 1.25rem;
}

.title + .soft {
  margin-top: -0.75rem;
}

dl {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  margin: 0;
  border-block: 1px solid var(--line);
}

dl > div {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 0.25rem;
  padding: 0.875rem 0.75rem;
}

dl > div:first-child {
  padding-left: 0;
}

dl > div + div {
  border-left: 1px solid var(--line);
}

dt {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

dd {
  margin: 0;
  font-size: 1.375rem;
  font-weight: 700;
  line-height: 1.2;
}

.note {
  margin-top: -0.75rem;
  font-size: 0.875rem;
}

li {
  padding: 0.875rem 0;
}

li .soft {
  font-size: 0.9375rem;
}

.line {
  display: flex;
  justify-content: space-between;
  gap: 1rem;
}

.fault {
  font-weight: 600;
  overflow-wrap: anywhere;
}

.times {
  font-weight: 700;
  white-space: nowrap;
}
</style>
