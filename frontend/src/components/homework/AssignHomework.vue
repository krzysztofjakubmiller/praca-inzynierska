<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, useTemplateRef, watch } from 'vue'
import HomeworkList from '@/components/homework/HomeworkList.vue'
import TaskPicker from '@/components/homework/TaskPicker.vue'
import { EXAMS } from '@/config/exams'
import {
  fieldValue,
  homeworkTitle,
  KIND_NAMES,
  nextLesson,
  topicChoices,
  WEEKDAYS,
  type Choice,
  type Homework,
  type HomeworkKind,
  type Lesson,
} from '@/homework'
import { topicTasks, type TopicTasks } from '@/practice'
import { listCheckSheets, listSheets, sheetTitle } from '@/sheets'
import { notesInExam, topicName } from '@/theory'
import { tutorApi, type TutorStudentDetails } from '@/tutor'

const props = defineProps<{ student: TutorStudentDetails }>()

const works = ref<Homework[]>([])
const problem = ref('')
const saving = ref(false)
// Praca otwarta w formularzu do zmiany; null, gdy zadaje się nową.
const edited = ref<Homework | null>(null)
const form = useTemplateRef('form')

const lesson = ref<Lesson | null>(props.student.lesson)
const weekday = ref(lesson.value?.weekday ?? 0)
const lessonTime = ref(lesson.value?.time ?? '')

const exam = ref(props.student.exams[0]!)
const what = ref<HomeworkKind | 'caly-temat'>('temat')
const kind = computed(() => (what.value === 'caly-temat' ? 'temat' : what.value))
const item = ref('')
const taskCount = ref(10)
const taskIds = ref<number[]>([])
const due = ref(lessonField())
const message = ref('')

// Notatki stoją w grupach po temacie, reszta list jest płaska.
const choices = ref<{ label: string; items: Choice[] }[]>([])
const tasks = ref<TopicTasks | null>(null)

const byTopic = computed(() => kind.value === 'temat' || kind.value === 'zadania')
const ready = computed(() => !!item.value && (kind.value !== 'zadania' || taskIds.value.length > 0))
const nextLessonText = computed(() =>
  lesson.value
    ? nextLesson(lesson.value, new Date()).toLocaleString('pl-PL', {
        weekday: 'long',
        day: 'numeric',
        month: 'long',
        hour: '2-digit',
        minute: '2-digit',
      })
    : '',
)

// Najczęstsze terminy pod przyciskami; inny dzień wpisuje się w pole.
const dueOptions = computed(() => {
  if (!lesson.value) return []
  const option = (label: string, weeks: number) => {
    const date = nextLesson(lesson.value!, new Date(), weeks)
    const day = date.toLocaleDateString('pl-PL', {
      weekday: 'short',
      day: 'numeric',
      month: 'short',
    })
    return { label, day, value: fieldValue(date) }
  }
  return [
    option('Następne zajęcia', 0),
    option('Tydzień później', 1),
    { label: 'Bez terminu', day: '', value: '' },
  ]
})

function lessonField(): string {
  return lesson.value ? fieldValue(nextLesson(lesson.value, new Date())) : ''
}

async function attempt(action: () => Promise<void>) {
  problem.value = ''
  try {
    await action()
  } catch (error) {
    problem.value = (error as Error).message
  }
}

async function loadChoices(): Promise<{ label: string; items: Choice[] }[]> {
  if (kind.value === 'notatka') {
    return (await notesInExam(exam.value)).map(({ topic, notes }) => ({
      label: topicName(exam.value, topic),
      items: notes.map((note) => ({ key: `${topic}/${note.slug}`, name: note.title })),
    }))
  }
  if (kind.value === 'arkusz') {
    const [cke, check] = await Promise.all([listSheets(exam.value), listCheckSheets(exam.value)])
    const toChoice = (sheet: (typeof cke)[number]) => ({ key: sheet.key, name: sheetTitle(sheet) })
    return [
      { label: 'Arkusze CKE', items: cke.filter((sheet) => !sheet.variant_of).map(toChoice) },
      { label: 'Arkusze sprawdzające', items: check.map(toChoice) },
    ]
  }
  return [{ label: 'Tematy', items: topicChoices(exam.value) }]
}

watch(
  [exam, kind],
  () =>
    attempt(async () => {
      item.value = ''
      choices.value = []
      const wanted = `${exam.value} ${kind.value}`
      const loaded = await loadChoices()
      // Odpowiedź na poprzedni wybór może przyjść po szybkiej zmianie pola.
      if (wanted === `${exam.value} ${kind.value}`) choices.value = loaded
    }),
  { immediate: true },
)

