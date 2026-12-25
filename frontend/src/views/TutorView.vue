<script setup lang="ts">
import { onMounted, ref } from 'vue'
import ActivityList from '@/components/panel/ActivityList.vue'
import { EXAM_PAGES } from '@/config/exams'
import { accountExamId } from '@/lastExam'
import { profile, refreshProfile } from '@/profile'
import { tutorApi, type TutorCode, type TutorStudent } from '@/tutor'

// Widok korepetytora: kod dla nowego ucznia i lista własnych uczniów.
const students = ref<TutorStudent[]>([])
const code = ref<TutorCode | null>(null)
const problem = ref('')
const loaded = ref(false)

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
    await refreshProfile()
    if (profile.value?.is_tutor) students.value = await tutorApi.students()
    loaded.value = true
  }),
)

function newCode() {
  return attempt(async () => {
    code.value = await tutorApi.newCode()
  })
}

function rename(student: TutorStudent, nickname: string) {
  if (nickname.trim() === (student.nickname ?? '')) return
  return attempt(async () => {
    await tutorApi.rename(student.id, nickname)
    student.nickname = nickname.trim() || null
  })
}

function remove(student: TutorStudent) {
  return attempt(async () => {
    await tutorApi.remove(student.id)
    students.value = students.value.filter((row) => row.id !== student.id)
  })
}

function validUntil(at: string): string {
  return new Date(at).toLocaleString('pl-PL', { dateStyle: 'medium', timeStyle: 'short' })
}
</script>

<template>
  <main class="tutor">
    <RouterLink class="tutor__back" :to="EXAM_PAGES[accountExamId]">Wróć do mapy</RouterLink>
    <h1 class="tutor__title">Moi uczniowie</h1>
    <p v-if="problem" class="tutor__problem" role="alert">{{ problem }}</p>

    <p v-if="loaded && !profile?.is_tutor">
      To konto nie ma roli korepetytora. Nadaje ją administrator.
    </p>
    <template v-else-if="loaded">
      <section class="tutor__card" aria-labelledby="tutor-code">
        <h2 id="tutor-code">Kod dla ucznia</h2>
        <p class="tutor__hint">
          Uczeń wpisuje kod w ustawieniach konta. Kod działa raz i przez 24 godziny. Nowy kod
          unieważnia poprzedni.
        </p>
        <p v-if="code" class="tutor__code">
          <strong>{{ code.code }}</strong>
          <span class="tutor__hint">ważny do {{ validUntil(code.expires_at) }}</span>
        </p>
        <button class="button" type="button" @click="newCode">
          {{ code ? 'Nowy kod' : 'Wygeneruj kod' }}
        </button>
      </section>

      <section class="tutor__card" aria-labelledby="tutor-sheets">
        <h2 id="tutor-sheets">Moje arkusze</h2>
        <p class="tutor__hint">Ułóż arkusz z wybranych zadań. Zobaczą go tylko Twoi uczniowie.</p>
        <RouterLink class="button button--quiet" :to="{ name: 'tutor-sheets' }">
          Otwórz arkusze
        </RouterLink>
      </section>

      <section class="tutor__card" aria-labelledby="tutor-students">
        <h2 id="tutor-students">Lista</h2>
        <p v-if="!students.length" class="tutor__hint">Nikt jeszcze nie wpisał Twojego kodu.</p>
        <ul class="tutor__list">
          <li v-for="student in students" :key="student.id" class="tutor__student">
            <label class="tutor__name">
              <RouterLink :to="{ name: 'tutor-student', params: { id: student.id } }">
                {{ student.label }}
              </RouterLink>
              <input
                :value="student.nickname ?? ''"
                placeholder="Nazwa ucznia"
                maxlength="60"
                @change="rename(student, ($event.target as HTMLInputElement).value)"
              />
            </label>
            <button class="button button--quiet" type="button" @click="remove(student)">
              Odłącz
            </button>
          </li>
        </ul>
      </section>

      <section v-if="students.length" class="tutor__card" aria-labelledby="tutor-activity">
        <h2 id="tutor-activity">Kto kiedy był w aplikacji</h2>
        <ActivityList :load="tutorApi.activity" />
      </section>
    </template>
  </main>
</template>

<style scoped>
.tutor {
  display: grid;
  gap: 1.5rem;
  max-width: 44rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.tutor__back {
  justify-self: start;
}

.tutor__title {
  font-size: clamp(1.75rem, 1.4rem + 1.2vw, 2.5rem);
  font-weight: 800;
  font-stretch: 75%;
  text-transform: uppercase;
}

.tutor__card {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
  padding: clamp(1.25rem, 1rem + 1vw, 2rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.tutor__card h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

.tutor__hint {
  color: var(--ink-soft);
}

.tutor__code {
  display: grid;
  gap: 0.25rem;
}

.tutor__code strong {
  font-size: 2rem;
  letter-spacing: 0.15em;
}

.tutor__list {
  display: grid;
  gap: 0.75rem;
  width: 100%;
  padding: 0;
  list-style: none;
}

.tutor__student {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  justify-content: space-between;
  gap: 0.75rem;
  padding-bottom: 0.75rem;
  border-bottom: 1px solid var(--hairline);
}

.tutor__name {
  display: grid;
  flex: 1 1 14rem;
  gap: 0.25rem;
  min-width: 0;
}

.tutor__name input {
  padding: 0.45rem 0.7rem;
  border: 2px solid var(--ink);
  border-radius: 0.6rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
}

.tutor__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
