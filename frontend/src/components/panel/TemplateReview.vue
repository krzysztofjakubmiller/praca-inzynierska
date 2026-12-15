<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import TemplatePreviewList from '@/components/panel/TemplatePreviewList.vue'
import { panelApi, Rejected, type TemplateDetails } from '@/panel/api'
import { TEMPLATE_STATUS_LABELS, useProblems } from '@/panel/format'

const props = defineProps<{ taskId: number; exam: string }>()
const { problems, run } = useProblems()

const details = ref<TemplateDetails | null>(null)
const text = ref('')
const notice = ref('')

const check = computed(() => details.value?.check_result)
const canAccept = computed(
  () => check.value?.passed && details.value?.review_status !== 'sprawdzone',
)
const editedFromAi = computed(
  () =>
    details.value?.ai_body &&
    JSON.stringify(details.value.ai_body) !== JSON.stringify(details.value.body),
)

// Baza oddaje JSONB z kluczami w swojej kolejności (najpierw "answer"), a szablon czyta się
// najłatwiej od parametrów, przez treść, do liczb z oryginału.
const KEY_ORDER = [
  'params',
  'computed',
  'conditions',
  'content',
  'choices',
  'figures',
  'answer',
  'steps',
  'original',
]

function templateText(body: Record<string, unknown>): string {
  const keys = Object.keys(body).sort((a, b) => {
    const place = (key: string) => (KEY_ORDER.includes(key) ? KEY_ORDER.indexOf(key) : 99)
    return place(a) - place(b)
  })
  return JSON.stringify(Object.fromEntries(keys.map((key) => [key, body[key]])), null, 2)
}

function show(loaded: TemplateDetails | null) {
  details.value = loaded
  text.value = loaded ? templateText(loaded.body) : ''
}

watch(
  () => props.taskId,
  (id) =>
    run(async () => {
      notice.value = ''
      show(await panelApi.template(id))
    }),
  { immediate: true },
)

function save() {
  return run(async () => {
    let body: unknown
    try {
      body = JSON.parse(text.value)
    } catch {
      throw new Rejected(['Szablon: niepoprawny JSON'])
    }
    show(await panelApi.saveTemplate(props.taskId, body))
    notice.value = check.value?.passed ? 'Zapisano, szablon przeszedł sprawdzanie.' : 'Zapisano.'
  })
}

function accept() {
  return run(async () => {
    show(await panelApi.acceptTemplate(props.taskId))
    notice.value = 'Szablon zaakceptowany, uczniowie dostaną jego warianty.'
  })
}

function leaveWithoutVariant() {
  return run(async () => {
    show(await panelApi.templateWithoutVariant(props.taskId))
    notice.value =
      'Zadanie zostaje bez wariantu: w powtórkach i w arkuszu sprawdzającym jest oryginał.'
  })
}

function remove() {
  if (!window.confirm('Usunąć szablon tego zadania?')) return
  return run(async () => {
    await panelApi.removeTemplate(props.taskId)
    show(null)
    notice.value = 'Szablon usunięty.'
  })
}
</script>

<template>
  <section
    class="panel__card template"
    aria-labelledby="template-title"
    :style="{ '--figure-color': `var(--exam-${exam})` }"
  >
    <h2 id="template-title">Szablon wariantów</h2>

    <p v-if="!details" class="template__meta">
      Zadanie nie ma szablonu. Wklej JSON szablonu i zapisz.
    </p>
    <template v-else>
      <p class="template__meta">
        <span class="panel__status" :data-status="details.review_status">
          {{ TEMPLATE_STATUS_LABELS[details.review_status] }}
        </span>
        {{ details.read_model ?? details.read_method }}
      </p>
      <p v-if="check" class="template__meta">
        {{ check.passed ? 'Przeszedł sprawdzanie' : 'Nie przeszedł sprawdzania' }}
        <template v-if="check.draws">
          · spełniło warunki: {{ check.successful }} z {{ check.draws }} losowań · różnych
          wariantów: {{ check.distinct }}
        </template>
      </p>
      <ul v-if="check?.problems.length" class="panel__problems">
        <li v-for="problem in check.problems" :key="problem">{{ problem }}</li>
      </ul>
    </template>

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>
    <p v-else-if="notice" class="panel__notice">{{ notice }}</p>

    <label>
      Szablon (JSON)
      <textarea v-model="text" rows="14" spellcheck="false" />
    </label>

    <div class="template__actions">
      <button type="button" class="button" :disabled="!canAccept" @click="accept">
        Zaakceptuj
      </button>
      <button type="button" class="button button--quiet" @click="save">Sprawdź i zapisz</button>
      <button
        v-if="details"
        type="button"
        class="button button--quiet"
        :disabled="details.review_status === 'bez-wariantu'"
        @click="leaveWithoutVariant"
      >
        Bez wariantu
      </button>
      <button
        v-if="details"
        type="button"
        class="button button--quiet template__delete"
        @click="remove"
      >
        Usuń szablon
      </button>
    </div>

    <details v-if="editedFromAi">
      <summary>Szablon od AI przed poprawkami</summary>
      <pre>{{ JSON.stringify(details?.ai_body, null, 2) }}</pre>
    </details>

    <TemplatePreviewList
      v-if="details?.preview.length"
      :task-id="taskId"
      :items="details.preview"
      :comments="details.comments"
      @comments="details.comments = $event"
    />
  </section>
</template>

<style scoped>
.template {
  margin-top: 1.5rem;
}

.template__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
  color: var(--ink-soft);
  font-weight: 600;
}

.template__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.template__delete {
  margin-left: auto;
  border-color: var(--panel-danger);
  color: var(--panel-danger);
}

.template__delete:hover {
  background: var(--panel-danger);
  color: #fff;
}
</style>
