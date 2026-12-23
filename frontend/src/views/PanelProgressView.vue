<script setup lang="ts">
import { nextTick, onMounted, ref } from 'vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import SolvedTasks from '@/components/panel/SolvedTasks.vue'
import { panelApi, type SolvedTask, type StartedSheet, type Student } from '@/panel/api'
import { useProblems, when } from '@/panel/format'
import { sheetTitle } from '@/sheets'
import '@/assets/panel.css'

const { problems, run } = useProblems()
const started = ref<StartedSheet[]>([])
const students = ref<Student[]>([])
const studentId = ref<number | null>(null)
// Zadania wybranego arkusza albo ucznia, od najnowszego.
const solved = ref<{ title: string; tasks: SolvedTask[] } | null>(null)
const details = ref<HTMLElement | null>(null)

onMounted(() =>
  run(async () => {
    const [sheets, rows] = await Promise.all([panelApi.startedSheets(), panelApi.students()])
    started.value = sheets
    students.value = rows
  }),
)

function showSheet(sheet: StartedSheet) {
  studentId.value = null
  return show(`${sheetTitle(sheet)}, ${sheet.student}`, panelApi.startedSheet(sheet.id))
}

function showStudent() {
  const student = students.value.find((row) => row.id === studentId.value)!
  return show(student.label, panelApi.studentHistory(student.id))
}

function show(title: string, tasks: Promise<SolvedTask[]>) {
  return run(async () => {
    solved.value = { title, tasks: await tasks }
    await nextTick()
    // Na telefonie lista zadań jest pod ekranem i bez tego nie widać, że coś się otworzyło.
    details.value?.scrollIntoView({ block: 'start' })
  })
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <p><RouterLink :to="{ name: 'panel-sheets' }">Arkusze uczniów</RouterLink> · Postęp</p>

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section class="panel__card">
      <h2>Zaczęte arkusze ({{ started.length }})</h2>
      <p>
        Odpowiedzi zapisują się, gdy uczeń sprawdzi zadanie, przejdzie do innego albo wyjdzie
        z arkusza.
      </p>
      <ul v-if="started.length" class="progress">
        <li v-for="sheet in started" :key="sheet.id" class="progress__item">
          <button type="button" class="progress__open" @click="showSheet(sheet)">
            {{ sheetTitle(sheet) }}
          </button>
          <span>{{ sheet.student }}</span>
          <span>
            Zrobione {{ sheet.done }} z {{ sheet.tasks }} zadań ·
            {{ sheet.points }}/{{ sheet.done_points }} pkt
          </span>
          <span class="progress__when">
            Zaczęty {{ when(sheet.started_at) }}, ostatnie zadanie {{ when(sheet.last_at) }}
          </span>
        </li>
      </ul>
    </section>

    <section class="panel__card">
      <h2>Historia ucznia</h2>
      <label>
        Uczeń
        <select v-model="studentId" @change="showStudent">
          <option :value="null" disabled>Wybierz ucznia</option>
          <option v-for="row in students" :key="row.id" :value="row.id">{{ row.label }}</option>
        </select>
      </label>
    </section>

    <section v-if="solved" ref="details" class="panel__card">
      <h2>{{ solved.title }} ({{ solved.tasks.length }})</h2>
      <SolvedTasks v-if="solved.tasks.length" :tasks="solved.tasks" />
      <p v-else>Ten uczeń nie rozwiązał jeszcze żadnego zadania.</p>
    </section>
  </main>
</template>

<style scoped>
.progress {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}

.progress__item {
  display: grid;
  gap: 0.2rem;
  padding-block: 0.75rem;
  border-top: 1px solid var(--hairline);
  overflow-wrap: anywhere;
  font-variant-numeric: tabular-nums;
}

.progress__when {
  color: var(--ink-soft);
  font-size: 0.9rem;
}

.progress__open {
  justify-self: start;
  min-height: 2.75rem;
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  font-weight: 650;
  text-align: left;
  text-decoration: underline;
  cursor: pointer;
}
</style>
