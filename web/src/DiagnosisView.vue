<script setup lang="ts">
import { computed, nextTick, ref, watch } from 'vue'
import AppIcon from './AppIcon.vue'
import ManualSays from './ManualSays.vue'
import StepSources from './StepSources.vue'
import { RELATION_LABEL, type Cause, type Citation, type Diagnosis } from './api'
import { progressOf, type Result } from './conversation'

const props = defineProps<{ diagnosis: Diagnosis; closed: boolean }>()
defineEmits<{ open: [citation: Citation]; exhausted: [] }>()
defineSlots<{ found(props: { index: number }): unknown }>()

const results = defineModel<Result[]>('results', { default: () => [] })
const progress = computed(() => progressOf(props.diagnosis, results.value))
const cause = computed(() =>
  typeof progress.value.current === 'string' ? undefined : progress.value.current,
)
const found = computed(() => cause.value && results.value.includes('yes'))
const told = computed(() => cause.value?.sources[0]?.page === null)
const conflicts = computed(() => cause.value?.relation === 'conflicts')
const left = computed(() => props.diagnosis.causes.length - progress.value.ruledOut.length)

const section = ref<HTMLElement>()

/** Sıradaki soru ve kayıttan sonraki süre sorusu yazı kutusunun altında kalmasın. */
watch([results, () => props.closed], async () => {
  await nextTick()
  section.value?.scrollIntoView({ block: 'nearest', behavior: 'smooth' })
})

const answer = (result: Result) => (results.value = [...results.value, result])
const back = () => (results.value = results.value.slice(0, -1))

/** Verilmiş bir cevabı değiştirir: çözüm işe yaramadı ya da atlanan nedene bakıldı. */
const change = (from: Result, to: Result, target: Cause) => {
  const index = props.diagnosis.causes.indexOf(target) + (props.diagnosis.limit ? 1 : 0)
  results.value = results.value.map((value, i) => (i === index && value === from ? to : value))
}
</script>

<template>
  <section ref="section" class="diagnosis">
    <div class="head">
      <h3 class="heading">Adım adım bulalım</h3>
      <p v-if="found" class="soft">Neden bulundu</p>
      <p v-else-if="left" class="soft">{{ left }} neden mümkün</p>
    </div>

    <ul v-if="progress.ruledOut.length" class="out" aria-label="Elenenler">
      <li v-for="item in progress.ruledOut" :key="item.text"><AppIcon name="close" />{{ item.cause }}</li>
    </ul>

    <div v-if="progress.current === 'limit'" class="card">
      <p class="soft">Önce ölç, belki arıza değildir</p>
      <p class="ask">{{ diagnosis.limit!.text }}</p>
      <StepSources :step="diagnosis.limit!" @open="$emit('open', $event)" />
      <div class="answers">
        <button type="button" class="button button--tonal" @click="answer('yes')">
          Sınırın içinde
        </button>
        <button type="button" class="button button--tonal" @click="answer('no')">
          Sınırı aşıyor
        </button>
        <button type="button" class="button wide" @click="answer('skipped')">Ölçemiyorum</button>
      </div>
    </div>

    <div v-else-if="progress.current === 'normal'" class="card done">
      <p class="ask"><AppIcon name="check" />Bu normal, arıza değil</p>
      <p>{{ diagnosis.limit!.text }}</p>
      <StepSources :step="diagnosis.limit!" @open="$emit('open', $event)" />
      <button type="button" class="button" @click="results = ['no']">Yine de nedenlere bak</button>
    </div>

    <div v-else-if="cause && found" :class="['card', conflicts ? 'conflict' : 'done']">
      <p class="ask"><AppIcon :name="conflicts ? 'warning' : 'check'" />{{ cause.cause }}</p>
      <p class="step">{{ cause.text }}</p>
      <p v-if="told" :class="['relation', cause.relation]">{{ RELATION_LABEL[cause.relation] }}</p>
      <StepSources :step="cause" @open="$emit('open', $event)" />
      <ManualSays v-if="cause.manual" :step="cause.manual" @open="$emit('open', $event)" />
      <div class="answers">
        <slot name="found" :index="diagnosis.causes.indexOf(cause)" />
        <button
          v-if="!closed"
          type="button"
          class="button"
          @click="change('yes', 'failed', cause)"
        >
          Yaramadı
        </button>
      </div>
    </div>

    <div v-else-if="cause" class="card">
      <p class="ask">{{ cause.question }}</p>
      <p v-if="cause.work === 'open'" class="soft">Bakmak için parça sökmek gerekir.</p>
      <p v-if="told" :class="['relation', cause.relation]">{{ RELATION_LABEL[cause.relation] }}</p>
      <StepSources :step="cause" @open="$emit('open', $event)" />
      <div class="answers">
        <button type="button" class="button button--tonal" @click="answer('yes')">Evet</button>
        <button type="button" class="button button--tonal" @click="answer('no')">Hayır</button>
        <button type="button" class="button wide" @click="answer('skipped')">Bakamıyorum</button>
      </div>
    </div>

    <div v-else class="card">
      <template v-if="progress.unknown.length">
        <p class="ask">Bunlara bakılmadı</p>
        <p class="soft">Öbür nedenler elendi. Neden hâlâ bunlardan biri olabilir.</p>
        <ul class="rows">
          <li v-for="item in progress.unknown" :key="item.text">
            <p>{{ item.question }}</p>
            <div class="answers">
              <button type="button" class="button button--tonal" @click="change('skipped', 'yes', item)">
                Evet
              </button>
              <button type="button" class="button button--tonal" @click="change('skipped', 'no', item)">
                Hayır
              </button>
            </div>
          </li>
        </ul>
      </template>
      <p v-else class="ask">Bilinen nedenlerin hepsi elendi</p>
      <button v-if="!closed" type="button" class="button" @click="$emit('exhausted')">
        Kılavuzda başka ne var?
      </button>
    </div>

    <button v-if="results.length && !closed" type="button" class="undo" @click="back">
      Son cevabı geri al
    </button>
  </section>
</template>

<style scoped>
.diagnosis {
  display: grid;
  gap: 0.75rem;
  /* Üstte başlık çubuğu, altta yazı kutusu durur */
  scroll-margin: calc(var(--bar-height) + 1rem + env(safe-area-inset-top)) 0
    calc(6rem + env(safe-area-inset-bottom));
}

.head {
  display: flex;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.75rem;
}

.head .soft {
  font-size: 0.9375rem;
}

.out {
  display: grid;
  gap: 0.25rem;
  color: var(--ink-soft);
}

.out li,
.done .ask,
.conflict .ask {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.out svg {
  width: 1rem;
  height: 1rem;
}

.card {
  display: grid;
  gap: 0.5rem;
  padding: 1.125rem;
  border: 1px solid var(--line);
  border-radius: var(--radius);
}

.done {
  border-color: var(--accent);
}

.done .ask {
  color: var(--accent);
}

.conflict {
  border-color: var(--alarm);
}

.conflict .ask svg {
  color: var(--alarm);
}

.card > .relation {
  justify-self: start;
}

.ask {
  font-size: 1.1875rem;
  font-weight: 700;
  line-height: 1.35;
  overflow-wrap: anywhere;
}

.answers {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0.625rem;
  margin-top: 0.25rem;
}

.wide,
.answers > :only-child {
  grid-column: 1 / -1;
}

.card .rows > li {
  padding: 0.75rem 0;
}

.undo {
  justify-self: start;
  min-height: 48px;
  padding: 0;
  border: 0;
  background: transparent;
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 600;
}
</style>
