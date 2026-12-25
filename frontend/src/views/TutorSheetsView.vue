<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import TaskPicker from '@/components/homework/TaskPicker.vue'
import { EXAMS } from '@/config/exams'
import { topicChoices } from '@/homework'
import { taskNumber, topicTasks, type TopicTasks } from '@/practice'
import { tutorApi, type TutorSheet } from '@/tutor'
import { plural, TASK_FORMS } from '@/utils/plural'

// Tyle zadań przyjmuje serwer w jednym arkuszu.
const MAX_TASKS = 60

const sheets = ref<TutorSheet[] | null>(null)
const problem = ref('')
const saving = ref(false)

const title = ref('')
const exam = ref<string>(EXAMS[0]!.id)
const topic = ref('')
// Otwarte tematy zostają w pamięci, bo arkusz zbiera zadania z kilku.
const topics = ref<Record<string, TopicTasks>>({})
const taskIds = ref<number[]>([])

const chosen = computed(() =>
  taskIds.value.map((id) => {
    const owner = Object.values(topics.value).find(({ tasks }) => tasks.some((t) => t.id === id))!
    const task = owner.tasks.find((item) => item.id === id)!
    return {
      id,
      number: taskNumber(owner.topic.number, task.number_in_topic),
      topic: owner.topic.name,
      points: task.max_points,
    }
  }),
)
const points = computed(() => chosen.value.reduce((sum, task) => sum + task.points, 0))

async function attempt(action: () => Promise<void>) {
  problem.value = ''
  try {
    await action()
  } catch (error) {
    problem.value = (error as Error).message
  }
}

onMounted(() =>
  attempt(async () => {
    sheets.value = await tutorApi.ownSheets()
  }),
)

watch(exam, () => {
  topic.value = ''
  topics.value = {}
  taskIds.value = []
})

watch(topic, (code) =>
  attempt(async () => {
    if (!code || topics.value[code]) return
    const wanted = exam.value
    const loaded = await topicTasks(wanted, code)
    if (wanted === exam.value) topics.value[code] = loaded
  }),
)

async function save() {
  saving.value = true
  await attempt(async () => {
    sheets.value = await tutorApi.addSheet({
      exam: exam.value,
      title: title.value,
      task_ids: taskIds.value,
    })
    title.value = ''
    taskIds.value = []
  })
  saving.value = false
}

function remove(sheet: TutorSheet) {
  return attempt(async () => {
    sheets.value = await tutorApi.removeSheet(sheet.id)
  })
}

function examName(id: string): string {
  return EXAMS.find((item) => item.id === id)!.name
}
</script>

