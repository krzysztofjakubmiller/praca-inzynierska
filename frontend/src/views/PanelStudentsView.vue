<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import BookTopics from '@/components/panel/BookTopics.vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import StudentBriefs from '@/components/panel/StudentBriefs.vue'
import { panelApi, type ExamOptions, type Student } from '@/panel/api'
import { useProblems } from '@/panel/format'
import '@/assets/panel.css'

const { problems, run } = useProblems()
const students = ref<Student[]>([])
const exams = ref<ExamOptions[]>([])
const studentId = ref<number | null>(null)
// Zaznaczenia przed zapisem, według egzaminu, jak w profilu ucznia: na maturach kody tematów,
// na E8 numery tematów z książki.
const studied = ref<Record<string, string[]>>({})
const saved = ref(false)

const student = computed(() => students.value.find((row) => row.id === studentId.value))

onMounted(() =>
  run(async () => {
    const [studentRows, options] = await Promise.all([panelApi.students(), panelApi.options()])
    students.value = studentRows
    exams.value = options.filter((exam) => exam.code.startsWith('matura-'))
  }),
)

function choose() {
  saved.value = false
  studied.value = Object.fromEntries(
    [...exams.value.map((exam) => exam.code), 'e8'].map((exam) => [
      exam,
      [...(student.value!.studied_topics[exam] ?? [])],
    ]),
  )
}

function save() {
  return run(async () => {
    const result = await panelApi.saveStudiedTopics(studentId.value!, studied.value)
    student.value!.studied_topics = result.studied_topics
    saved.value = true
  })
}
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <section class="panel__card">
      <h2>Uczniowie</h2>
      <label>
        Uczeń
        <select v-model="studentId" @change="choose">
          <option :value="null" disabled>Wybierz ucznia</option>
          <option v-for="row in students" :key="row.id" :value="row.id">{{ row.label }}</option>
        </select>
      </label>
    </section>

    <StudentBriefs v-if="student" :key="student.id" :student-id="student.id" />

    <form v-if="student" class="panel__card" @submit.prevent="save">
      <h2>Tematy uczone</h2>
      <p>
        Zaznaczony temat jest na mapie ucznia zrobiony w całości, a na arkuszach jego zadania mają
        gwiazdkę. Do powtórek dochodzą z zaznaczonych tematów najwyżej 3 nowe zadania dziennie,
        każde z innego tematu, poza dziennym limitem ucznia. Po odznaczeniu wraca to, co uczeń
        zrobił sam.
      </p>
      <fieldset v-for="exam in exams" :key="exam.code" class="studied">
        <legend>{{ exam.name }} ({{ studied[exam.code]!.length }})</legend>
        <label v-for="topic in exam.topics" :key="topic.code" class="studied__topic">
          <input
            v-model="studied[exam.code]"
            type="checkbox"
            :value="topic.code"
            @change="saved = false"
          />
          {{ topic.name }}
        </label>
      </fieldset>
      <h3>Egzamin ósmoklasisty ({{ studied.e8!.length }})</h3>
      <p>
        Tematy są jak w książce „Teraz egzamin ósmoklasisty” Nowej Ery. Stacja na mapie jest
        zrobiona, gdy zaznaczone tematy wystarczają do większości jej zadań.
      </p>
      <BookTopics v-model="studied.e8!" @update:model-value="saved = false" />
      <button type="submit" class="button">Zapisz</button>
      <p v-if="saved" class="panel__notice" role="status">Zapisano.</p>
    </form>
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
  font-weight: 500;
}

.panel__card .button {
  justify-self: start;
}
</style>