watch([item, kind], () =>
  attempt(async () => {
    taskIds.value = []
    taskCount.value = 10
    tasks.value = null
    if (!item.value || !byTopic.value) return
    const topic = item.value
    const loaded = await topicTasks(exam.value, topic)
    if (topic !== item.value) return
    tasks.value = loaded
    taskCount.value = Math.min(taskCount.value, loaded.tasks.length)
  }),
)

onMounted(() =>
  attempt(async () => {
    works.value = await tutorApi.homework(props.student.id)
  }),
)

// Postęp ucznia widać bez odświeżania strony. Nieudane pobranie poczeka na następne.
async function refresh() {
  if (document.hidden) return
  const shown = works.value
  try {
    const fresh = await tutorApi.homework(props.student.id)
    // W międzyczasie korepetytor mógł coś zadać albo zmienić.
    if (works.value === shown) works.value = fresh
  } catch {}
}

const timer = window.setInterval(refresh, 30_000)
onBeforeUnmount(() => clearInterval(timer))

function saveLesson() {
  return attempt(async () => {
    const changed = { weekday: weekday.value, time: lessonTime.value }
    await tutorApi.saveLesson(props.student.id, changed)
    lesson.value = changed
    due.value = lessonField()
  })
}

async function assign() {
  saving.value = true
  await attempt(async () => {
    const work = {
      exam: exam.value,
      kind: kind.value,
      item_key: item.value,
      task_count: what.value === 'temat' ? taskCount.value : null,
      task_ids: taskIds.value,
      message: message.value,
      due_at: due.value ? new Date(due.value).toISOString() : null,
    }
    works.value = edited.value
      ? await tutorApi.changeHomework(props.student.id, edited.value.id, work)
      : await tutorApi.assign(props.student.id, work)
    clearForm()
  })
  saving.value = false
}

function clearForm() {
  edited.value = null
  item.value = ''
  message.value = ''
  due.value = lessonField()
}

async function edit(work: Homework) {
  problem.value = ''
  edited.value = work
  exam.value = work.exam
  what.value = work.whole_topic ? 'caly-temat' : work.kind
  message.value = work.message ?? ''
  due.value = work.due_at ? fieldValue(new Date(work.due_at)) : ''
  // Zmiana rodzaju czyści wybraną rzecz, a zmiana rzeczy zadania, więc wpisuje się je po kolei.
  await nextTick()
  item.value = work.item_key
  await nextTick()
  taskIds.value = work.tasks.map((task) => task.id)
  if (what.value === 'temat') taskCount.value = work.total!
  form.value?.scrollIntoView({ behavior: 'smooth' })
}

function remove(work: Homework) {
  return attempt(async () => {
    works.value = await tutorApi.removeHomework(props.student.id, work.id)
    if (edited.value?.id === work.id) clearForm()
  })
}
</script>

