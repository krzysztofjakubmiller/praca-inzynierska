<script setup lang="ts">
import { computed, nextTick, onMounted, ref, useTemplateRef } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import MatchingTable from '@/components/task/MatchingTable.vue'
import MathText from '@/components/task/MathText.vue'
import TrueFalseTable from '@/components/task/TrueFalseTable.vue'
import { EXAMS } from '@/config/exams'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import { panelApi } from '@/panel/api'
import { Rejected, splitInstructions, type PracticeTask } from '@/practice'
import { profile } from '@/profile'
import { keyText, loadSheet, sheetsPage, sheetTitle, taskNumber, type Sheet } from '@/sheets'
import { tutorApi } from '@/tutor'

// Arkusz do wydruku z przeglądarki (A4, także „Zapisz jako PDF”). Wariant arkusza przychodzi
// z serwera już ze swoimi liczbami, więc wydruk pokazuje to samo co ekran.
const props = defineProps<{ exam: string; sheetKey: string; previewId?: string; edition?: string }>()

const router = useRouter()
const sheet = ref<Sheet | null>(null)
const answers = ref<Record<number, string>>({})
const withKey = ref(false)
// Domyślnie czarno-biały, bo tak drukuje większość szkolnych drukarek.
const inColor = ref(false)
const practice = computed(() => props.previewId && props.edition === 'dom' && props.exam === 'matura-podstawowa')
// Serwer daje klucz tylko korepetytorowi i w panelu; uczeń mógłby go pobrać w trakcie arkusza.
const canShowKey = computed(() => Object.keys(answers.value).length > 0)
const offline = ref(false)
// Miejsce na rozwiązanie w milimetrach, według id zadania (fitToPages).
const room = ref<Record<number, number>>({})
const paper = useTemplateRef<HTMLElement>('paper')
const examName = computed(() => EXAMS.find((item) => item.id === props.exam)!.name)

async function load() {
  offline.value = false
  try {
    const [loaded, keys] = props.previewId && props.edition
      ? await panelApi.compositionPreview(props.previewId, props.edition)
          .then(({ sheet, answers }) => [sheet, answers] as const)
      : await Promise.all([
          loadSheet(props.exam, props.sheetKey),
          profile.value?.is_tutor ? tutorApi.sheetAnswers(props.exam, props.sheetKey) : [],
        ])
    sheet.value = loaded
    answers.value = Object.fromEntries(keys.map((row) => [row.task_id, row.key]))
    room.value = Object.fromEntries(loaded.tasks.map((task) => [task.id, wantedRoom(task)]))
    await fitToPages()
    const anchor = router.currentRoute.value.hash.slice(1)
    if (anchor) document.getElementById(anchor)?.scrollIntoView()
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
  }
}

function choices(task: PracticeTask) {
  return Object.entries(task.choices ?? {}).map(([label, text]) => ({ label, text }))
}

const hasDrawnChoices = (task: PracticeTask) =>
  Object.keys(task.figures ?? {}).some((label) => label !== 'content')

// Krótkie odpowiedzi bez rysunków w jednym wierszu, jak w arkuszu CKE.
function inRow(task: PracticeTask): boolean {
  return (
    task.answer_format === 'wielokrotny-wybor' &&
    !hasDrawnChoices(task) &&
    choices(task).every((choice) => choice.text.length <= 18)
  )
}

function figures(task: PracticeTask) {
  const all = Object.values(task.figures ?? {})
  return { range: numberLineRange(all), span: coordinatePlaneSpan(all) }
}

// Miejsce na rozwiązanie: przy zamkniętych na krótkie obliczenia, przy otwartych rośnie
// z punktami.
function wantedRoom(task: PracticeTask): number {
  return task.answer_format === 'otwarte' ? Math.min(30 + task.max_points * 25, 155) : 20
}

