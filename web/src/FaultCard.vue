<script setup lang="ts">
import { computed, reactive, ref } from 'vue'
import AppIcon from './AppIcon.vue'
import ManualSays from './ManualSays.vue'
import StepSources from './StepSources.vue'
import { approveFault, deleteFault, RELATION_LABEL, type Citation, type Fault } from './api'

const props = defineProps<{ fault: Fault; open?: boolean }>()
const emit = defineEmits<{ open: [citation: Citation]; changed: [] }>()

const fixes = reactive<Record<number, string>>({})
const busy = ref(false)
const error = ref('')
const removing = ref(false)
const told = computed(() => props.fault.document === null)

async function run(action: () => Promise<unknown>) {
  if (busy.value) return
  busy.value = true
  error.value = ''
  try {
    await action()
    emit('changed')
  } catch (reason) {
    error.value = (reason as Error).message
  } finally {
    busy.value = false
  }
}

const approve = () => {
  const filled = Object.entries(fixes).filter(([, text]) => text.trim())
  return run(() => approveFault(props.fault.id, Object.fromEntries(filled)))
}
</script>

<template>
  <details :open="open">
    <summary>
      <span class="symptom">{{ fault.symptom }}</span>
      <span :class="['state', { approved: fault.approved }]">
        <AppIcon v-if="fault.approved" name="check" />{{ fault.approved ? 'Onaylı' : 'Onay bekliyor' }}
      </span>
      <AppIcon class="arrow" name="next" />
    </summary>

    <div class="body">
      <div v-if="fault.limit">
        <h4>Önce bu sınıra bakılır</h4>
        <p class="question">{{ fault.limit.text }}</p>
        <StepSources :step="fault.limit" quotes @open="$emit('open', $event)" />
      </div>

      <div v-for="step in fault.safety" :key="step.text" class="warning">
        <h4>Uyarı</h4>
        <p>{{ step.text }}</p>
        <StepSources :step="step" quotes @open="$emit('open', $event)" />
      </div>

      <ol class="rows">
        <li v-for="(cause, index) in fault.causes" :key="index">
          <p class="question">{{ cause.question }}</p>
          <p v-if="cause.text">Evetse: {{ cause.text }}</p>
          <template v-else>
            <label :for="`${fault.id}-${index}`">Evetse ne yapıyorsun?</label>
            <input
              :id="`${fault.id}-${index}`"
              v-model="fixes[index]"
              class="field"
              maxlength="300"
              placeholder="Yaz ya da söyle"
            />
          </template>
          <p v-if="told && fault.approved" :class="['relation', cause.relation]">
            {{ RELATION_LABEL[cause.relation] }}
          </p>
          <p v-else-if="cause.relation === 'unsafe'" class="relation unsafe">
            {{ RELATION_LABEL.unsafe }}, sorulmaz
          </p>
          <StepSources :step="cause" quotes @open="$emit('open', $event)" />
          <ManualSays v-if="cause.manual" :step="cause.manual" @open="$emit('open', $event)" />
        </li>
      </ol>

      <p v-if="error" class="error" role="alert">{{ error }}</p>
      <div class="buttons">
        <template v-if="removing">
          <button type="button" class="button" @click="removing = false">Vazgeç</button>
          <button
            type="button"
            class="button danger"
            :disabled="busy"
            @click="run(() => deleteFault(fault.id))"
          >
            Evet, kaldır
          </button>
        </template>
        <button v-else type="button" class="button" @click="removing = true">Kaldır</button>
        <button
          v-if="!fault.approved && !removing"
          type="button"
          class="button button--primary"
          :disabled="busy"
          @click="approve"
        >
          Doğru, kullan
        </button>
      </div>
    </div>
  </details>
</template>

<style scoped>
summary {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  min-height: 56px;
  padding: 0.5rem 0;
  cursor: pointer;
  list-style: none;
}

summary::-webkit-details-marker {
  display: none;
}

.symptom {
  flex: 1;
  font-weight: 600;
  overflow-wrap: anywhere;
}

.state {
  display: flex;
  align-items: center;
  gap: 0.25rem;
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 600;
  white-space: nowrap;
}

.state svg {
  width: 1rem;
  height: 1rem;
}

.approved {
  color: var(--accent);
}

.arrow {
  color: var(--ink-soft);
}

details[open] .arrow {
  transform: rotate(90deg);
}

.body {
  display: grid;
  gap: 0.75rem;
  padding-bottom: 1.25rem;
}

h4 {
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 600;
}

.warning {
  padding: 0.75rem 1rem 0.25rem;
  border-radius: var(--radius);
  background: var(--warning);
}

.warning h4,
.warning :deep(.sources) {
  color: var(--warning-ink);
}

li {
  padding: 0.75rem 0 0.25rem;
}

.question {
  font-weight: 600;
}

.relation {
  margin-top: 0.375rem;
}

label {
  display: block;
  margin: 0.375rem 0;
  color: var(--ink-soft);
}

.danger {
  background: var(--alarm);
  color: #fff;
}

.buttons {
  display: grid;
  grid-auto-columns: 1fr;
  grid-auto-flow: column;
  gap: 0.625rem;
}
</style>