<template>
  <main class="tutor-sheets">
    <RouterLink class="tutor-sheets__back" :to="{ name: 'tutor' }">Moi uczniowie</RouterLink>
    <h1 class="tutor-sheets__title">Moje arkusze</h1>
    <p class="tutor-sheets__hint">
      Arkusz widzą tylko Twoi uczniowie, w „Arkuszach sprawdzających”. Na stronie ucznia możesz go
      zadać jako pracę domową.
    </p>
    <p v-if="problem" class="tutor-sheets__problem" role="alert">{{ problem }}</p>

    <form class="tutor-sheets__card" @submit.prevent="save">
      <h2>Nowy arkusz</h2>
      <label class="tutor-sheets__field">
        Nazwa
        <input v-model.trim="title" maxlength="120" required />
      </label>
      <label class="tutor-sheets__field">
        Egzamin
        <select v-model="exam">
          <option v-for="option in EXAMS" :key="option.id" :value="option.id">
            {{ option.name }}
          </option>
        </select>
      </label>
      <label class="tutor-sheets__field">
        Temat
        <select v-model="topic">
          <option value="" disabled>Wybierz z listy</option>
          <option v-for="choice in topicChoices(exam)" :key="choice.key" :value="choice.key">
            {{ choice.name }}
          </option>
        </select>
      </label>
      <TaskPicker v-if="topics[topic]" v-model="taskIds" :exam="exam" :topic="topics[topic]!" />

      <template v-if="chosen.length">
        <h3>
          W arkuszu: {{ chosen.length }} {{ plural(chosen.length, TASK_FORMS) }}, {{ points }} pkt
        </h3>
        <ol class="tutor-sheets__chosen">
          <li v-for="task in chosen" :key="task.id">
            <span>{{ task.topic }}, zadanie {{ task.number }} ({{ task.points }} pkt)</span>
            <button
              type="button"
              class="tutor-sheets__drop"
              :aria-label="`Wyrzuć zadanie ${task.number}`"
              @click="taskIds = taskIds.filter((id) => id !== task.id)"
            >
              Wyrzuć
            </button>
          </li>
        </ol>
      </template>
      <p v-if="chosen.length > MAX_TASKS" class="tutor-sheets__problem">
        Arkusz może mieć najwyżej {{ MAX_TASKS }} zadań.
      </p>
      <button
        type="submit"
        class="button"
        :disabled="!chosen.length || chosen.length > MAX_TASKS || saving"
      >
        Zapisz arkusz
      </button>
    </form>

    <section class="tutor-sheets__card" aria-labelledby="tutor-sheets-list">
      <h2 id="tutor-sheets-list">Zapisane</h2>
      <p v-if="sheets && !sheets.length" class="tutor-sheets__hint">
        Nie masz jeszcze żadnego arkusza.
      </p>
      <ul class="tutor-sheets__list">
        <li v-for="sheet in sheets" :key="sheet.id">
          <div>
            <RouterLink
              :to="{ name: 'sheet-print', params: { exam: sheet.exam, sheetKey: sheet.key } }"
            >
              {{ sheet.title }}
            </RouterLink>
            <p class="tutor-sheets__hint">
              {{ examName(sheet.exam) }} · {{ sheet.tasks }} {{ plural(sheet.tasks, TASK_FORMS) }} ·
              {{ sheet.points }} pkt · {{ sheet.minutes }} min
            </p>
          </div>
          <button type="button" class="button button--quiet" @click="remove(sheet)">Usuń</button>
        </li>
      </ul>
    </section>
  </main>
</template>

<style scoped>
.tutor-sheets {
  display: grid;
  gap: 1.25rem;
  max-width: 44rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.tutor-sheets__back {
  justify-self: start;
}

.tutor-sheets__title {
  font-size: clamp(1.75rem, 1.4rem + 1.2vw, 2.5rem);
  font-weight: 800;
  font-stretch: 75%;
  text-transform: uppercase;
}

.tutor-sheets__card {
  display: grid;
  gap: 1rem;
  min-width: 0;
  padding: clamp(1.25rem, 1rem + 1vw, 2rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.tutor-sheets__card h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

.tutor-sheets__card h3 {
  font-size: 1rem;
  font-weight: 700;
}

.tutor-sheets__card > .button {
  justify-self: start;
}

.tutor-sheets__field {
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  font-weight: 600;
}

.tutor-sheets__field :is(input, select) {
  width: 100%;
  min-width: 0;
  min-height: 3rem;
  padding: 0.45rem 0.7rem;
  border: 2px solid var(--ink);
  border-radius: 0.6rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  font-weight: 400;
}

.tutor-sheets__chosen {
  margin: 0;
  padding-left: 1.5rem;
}

.tutor-sheets__chosen li {
  padding-block: 0.15rem;
}

.tutor-sheets__drop {
  min-height: 2.25rem;
  margin-left: 0.5rem;
  padding: 0 0.25rem;
  border: 0;
  background: none;
  color: var(--danger);
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}

.tutor-sheets__list {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.tutor-sheets__list li {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--hairline);
}

.tutor-sheets__hint {
  color: var(--ink-soft);
}

.tutor-sheets__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