// Strona A4 bez marginesów @page ma 269 mm, a zadanie nie może przejść na następną. Kartka na
// czas pomiaru ma szerokość wydruku, także na telefonie, więc wysokość treści będzie taka sama
// na papierze. Gdy treść z pełnym miejscem się nie mieści, miejsce się skraca. Pierwsze zadanie
// dzieli stronę z nagłówkiem, który bez niego zostałby sam na kartce.
async function fitToPages() {
  await nextTick()
  await document.fonts?.ready
  const millimetre = 96 / 25.4
  const articles = paper.value!.querySelectorAll<HTMLElement>('.print-sheet__task')
  const header = paper.value!.querySelector('.print-sheet__header')!
  paper.value!.classList.add('print-sheet__paper--a4')
  sheet.value!.tasks.forEach((task, index) => {
    const article = articles[index]!
    const contentHeight = () =>
      article.getBoundingClientRect().height / millimetre - room.value[task.id]!
    // Duży rysunek i cztery rysunki odpowiedzi bywają razem wyższe niż strona.
    for (let scale = 0.98; contentHeight() > 262 && scale > 0.5; scale -= 0.02) {
      article.style.setProperty('--figure-scale', String(scale))
    }
    const above =
      index === 0
        ? (article.getBoundingClientRect().top - header.getBoundingClientRect().top) / millimetre
        : 0
    const left = 262 - above - contentHeight()
    // Zadanie zamknięte z rysunkami w odpowiedziach zajmuje całą stronę i obywa się bez kratki.
    room.value[task.id] =
      left < 20 && task.answer_format !== 'otwarte'
        ? 0
        : Math.max(20, Math.min(wantedRoom(task), left))
  })
  paper.value!.classList.remove('print-sheet__paper--a4')
}

function print() {
  window.print()
}

onMounted(load)
</script>

<template>
  <div
    class="print-sheet"
    :class="{ 'print-sheet--color': inColor }"
    :style="inColor ? { '--figure-color': `var(--exam-${exam})` } : undefined"
  >
    <div class="print-sheet__controls no-print">
      <RouterLink
        class="print-sheet__back"
        :to="previewId ? { name: 'panel-sheet-compositions', query: { sklad: previewId } } : sheetsPage(exam, sheet)"
      >
        <AppIcon name="chevron-left" class="print-sheet__chevron" />
        Arkusze
      </RouterLink>
      <label v-if="canShowKey" class="print-sheet__toggle">
        <input v-model="withKey" type="checkbox" />
        Klucz odpowiedzi na końcu
      </label>
      <label class="print-sheet__toggle">
        <input v-model="inColor" type="checkbox" />
        Drukuj w kolorze
      </label>
      <button type="button" class="button" :disabled="!sheet" @click="print">Drukuj</button>
    </div>
    <p class="print-sheet__hint no-print">
      W oknie druku jako drukarkę można wybrać „Zapisz jako PDF”.
    </p>

    <ServerProblem v-if="offline" class="no-print" @retry="load" />

    <main v-else-if="sheet" ref="paper" class="print-sheet__paper">
      <header class="print-sheet__header">
        <p class="print-sheet__exam">{{ examName }}</p>
        <h1 class="print-sheet__title">{{ sheetTitle(sheet) }}</h1>
        <p>
          Czas: {{ sheet.minutes }} min · {{ sheet.points }} pkt
          <template v-if="sheet.missing.length">
            · bez zadań nr {{ sheet.missing.join(', ') }}
          </template>
        </p>
        <p class="print-sheet__name">Imię i nazwisko: <span /></p>
      </header>

      <article v-for="task in sheet.tasks" :id="`zadanie-${task.id}`" :key="task.id" class="print-sheet__task">
        <h2 class="print-sheet__number">
          Zadanie {{ taskNumber(task) }}. <span>({{ task.max_points }} pkt)</span>
        </h2>
        <MathText
          v-for="(part, index) in splitInstructions(task.content)"
          :key="index"
          :text="part.text"
          :class="{ 'print-sheet__instruction': part.instruction }"
        />
        <div v-if="task.figures?.content" class="print-sheet__figure">
          <TaskFigure
            :figure="task.figures.content"
            :range="figures(task).range"
            :span="figures(task).span"
          />
        </div>

        <div
          v-if="task.answer_format === 'wielokrotny-wybor' || task.answer_format === 'dwa-wybory'"
          class="print-sheet__choices"
          :class="{
            'print-sheet__choices--pairs':
              task.answer_format === 'dwa-wybory' || hasDrawnChoices(task),
            'print-sheet__choices--row': inRow(task),
          }"
        >
          <div v-for="choice in choices(task)" :key="choice.label" class="print-sheet__choice">
            <strong>{{ choice.label }}.</strong>
            <span>
              <MathText :text="choice.text" />
              <div v-if="task.figures?.[choice.label]" class="print-sheet__figure">
                <TaskFigure
                  :figure="task.figures[choice.label]!"
                  :range="figures(task).range"
                  :span="figures(task).span"
                />
              </div>
            </span>
          </div>
        </div>
        <TrueFalseTable
          v-else-if="task.answer_format === 'prawda-falsz'"
          :choices="choices(task)"
        />
        <MatchingTable
          v-else-if="task.answer_format === 'dobieranie'"
          :choices="choices(task)"
          :connector="task.connector ?? ''"
        />

        <details v-if="practice" class="no-print print-sheet__answer">
          <summary>Odpowiedź do zadania {{ taskNumber(task) }}</summary>
          <MathText v-if="answers[task.id]" :text="keyText({ answer_format: task.answer_format, key: answers[task.id]! })" />
          <span v-else>Brak odpowiedzi w kluczu</span>
        </details>
        <div
          v-if="room[task.id]"
          class="print-sheet__space"
          :style="{ height: `${room[task.id]}mm` }"
          aria-hidden="true"
        />
      </article>

      <section v-if="withKey && canShowKey" class="print-sheet__key">
        <h2 class="print-sheet__title">Klucz odpowiedzi</h2>
        <table>
          <thead>
            <tr>
              <th>Zadanie</th>
              <th>Odpowiedź</th>
              <th>Pkt</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="task in sheet.tasks" :key="task.id">
              <td>{{ taskNumber(task) }}</td>
              <td>
                <MathText
                  :text="
                    answers[task.id] ? keyText({ answer_format: task.answer_format, key: answers[task.id]! }) : 'Brak odpowiedzi'
                  "
                />
              </td>
              <td>{{ task.max_points }}</td>
            </tr>
          </tbody>
        </table>
      </section>
    </main>
  </div>
