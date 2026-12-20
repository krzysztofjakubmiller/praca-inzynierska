<script setup lang="ts">
import { onMounted, ref } from 'vue'
import StudentBriefs from '@/components/panel/StudentBriefs.vue'
import { EXAMS } from '@/config/exams'
import type { StatsIn } from '@/profile'
import type { SolvedSheet } from '@/sheets'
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

const briefsApi = {
  briefs: tutorApi.briefs,
  writeBrief: tutorApi.writeBrief,
  removeBrief: tutorApi.removeBrief,
}

onMounted(async () => {
  try {
    student.value = await tutorApi.student(studentId)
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
      <h1 class="tutor-student__title">{{ student.nickname ?? student.email }}</h1>
      <p v-if="student.nickname" class="tutor-student__hint">{{ student.email }}</p>
      <p v-if="!student.exams.length" class="tutor-student__hint">
        Uczeń nie wybrał jeszcze egzaminu.
      </p>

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
            {{ day(sheet.finished_at) }}: {{ sheet.title ?? `${sheet.source} ${sheet.year}` }}
            <template v-if="sheet.variant_name">({{ sheet.variant_name }})</template>,
            <strong>{{ sheet.points }}/{{ sheet.max_points }} pkt</strong>
          </li>
        </ul>
      </section>

      <StudentBriefs :student-id="studentId" :api="briefsApi" />
    </template>
  </main>
</template>

<style scoped>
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
