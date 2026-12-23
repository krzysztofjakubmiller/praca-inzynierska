<script setup lang="ts">
import { ref, useTemplateRef } from 'vue'
import { dayText, fieldValue, nextLesson } from '@/homework'
import { tutorApi, type TutorStudent, type TutorStudentDetails } from '@/tutor'

const props = defineProps<{ exam: string; topic: string; note: string; title: string }>()

const dialog = useTemplateRef('dialog')
const students = ref<TutorStudent[] | null>(null)
const student = ref<TutorStudentDetails | null>(null)
const due = ref('')
const assigned = ref(false)
const problem = ref('')
const busy = ref(false)

async function attempt(action: () => Promise<void>) {
  problem.value = ''
  busy.value = true
  try {
    await action()
  } catch (error) {
    problem.value = (error as Error).message
  }
  busy.value = false
}

function chooseAgain() {
  student.value = null
  assigned.value = false
}

function open() {
  chooseAgain()
  dialog.value?.showModal()
  return attempt(async () => {
    students.value = await tutorApi.students()
  })
}

function choose(id: number) {
  return attempt(async () => {
    const chosen = await tutorApi.student(id)
    due.value =
      chosen.lesson_weekday === null
        ? ''
        : fieldValue(nextLesson(chosen.lesson_weekday, new Date()))
    student.value = chosen
  })
}

function assign() {
  return attempt(async () => {
    await tutorApi.assign(student.value!.id, {
      exam: props.exam,
      kind: 'notatka',
      item_key: `${props.topic}/${props.note}`,
      task_count: null,
      task_ids: [],
      message: '',
      due_at: due.value || null,
    })
    assigned.value = true
  })
}

const nameOf = (person: TutorStudent) => person.nickname ?? person.label

defineExpose({ open })
</script>

<template>
  <dialog ref="dialog" class="assign-note" aria-labelledby="assign-note-title">
    <h2 id="assign-note-title">{{ assigned ? 'Zadane' : 'Zadaj jako pracę domową' }}</h2>
    <p>
      Notatka: <strong>{{ title }}</strong>
    </p>
    <p v-if="problem" class="assign-note__problem" role="alert">{{ problem }}</p>

    <template v-if="assigned">
      <p>
        Uczeń: <strong>{{ nameOf(student!) }}</strong
        ><br />
        Termin: <strong>{{ due ? dayText(due) : 'bez terminu' }}</strong>
      </p>
      <div class="assign-note__actions">
        <button type="button" class="button" @click="dialog?.close()">Gotowe</button>
        <button type="button" class="button button--quiet" @click="chooseAgain">
          Zadaj innemu uczniowi
        </button>
      </div>
    </template>

    <form v-else-if="student" class="assign-note__form" @submit.prevent="assign">
      <p>
        Uczeń: <strong>{{ nameOf(student) }}</strong>
      </p>
      <p v-if="!student.exams.includes(exam)" class="assign-note__problem">
        Ten uczeń nie ma u siebie tego egzaminu, więc nie otworzy tej notatki.
      </p>
      <label v-else class="assign-note__due">
        Na dzień (nieobowiązkowo)
        <input v-model="due" type="date" />
      </label>
      <div class="assign-note__actions">
        <button v-if="student.exams.includes(exam)" type="submit" class="button" :disabled="busy">
          Zadaj
        </button>
        <button type="button" class="button button--quiet" @click="chooseAgain">Inny uczeń</button>
      </div>
    </form>

    <template v-else>
      <p v-if="students && !students.length">
        Nie masz jeszcze uczniów. Kod dla ucznia jest na stronie
        <RouterLink :to="{ name: 'tutor' }">Moi uczniowie</RouterLink>.
      </p>
      <template v-else-if="students">
        <p>Wybierz ucznia:</p>
        <ul class="assign-note__students">
          <li v-for="person in students" :key="person.id">
            <button type="button" :disabled="busy" @click="choose(person.id)">
              {{ nameOf(person) }}
            </button>
          </li>
        </ul>
      </template>
      <div class="assign-note__actions">
        <button type="button" class="button button--quiet" @click="dialog?.close()">Anuluj</button>
      </div>
    </template>
  </dialog>
</template>

<style scoped>
.assign-note {
  width: min(28rem, calc(100vw - 2rem));
  max-height: calc(100svh - 2rem);
  margin: auto;
  padding: 1.5rem;
  border: 0;
  border-radius: 1.25rem;
  background: var(--surface);
  color: var(--ink);
}

.assign-note[open],
.assign-note__form {
  display: grid;
  gap: 1rem;
}

.assign-note::backdrop {
  background: rgb(0 0 0 / 45%);
}

.assign-note h2 {
  font-size: 1.25rem;
  font-weight: 750;
}

.assign-note__students {
  display: grid;
  gap: 0.5rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.assign-note__students button {
  width: 100%;
  min-height: 3rem;
  padding: 0.6rem 1rem;
  border: 1px solid var(--hairline);
  border-radius: var(--radius-small);
  background: none;
  color: var(--ink);
  font: inherit;
  font-weight: 650;
  text-align: left;
  overflow-wrap: anywhere;
  cursor: pointer;
}

.assign-note__students button:hover {
  border-color: var(--ink);
}

.assign-note__due {
  display: grid;
  gap: 0.25rem;
  font-weight: 600;
}

.assign-note__due input {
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

.assign-note__actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.assign-note__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