</template>

<style scoped>
/* Zawsze jasna kartka, niezależnie od motywu: tak wygląda wydruk i tak wygląda podgląd. */
.print-sheet {
  --ground: #ffffff;
  --surface: #ffffff;
  --ink: #111111;
  --ink-soft: #444444;
  --hairline: #b5b5b5;

  min-height: 100svh;
  padding: 1rem var(--gutter) 3rem;
  background: #e4e4e4;
  color: var(--ink);
  color-scheme: light;
  page: sheet;
}

.print-sheet__controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem 1.25rem;
  max-width: 210mm;
  margin-inline: auto;
}

.print-sheet__back {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  min-height: 2.75rem;
  margin-right: auto;
  font-weight: 700;
  text-decoration: none;
}

.print-sheet__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.print-sheet__toggle {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  min-height: 2.75rem;
  cursor: pointer;
}

.print-sheet__toggle input {
  width: 1.25rem;
  height: 1.25rem;
}

.print-sheet__hint {
  max-width: 210mm;
  margin: 0.25rem auto 1rem;
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.print-sheet__paper {
  max-width: 210mm;
  margin-inline: auto;
  padding: 14mm;
  background: #ffffff;
  box-shadow: 0 1px 6px rgb(0 0 0 / 0.15);
  font-size: 11pt;
  line-height: 1.5;
}

.print-sheet__header {
  display: grid;
  gap: 0.25rem;
  margin-bottom: 1.5rem;
  padding-bottom: 1rem;
  border-bottom: 2px solid var(--ink);
}

.print-sheet__exam {
  font-size: 10pt;
  font-weight: 700;
  letter-spacing: 0.04em;
  text-transform: uppercase;
}

.print-sheet__title {
  font-size: 18pt;
  line-height: 1.2;
}

.print-sheet__name {
  display: flex;
  gap: 0.5rem;
  margin-top: 0.75rem;
}

.print-sheet__name span {
  flex: 1;
  border-bottom: 1px solid var(--ink);
}

.print-sheet__task {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.6rem;
  margin-bottom: 1.25rem;
  break-inside: avoid;
}

.print-sheet__number {
  font-size: 12pt;
}

.print-sheet__number span {
  font-weight: 400;
}

.print-sheet__instruction {
  color: var(--ink-soft);
  font-size: 10pt;
}

.print-sheet__choices {
  display: grid;
  gap: 0.35rem;
  break-inside: avoid;
}

.print-sheet__choices--pairs {
  grid-template-columns: repeat(2, minmax(0, 1fr));
}

.print-sheet__choices--row {
  grid-template-columns: repeat(4, minmax(0, 1fr));
}

.print-sheet__choice {
  display: grid;
  grid-template-columns: 1.5rem minmax(0, 1fr);
  gap: 0.4rem;
}

/* Trochę ponad pół kartki: rysunek jest czytelny, a pod nim zostaje miejsce na rozwiązanie. */
.print-sheet__figure {
  width: min(100%, 100mm);
  margin-inline: auto;
}

/* Tabela ma szerokość z treści, a dwa rysunki obok siebie nie mieszczą się w 100 mm. */
.print-sheet__figure:has(.table-figure, .task-figure__side-by-side) {
  width: 100%;
}

/* aria-hidden mają kwadraciki legend, które zostają małe. */
.print-sheet__figure :deep(svg:not([aria-hidden])) {
  width: 100%;
  height: auto;
  max-height: calc(85mm * var(--figure-scale, 1));
  margin-inline: auto;
}

/* Cienkie linie są w druku ciemniejsze niż na ekranie, więc linie z liczbą też muszą być. */
.print-sheet__figure :deep(.bar-chart__grid--main) {
  stroke: #777;
}

.print-sheet__figure :deep(.table-figure table) {
  font-size: 10pt;
}

.print-sheet__figure :deep(.table-figure :is(th, td)) {
  min-width: 2.5rem;
  padding: 0.3rem 0.5rem;
}

/* Kratka ma podobną wielkość w układzie kwadratowym i w wysokim, np. z parabolą. */
.print-sheet__figure:has(.coordinate-plane) {
  width: min(100%, 86mm);
}

.print-sheet__figure :deep(svg.coordinate-plane) {
  max-height: calc(90mm * var(--figure-scale, 1));
}

/* Kilka figur w rzędzie albo długa oś czasu przy zwykłej szerokości wychodziły za małe,
   a legenda diagramu kołowego mieści się tu obok koła. */
.print-sheet__figure:has(.plane-figure--wide, .coordinate-plane--wide, .pie-chart):not(
    :has(.task-figure__side-by-side)
  ) {
  width: min(100%, 140mm);
}

.print-sheet__choice .print-sheet__figure :deep(svg.coordinate-plane) {
  max-height: calc(70mm * var(--figure-scale, 1));
}

/* Bez exact przeglądarka może wydrukować kolorowe rysunki na szaro. */
.print-sheet--color .print-sheet__figure {
  print-color-adjust: exact;
  -webkit-print-color-adjust: exact;
}

/* Kratka 5 mm jak w zeszycie. print-color-adjust, bo bez niego przeglądarka pomija tła
   przy druku. */
.print-sheet__space {
  border: 1px solid var(--hairline);
  background-image:
    linear-gradient(to right, #d4d4d4 1px, transparent 1px),
    linear-gradient(to bottom, #d4d4d4 1px, transparent 1px);
  background-size: 5mm 5mm;
  print-color-adjust: exact;
  -webkit-print-color-adjust: exact;
}

.print-sheet__key {
  break-before: page;
  display: grid;
  gap: 1rem;
  padding-top: 1rem;
}

.print-sheet__key table {
  width: 100%;
  border-collapse: collapse;
}

.print-sheet__key th,
.print-sheet__key td {
  padding: 0.35rem 0.5rem;
  border: 1px solid var(--hairline);
  text-align: left;
  vertical-align: top;
}

.print-sheet__paper--a4 {
  width: 210mm;
  max-width: none;
}

@media screen and (max-width: 600px) {
  .print-sheet__paper:not(.print-sheet__paper--a4) {
    padding: 1rem;
  }
  .print-sheet__paper:not(.print-sheet__paper--a4) .print-sheet__choices--row {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

.print-sheet__answer {
  margin: 0.6rem 0;
  padding: 0.7rem;
  background: #edf5f1;
  border-radius: 0.5rem;
}
.print-sheet__answer summary {
  cursor: pointer;
  font-weight: 600;
}
@media print {
  .no-print {
    display: none !important;
  }

  .print-sheet {
    min-height: 0;
    padding: 0;
    background: none;
  }

  .print-sheet__paper {
    max-width: none;
    padding: 0;
    box-shadow: none;
  }
}
</style>

<style>
@page sheet {
  size: A4;
  margin: 14mm;
}

/* Tło strony z motywu (np. ciemnego) nie może przejść na wydruk. */
@media print {
  html:has(.print-sheet),
  html:has(.print-sheet) body {
    background: #ffffff;
  }
}
</style>