<template>
  <section class="assign" aria-labelledby="assign-title">
    <h2 id="assign-title">Praca domowa</h2>
    <p v-if="problem" class="assign__problem" role="alert">{{ problem }}</p>

    <form class="assign__lesson" @submit.prevent="saveLesson">
      <label class="assign__field">
        Zajęcia co tydzień
        <select v-model="weekday">
          <option v-for="(name, index) in WEEKDAYS" :key="name" :value="index">{{ name }}</option>
        </select>
      </label>
      <label class="assign__field">
        Godzina
        <input v-model="lessonTime" type="time" required />
      </label>
      <button type="submit" class="button button--quiet">Zapisz termin</button>
      <p v-if="lesson" class="assign__hint assign__wide">
        Najbliższe zajęcia: {{ nextLessonText }}. Ten termin wpisuje się sam przy zadawaniu.
      </p>
    </form>

    <form ref="form" class="assign__form" @submit.prevent="assign">
      <p v-if="edited" class="assign__wide">
        Zmieniasz zadaną pracę: <strong>{{ homeworkTitle(edited) }}</strong>
      </p>
      <label v-if="student.exams.length > 1" class="assign__field">
        Egzamin
        <select v-model="exam">
          <option
            v-for="option in EXAMS.filter((option) => student.exams.includes(option.id))"
            :key="option.id"
            :value="option.id"
          >
            {{ option.name }}
          </option>
        </select>
      </label>
      <label class="assign__field">
        Co zadać
        <select v-model="what">
          <option value="caly-temat">Cały temat</option>
          <option value="temat">Liczba zadań z tematu</option>
          <option value="zadania">{{ KIND_NAMES.zadania }}</option>
          <option value="notatka">{{ KIND_NAMES.notatka }}</option>
          <option value="arkusz">{{ KIND_NAMES.arkusz }}</option>
        </select>
      </label>
      <label class="assign__field">
        {{ byTopic ? 'Temat' : KIND_NAMES[kind] }}
        <select v-model="item" required>
          <option value="" disabled>Wybierz z listy</option>
          <optgroup v-for="group in choices" :key="group.label" :label="group.label">
            <option v-for="choice in group.items" :key="choice.key" :value="choice.key">
              {{ choice.name }}
            </option>
          </optgroup>
        </select>
      </label>
      <label v-if="what === 'temat'" class="assign__field">
        Ile zadań
        <input
          v-model.number="taskCount"
          type="number"
          min="1"
          :max="tasks?.tasks.length"
          required
        />
      </label>

      <p v-if="what === 'caly-temat' && tasks" class="assign__hint assign__wide">
        Zadań w temacie: {{ tasks.tasks.length }}. Zaliczają się też te, które uczeń zrobił
        wcześniej.
      </p>
      <TaskPicker
        v-if="kind === 'zadania' && tasks"
        v-model="taskIds"
        class="assign__wide"
        :exam="exam"
        :topic="tasks"
      />
      <p v-if="kind === 'arkusz'" class="assign__hint assign__wide">
        Własny arkusz ułożysz na stronie
        <RouterLink :to="{ name: 'tutor-sheets' }">Moje arkusze</RouterLink>.
      </p>

      <div
        v-if="dueOptions.length"
        class="assign__dues assign__wide"
        role="group"
        aria-label="Na kiedy"
      >
        <button
          v-for="option in dueOptions"
          :key="option.label"
          type="button"
          class="assign__due"
          :aria-pressed="due === option.value"
          @click="due = option.value"
        >
          <strong>{{ option.label }}</strong>
          <span v-if="option.day">{{ option.day }}</span>
        </button>
      </div>
      <label class="assign__field">
        {{ dueOptions.length ? 'Termin (możesz wpisać inny)' : 'Termin (nieobowiązkowy)' }}
        <input v-model="due" type="datetime-local" />
      </label>
      <label class="assign__field assign__wide">
        Wiadomość (nieobowiązkowa)
        <textarea v-model="message" rows="2" maxlength="500" />
      </label>
      <div class="assign__actions assign__wide">
        <button type="submit" class="button" :disabled="!ready || saving">
          {{ edited ? 'Zapisz zmiany' : 'Zadaj' }}
        </button>
        <button v-if="edited" type="button" class="button button--quiet" @click="clearForm">
          Anuluj
        </button>
      </div>
    </form>

    <p v-if="!works.length" class="assign__hint">Nic jeszcze nie zadano.</p>
    <HomeworkList v-else :works="works" for-tutor @edit="edit" @remove="remove" />
  </section>
</template>

<style scoped>
.assign {
  display: grid;
  gap: 1.25rem;
  padding: clamp(1.25rem, 1rem + 1vw, 2rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.assign > h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

.assign__lesson,
.assign__form {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr));
  gap: 0.75rem 1rem;
  align-items: end;
}

.assign__lesson {
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 9.5rem), 1fr));
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--hairline);
}

.assign__wide {
  grid-column: 1 / -1;
}

.assign__field {
  display: grid;
  gap: 0.25rem;
  min-width: 0;
  font-weight: 600;
}

.assign__field :is(input, select, textarea) {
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

.assign__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.75rem;
}

.assign__dues {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 0.5rem;
}

.assign__due {
  display: grid;
  align-content: center;
  min-height: 3.5rem;
  padding: 0.4rem 0.5rem;
  border: 2px solid var(--hairline);
  border-radius: 0.8rem;
  background: none;
  color: var(--ink);
  font: inherit;
  font-size: 0.9375rem;
  line-height: 1.3;
  cursor: pointer;
}

.assign__due:hover {
  border-color: var(--ink);
}

.assign__due[aria-pressed='true'] {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}

.assign__form .button {
  justify-self: start;
}

.assign__hint {
  color: var(--ink-soft);
}

.assign__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
