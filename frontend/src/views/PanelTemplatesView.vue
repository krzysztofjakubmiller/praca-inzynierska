<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import TemplatePreviewList from '@/components/panel/TemplatePreviewList.vue'
import MathText from '@/components/task/MathText.vue'
import { panelApi, type ExamOptions, type TaskSummary, type TopicTemplate } from '@/panel/api'
import { TEMPLATE_STATUS_LABELS, formulaNote, taskNumber, useProblems } from '@/panel/format'
import '@/assets/panel.css'

const { problems, run } = useProblems()
const route = useRoute()
const router = useRouter()

function fromQuery(name: string) {
  const value = route.query[name]
  return typeof value === 'string' ? value : ''
}

// Filtry siedzą w adresie, żeby wybrany arkusz albo temat dało się zapisać w zakładkach.
const exams = ref<ExamOptions[]>([])
const filters = ref({
  exam: fromQuery('egzamin'),
  sheet: fromQuery('arkusz'),
  topic: fromQuery('temat'),
  template: fromQuery('szablon'),
  commented: fromQuery('komentarze'),
})
const tasks = ref<TaskSummary[]>([])
// Podgląd wszystkich szablonów wybranego tematu albo arkusza; null, dopóki nikt go nie otworzy.
const topicPreview = ref<TopicTemplate[] | null>(null)
const notice = ref('')
const busy = ref(false)

const chosenExam = computed(() => exams.value.find((exam) => exam.code === filters.value.exam))
const group = computed(() => ({
  exam: filters.value.exam,
  topic: filters.value.topic,
  sheet: filters.value.sheet,
}))
const waiting = computed(
  () => tasks.value.filter((task) => task.template_status === 'do-sprawdzenia').length,
)

function filtersQuery() {
  const { exam, sheet, topic, template, commented } = filters.value
  const query = {
    egzamin: exam,
    arkusz: sheet,
    temat: topic,
    szablon: template,
    komentarze: commented,
  }
  return Object.fromEntries(Object.entries(query).filter(([, value]) => value))
}

watch(
  filters,
  () => {
    router.replace({ query: filtersQuery() })
    return run(async () => {
      topicPreview.value = null
      notice.value = ''
      ;[tasks.value, exams.value] = await Promise.all([
        panelApi.tasks(filters.value),
        panelApi.options(),
      ])
    })
  },
  { deep: true, immediate: true },
)

// Serwer losuje warianty dla każdego szablonu, więc to trwa nawet pół minuty.
const loading = ref(false)

function loadTopicPreview() {
  loading.value = true
  return run(async () => {
    topicPreview.value = await panelApi.groupTemplates(group.value)
  }).finally(() => {
    loading.value = false
  })
}

// Backend sprawdza każdy szablon od nowa, więc przy dużym temacie to trwa kilkanaście sekund.
function acceptTopic() {
  if (!window.confirm('Zaakceptować wszystkie wybrane szablony, które przejdą sprawdzanie?')) return
  busy.value = true
  return run(async () => {
    const { accepted, failed } = await panelApi.acceptGroupTemplates(group.value)
    const failedIds = failed.length ? ` (id ${failed.join(', ')})` : ''
    notice.value = `Zaakceptowane: ${accepted.length}. Nie przeszły sprawdzania: ${failed.length}${failedIds}.`
    tasks.value = await panelApi.tasks(filters.value)
    if (topicPreview.value) await loadTopicPreview()
  }).finally(() => {
    busy.value = false
  })
}

