<script setup lang="ts">
import { onMounted, ref } from 'vue'
import AssignHomework from '@/components/homework/AssignHomework.vue'
import AccountData from '@/components/panel/AccountData.vue'
import BookTopics from '@/components/panel/BookTopics.vue'
import StudentBriefs from '@/components/panel/StudentBriefs.vue'
import { EXAMS } from '@/config/exams'
import { profile, type StatsIn } from '@/profile'
import { sheetTitle, type SolvedSheet } from '@/sheets'
import { tutorApi, type TutorStudentDetails } from '@/tutor'
import '@/assets/panel.css'

const props = defineProps<{ id: string }>()
const studentId = Number(props.id)

interface ExamOverview {
  id: string
  name: string
  stats: StatsIn
  sheets: SolvedSheet[]
}

const student = ref<TutorStudentDetails | null>(null)
const exams = ref<ExamOverview[]>([])
const problem = ref('')
// Zaznaczenia przed zapisem, według egzaminu. Na E8 są to numery tematów z książki.
const studied = ref<Record<string, string[]>>({})
const saved = ref(false)

const briefsApi = {
  briefs: tutorApi.briefs,
  writeBrief: tutorApi.writeBrief,
  removeBrief: tutorApi.removeBrief,
}

onMounted(async () => {
  try {
    student.value = await tutorApi.student(studentId)
    studied.value = Object.fromEntries(
      student.value.exams.map((exam) => [exam, [...(student.value!.studied_topics[exam] ?? [])]]),
    )
    exams.value = await Promise.all(
      EXAMS.filter((exam) => student.value!.exams.includes(exam.id)).map(async (exam) => ({
        id: exam.id,
        name: exam.name,
        stats: await tutorApi.stats(studentId, exam.id),
        sheets: await tutorApi.sheets(studentId, exam.id),
      })),
    )
  } catch (error) {
    problem.value = (error as Error).message
  }
})

async function saveTopics() {
  problem.value = ''
  try {
    const result = await tutorApi.saveTopics(studentId, studied.value)
    student.value!.studied_topics = result.studied_topics
    saved.value = true
  } catch (error) {
    problem.value = (error as Error).message
  }
}

function examName(id: string): string {
  return EXAMS.find((exam) => exam.id === id)?.name ?? id
}

// Ostatnie dwa tygodnie z kalendarza nauki, który backend podaje dzień po dniu.
function lastTwoWeeks(stats: StatsIn): number {
  return stats.days.slice(-14).reduce((sum, count) => sum + count, 0)
}

function day(moment: string): string {
  return new Date(moment).toLocaleDateString('pl-PL', { day: 'numeric', month: 'long' })
}
</script>