watch(
  () => filters.value.exam,
  () => {
    filters.value.topic = ''
    filters.value.sheet = ''
  },
)
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section class="panel__card">
      <h2>Szablony wariantów ({{ tasks.length }})</h2>

      <div class="templates__filters">
        <label>
          Egzamin
          <select v-model="filters.exam">
            <option value="">wszystkie</option>
            <option v-for="exam in exams" :key="exam.code" :value="exam.code">
              {{ exam.name }}
            </option>
          </select>
        </label>
        <label>
          Arkusz
          <select v-model="filters.sheet" :disabled="!filters.exam">
            <option value="">wszystkie</option>
            <option v-for="sheet in chosenExam?.sheets" :key="sheet.code" :value="sheet.code">
              {{ sheet.name }} ({{ sheet.tasks }})
            </option>
          </select>
        </label>
        <label>
          Temat
          <select v-model="filters.topic" :disabled="!filters.exam">
            <option value="">wszystkie</option>
            <option v-for="topic in chosenExam?.topics" :key="topic.code" :value="topic.code">
              {{ topic.name }}
            </option>
          </select>
        </label>
        <label>
          Szablon
          <select v-model="filters.template">
            <option value="">wszystkie</option>
            <option value="brak">bez szablonu</option>
            <option v-for="(label, status) in TEMPLATE_STATUS_LABELS" :key="status" :value="status">
              {{ label }}
            </option>
          </select>
        </label>
        <label>
          Komentarze
          <select v-model="filters.commented">
            <option value="">wszystkie</option>
            <option value="true">z komentarzami</option>
            <option value="false">bez komentarzy</option>
          </select>
        </label>
      </div>

      <div v-if="filters.exam && (filters.topic || filters.sheet)" class="templates__actions">
        <button type="button" class="button" :disabled="busy || !waiting" @click="acceptTopic">
          {{
            busy ? 'Sprawdzam…' : `Zaakceptuj wszystkie, które przeszły (${waiting} do sprawdzenia)`
          }}
        </button>
        <button
          type="button"
          class="button button--quiet"
          :disabled="loading"
          @click="loadTopicPreview"
        >
          {{ loading ? 'Wczytuję warianty…' : 'Pokaż warianty wszystkich naraz' }}
        </button>
      </div>
      <p v-if="notice" class="panel__notice">{{ notice }}</p>

      <ol v-if="topicPreview" class="templates__topic">
        <li v-for="item in topicPreview" :key="item.task_id">
          <p class="templates__meta">
            <RouterLink :to="{ name: 'panel-template', params: { id: item.task_id } }">
              id {{ item.task_id }} · {{ item.source }} {{ item.year }}{{ formulaNote(item) }}, nr
              {{ taskNumber(item) }}
            </RouterLink>
            <span class="panel__status" :data-status="item.review_status">
              {{ TEMPLATE_STATUS_LABELS[item.review_status] }}
            </span>
            {{ item.check_result.passed ? 'przeszedł sprawdzanie' : 'nie przeszedł sprawdzania' }}
          </p>
          <TemplatePreviewList
            :task-id="item.task_id"
            :items="item.preview"
            :comments="item.comments"
            @comments="item.comments = $event"
          />
        </li>
      </ol>

      <ol v-if="tasks.length" class="templates">
        <li v-for="task in tasks" :key="task.id">
          <RouterLink
            class="templates__row"
            :to="{ name: 'panel-template', params: { id: task.id } }"
          >
            <span class="templates__meta">
              id {{ task.id }} · {{ task.source }} {{ task.year }}{{ formulaNote(task) }}, nr
              {{ taskNumber(task) }} ·
              {{ task.topic }}
            </span>
            <span
              v-if="task.template_status"
              class="panel__status"
              :data-status="task.template_status"
            >
              {{ TEMPLATE_STATUS_LABELS[task.template_status] }}
            </span>
            <span v-else class="templates__none">bez szablonu</span>
            <span v-if="task.open_comments" class="templates__comments">
              komentarze: {{ task.open_comments }}
            </span>
            <MathText class="templates__content" :text="task.content" />
          </RouterLink>
        </li>
      </ol>
      <p v-else>Brak zadań.</p>
    </section>
  </main>
</template>

<style scoped>
.templates__filters {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(14rem, 1fr));
  gap: 1rem;
}

.templates__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

/* Napis przycisku akceptacji jest długi i na telefonie wychodziłby poza ekran. */
.templates__actions .button {
  white-space: normal;
}

.templates__topic {
  display: grid;
  /* Bez tego najszersze zadanie rozpycha kolumnę i na telefonie wszystkie wychodzą poza ekran. */
  grid-template-columns: minmax(0, 1fr);
  gap: 2rem;
  list-style: none;
  padding: 0;
}

.templates__topic .templates__meta {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}

.templates {
  display: grid;
  border-top: 1px solid var(--hairline);
  list-style: none;
  padding: 0;
}

.templates li {
  border-bottom: 1px solid var(--hairline);
}

.templates__row {
  display: grid;
  grid-template-columns: 1fr auto;
  align-items: start;
  gap: 0.35rem 1rem;
  padding: 0.9rem 0.25rem;
  color: inherit;
  text-decoration: none;
}

.templates__row:hover {
  background: var(--ground);
}

.templates__meta {
  font-weight: 650;
}

.templates__none {
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 650;
}

.templates__comments {
  grid-column: 2;
  justify-self: end;
  font-size: 0.8rem;
  font-weight: 650;
}

.templates__content {
  grid-column: 1 / -1;
  color: var(--ink-soft);
}
</style>