<template>
  <main class="tutor-student">
    <RouterLink class="tutor-student__back" :to="{ name: 'tutor' }">Moi uczniowie</RouterLink>
    <p v-if="problem" class="tutor-student__problem" role="alert">{{ problem }}</p>

    <template v-if="student">
      <h1 class="tutor-student__title">{{ student.nickname ?? student.label }}</h1>
      <p v-if="student.nickname" class="tutor-student__hint">{{ student.label }}</p>
      <p v-if="!student.exams.length" class="tutor-student__hint">
        Uczeń nie wybrał jeszcze egzaminu.
      </p>

      <AssignHomework v-else :student="student" />

      <section v-if="profile?.is_admin" class="tutor-student__card">
        <h2>Koszt AI i wszystkie dane</h2>
        <AccountData :account-id="studentId" :load="tutorApi.data" />
      </section>

      <section
        v-for="exam in exams"
        :key="exam.id"
        class="tutor-student__card"
        :aria-label="exam.name"
      >
        <h2>{{ exam.name }}</h2>
        <dl class="tutor-student__numbers">
          <div>
            <dt>Zadania w ostatnich 14 dniach</dt>
            <dd>{{ lastTwoWeeks(exam.stats) }}</dd>
          </div>
          <div>
            <dt>Skuteczność ostatnich zadań</dt>
            <dd>
              {{
                exam.stats.recent_score === null
                  ? 'brak'
                  : `${Math.round(exam.stats.recent_score * 100)}%`
              }}
            </dd>
          </div>
          <div>
            <dt>Zaległe powtórki</dt>
            <dd>{{ exam.stats.overdue }}</dd>
          </div>
        </dl>
        <h3>Rozwiązane arkusze</h3>
        <p v-if="!exam.sheets.length" class="tutor-student__hint">Jeszcze żadnego.</p>
        <ul class="tutor-student__sheets">
          <li v-for="sheet in exam.sheets" :key="sheet.id">
            {{ day(sheet.finished_at) }}: {{ sheetTitle({ ...sheet, variant_name: null }) }}
            <template v-if="sheet.variant_name">({{ sheet.variant_name }})</template>,
            <strong>{{ sheet.points }}/{{ sheet.max_points }} pkt</strong>
          </li>
        </ul>
      </section>

      <form v-if="student.exams.length" class="tutor-student__card" @submit.prevent="saveTopics">
        <h2>Tematy przerobione na zajęciach</h2>
        <template v-if="studied.e8">
          <p class="tutor-student__hint">
            Tematy są jak w książce „Teraz egzamin ósmoklasisty” Nowej Ery. Stacja na mapie ucznia
            jest zrobiona, gdy zaznaczone tematy wystarczają do większości jej zadań. Do powtórek
            dochodzą wtedy z niej nowe zadania.
          </p>
          <BookTopics v-model="studied.e8" @update:model-value="saved = false" />
        </template>
        <p v-else class="tutor-student__hint">
          Zaznaczony temat jest na mapie ucznia zrobiony w całości, a do powtórek dochodzą z niego
          nowe zadania.
        </p>
        <fieldset v-for="(topics, exam) in student.topics" :key="exam" class="studied">
          <legend>{{ examName(exam) }} ({{ studied[exam]!.length }})</legend>
          <label v-for="topic in topics" :key="topic.code" class="studied__topic">
            <input
              v-model="studied[exam]"
              type="checkbox"
              :value="topic.code"
              @change="saved = false"
            />
            {{ topic.name }}
          </label>
        </fieldset>
        <button type="submit" class="button">Zapisz</button>
        <p v-if="saved" role="status">Zapisano.</p>
      </form>

      <StudentBriefs :student-id="studentId" :api="briefsApi" />
    </template>
  </main>
</template>

<style scoped>
.studied {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(14rem, 1fr));
  gap: 0.35rem 1rem;
  margin: 0;
  padding: 0;
  border: 0;
}

.studied legend {
  margin-bottom: 0.5rem;
  font-weight: 700;
}

.studied__topic {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.tutor-student__card .button {
  justify-self: start;
}

.tutor-student {
  display: grid;
  gap: 1.25rem;
  max-width: 44rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.tutor-student__back {
  justify-self: start;
}

.tutor-student__title {
  font-size: clamp(1.75rem, 1.4rem + 1.2vw, 2.5rem);
  font-weight: 800;
  font-stretch: 75%;
  overflow-wrap: anywhere;
}

.tutor-student__card {
  display: grid;
  gap: 0.75rem;
  padding: clamp(1.25rem, 1rem + 1vw, 2rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.tutor-student__card h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

.tutor-student__numbers {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(10rem, 1fr));
  gap: 0.75rem;
}

.tutor-student__numbers dt {
  color: var(--ink-soft);
}

.tutor-student__numbers dd {
  margin: 0;
  font-size: 1.5rem;
  font-weight: 750;
}

.tutor-student__sheets {
  display: grid;
  gap: 0.35rem;
  padding: 0;
  list-style: none;
}

.tutor-student__hint {
  color: var(--ink-soft);
}

.tutor-student__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
