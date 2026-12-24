<script setup lang="ts">
import { computed, nextTick, ref, useTemplateRef, watch } from 'vue'
import { useRouter } from 'vue-router'
import { backTo } from '@/backTo'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import MathText from '@/components/task/MathText.vue'
import AssignNote from '@/components/theory/AssignNote.vue'
import PrintButtons from '@/components/theory/PrintButtons.vue'
import TheoryBlock from '@/components/theory/TheoryBlock.vue'
import TheoryExercise from '@/components/theory/TheoryExercise.vue'
import TheoryPractice from '@/components/theory/TheoryPractice.vue'
import { EXAMS } from '@/config/exams'
import { TOPIC_MAPS } from '@/maps'
import { Rejected } from '@/practice'
import { profile } from '@/profile'
import { loadNote, notesInTopic, topicName, type Note, type NoteSummary } from '@/theory'

// Notatka przy stacji mapy w stylu linii metra: spis notatki to linia z przystankami (na
// telefonie poziomy pasek u góry), metoda to odcinek linii, zadania przykładowe to ostatni
// przystanek. Bez notatki w adresie strona otwiera pierwszą notatkę tematu.
const props = defineProps<{ exam: string; topic: string; note?: string }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const examTasks = computed(() =>
  props.exam === 'e8' ? 'zadania z arkuszy E8' : 'zadania z matur',
)
const map = computed(() => TOPIC_MAPS.find((item) => item.examId === props.exam)!)
const stationName = computed(() => topicName(props.exam, props.topic))
// Fundamenty i materiał podstawy na rozszerzeniu nie mają stacji na mapie, więc nie mają też
// linii ani zadań z arkuszy.
const onMap = computed(() => props.topic in map.value.graph.stations)
const lineColor = computed(() => {
  const line = map.value.graph.lines.find((item) => item.stations.includes(props.topic))
  return line ? `var(--line-${line.color})` : `var(--exam-${props.exam})`
})

const notes = ref<NoteSummary[] | null>(null)
// Otwarta notatka; nazwa note należy już do parametru z adresu.
const current = ref<Note | null>(null)
const problem = ref('')
const offline = ref(false)
// Klucze zrobionych zadań.
const done = ref<string[]>([])
// Pary przykład i ćwiczenie są zwinięte do tytułów, żeby było widać, że sama notatka jest krótka.
// Otwarte mogą być dwie naraz: ta, którą uczeń robi, i ta, do której zagląda.
const MAX_OPEN = 2
const openPairs = ref<number[]>([])
const assignNote = useTemplateRef('assignNote')

const allNotes = computed(() => `/${props.exam}/teoria`)

// W notatce z przykładem nad każdym zadaniem uczeń czyta przykład i robi to samo na innych liczbach.
const paired = computed(() => !!current.value?.exercises.some((exercise) => exercise.example))

async function togglePair(index: number, event: MouseEvent) {
  const title = event.currentTarget as HTMLElement
  const top = title.getBoundingClientRect().top
  openPairs.value = openPairs.value.includes(index)
    ? openPairs.value.filter((item) => item !== index)
    : [...openPairs.value, index].slice(-MAX_OPEN)
  // Para zamknięta wyżej skraca stronę, a dotknięty tytuł ma zostać w tym samym miejscu ekranu.
  await nextTick()
  window.scrollBy({ top: title.getBoundingClientRect().top - top, behavior: 'instant' })
}

const sectionId = (index: number) => `czesc-${index + 1}`

async function load() {
  problem.value = ''
  offline.value = false
  current.value = null
  openPairs.value = []
  done.value = []
  try {
    notes.value = await notesInTopic(props.exam, props.topic)
    const slug = props.note ?? notes.value[0]?.slug
    if (!slug) return
    if (!props.note) {
      await router.replace({ name: 'theory-note', params: { ...props, note: slug } })
      return
    }
    current.value = await loadNote(props.exam, props.topic, slug)
    done.value = current.value.exercises.filter((item) => item.answer).map((item) => item.key)
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  }
}

watch(() => [props.topic, props.note], load, { immediate: true })

// Wydruk czarno-biały to ten sam wydruk w skali szarości: kolory linii i szkiców tracą
// znaczenie, a podpisy i kropki zostają.
// Ciemny motyw na białej kartce dałby jasne litery, więc na czas druku wchodzi jasny.
// Zbiór ćwiczeń ma osobny wydruk, żeby krótka notatka nie zajmowała kilkunastu kartek.
function print(grayscale: boolean, practice = false) {
  const page = document.documentElement
  const screenTheme = page.dataset.theme
  page.classList.toggle('print-grayscale', grayscale)
  page.classList.toggle('print-practice', practice)
  page.dataset.theme = 'light'
  const restore = () => {
    page.classList.remove('print-grayscale', 'print-practice')
    if (screenTheme) page.dataset.theme = screenTheme
    else delete page.dataset.theme
  }
  window.addEventListener('afterprint', restore, { once: true })
  window.print()
}
</script>

<template>
  <div
    class="theory"
    :style="{
      '--theory-line': lineColor,
      '--theory-line-soft': `color-mix(in srgb, ${lineColor} 12%, transparent)`,
      '--figure-color': lineColor,
    }"
  >
    <header class="theory__top app-bar">
      <a
        class="theory__back"
        :href="allNotes"
        :style="{ '--marker-fill': `var(--exam-${exam})` }"
        @click.prevent="backTo(router, allNotes)"
      >
        <AppIcon name="chevron-left" class="theory__chevron" />
        <StationMarker :shape="examInfo.solid" class="theory__marker" />
        <span class="theory__exam">Notatki</span>
      </a>
    </header>

    <ServerProblem v-if="offline" @retry="load" />
    <p v-else-if="problem" class="theory__message" role="alert">{{ problem }}</p>

    <div v-else-if="notes && !notes.length" class="theory__message">
      <h1 class="theory__title">{{ stationName }}</h1>
      <p>Notatka do tego tematu jest w przygotowaniu. Do tego czasu ćwicz {{ examTasks }}.</p>
      <RouterLink class="button" :to="{ name: 'practice-topic', params: { exam, topic } }">
        Ćwicz {{ examTasks }}
      </RouterLink>
    </div>

    <template v-else-if="current">
      <div class="theory__topic">
        <div class="theory__topic-inner">
          <h1 class="theory__title">{{ current.title }}</h1>
          <p class="theory__eyebrow">
            {{ stationName }}<template v-if="current.count > 1">
              · notatka {{ current.position }} z {{ current.count }}</template
            >
          </p>
        </div>
        <div class="theory__track" />
      </div>

      <div class="theory__layout">
        <nav class="theory__rail" aria-label="Spis notatki">
          <p class="theory__eyebrow theory__rail-title">Na tej notatce</p>
          <ol>
            <li v-for="(section, index) in current.sections" :key="index">
              <span class="theory__dot" />
              <a :href="`#${sectionId(index)}`">{{ section.short }}</a>
            </li>
            <li v-if="current.exercises.length">
              <span class="theory__dot" />
              <a href="#zadania">{{ paired ? 'Ćwiczenia' : 'Zadania' }} <small>{{ done.length }}/{{ current.exercises.length }}</small></a>
            </li>
            <li v-if="current.practice.length">
              <span class="theory__dot" />
              <a href="#cwiczenia">Ćwiczenia</a>
            </li>
          </ol>
        </nav>

        <div class="theory__content">
          <p class="theory__lead"><MathText :text="current.lead" /></p>

          <section
            v-for="(section, index) in current.sections"
            :id="sectionId(index)"
            :key="index"
            class="theory__stop"
            :class="{ 'theory__stop--warning': section.warning }"
          >
            <h2><span class="theory__dot" />{{ section.title }}</h2>
            <TheoryBlock v-for="(block, blockIndex) in section.blocks" :key="blockIndex" :block="block" />
          </section>

          <section v-if="paired" id="zadania" class="theory__pairs">
            <header class="theory__pairs-head">
              <h2>Przykłady i ćwiczenia</h2>
              <p>
                Notatka się skończyła, teraz ćwiczymy. Wybierz zadanie, przeczytaj przykład i zrób
                to samo na innych liczbach.
                <span class="no-print">Naraz mogą być otwarte dwa zadania.</span>
              </p>
            </header>
            <article v-for="(exercise, index) in current.exercises" :key="exercise.key" class="theory__pair">
              <h3>
                <button
                  type="button"
                  :aria-expanded="openPairs.includes(index)"
                  :aria-controls="`para-${index + 1}`"
                  @click="togglePair(index, $event)"
                >
                  <span class="theory__dot" :class="{ 'theory__dot--done': done.includes(exercise.key) }" />
                  <span>{{ index + 1 }}. {{ exercise.title }}</span>
                  <AppIcon name="chevron-right" class="theory__pair-chevron" />
                </button>
              </h3>
              <div v-show="openPairs.includes(index)" :id="`para-${index + 1}`" class="theory__pair-body">
                <div v-if="exercise.example" class="theory__example">
                  <p class="theory__eyebrow">Przykład {{ index + 1 }}</p>
                  <TheoryBlock :block="{ type: 'przyklad', ...exercise.example }" />
                </div>
                <TheoryExercise
                  :exercise="exercise"
                  :number="index + 1"
                  :about="current.title"
                  @done="done.push(exercise.key)"
                />
              </div>
            </article>
          </section>

          <section v-else-if="current.exercises.length" id="zadania" class="theory__stop">
            <h2><span class="theory__dot" />Zadania przykładowe</h2>
            <TheoryExercise
              v-for="(exercise, index) in current.exercises"
              :key="exercise.key"
              :exercise="exercise"
              :number="index + 1"
              :about="current.title"
              @done="done.push(exercise.key)"
            />
          </section>

          <section v-if="current.exercises.length" class="theory__solutions">
            <h2>Rozwiązania krok po kroku</h2>
            <div v-for="(exercise, index) in current.exercises" :key="exercise.key">
              <h3>{{ exercise.example ? 'Ćwiczenie' : 'Zadanie' }} {{ index + 1 }}</h3>
              <ol>
                <li v-for="(step, stepIndex) in exercise.steps" :key="stepIndex">
                  <MathText :text="step" />
                </li>
              </ol>
            </div>
          </section>

          <section v-if="current.practice.length" id="cwiczenia" class="theory__stop">
            <h2><span class="theory__dot" />Przykłady i ćwiczenia</h2>
            <PrintButtons what="Drukuj ćwiczenia" @print="(grayscale) => print(grayscale, true)" />
            <TheoryPractice
              v-for="(pair, index) in current.practice"
              :key="index"
              :practice="pair"
              :number="index + 1"
            />
          </section>

          <section v-if="current.practice.length" class="theory__solutions theory__solutions--practice">
            <h2>Rozwiązania ćwiczeń</h2>
            <div v-for="(pair, index) in current.practice" :key="index">
              <h3>Ćwiczenie {{ index + 1 }}</h3>
              <ol type="a">
                <li v-for="(item, itemIndex) in pair.items" :key="itemIndex">
                  <MathText :text="item.solution" />
                </li>
              </ol>
            </div>
          </section>

          <div class="theory__buttons no-print">
            <RouterLink
              v-if="current.next"
              class="button"
              :to="{ name: 'theory-note', params: { exam, topic, note: current.next.slug } }"
            >
              Dalej: {{ current.next.title }}
            </RouterLink>
            <RouterLink
              v-if="exam === 'e8' && note === 'dzialania-pisemne'"
              class="button button--quiet"
              :to="{ name: 'written-calculation' }"
            >
              Ćwicz działania pisemne
            </RouterLink>
            <RouterLink
              v-if="onMap"
              class="button button--quiet"
              :to="{ name: 'practice-topic', params: { exam, topic } }"
            >
              Ćwicz {{ examTasks }}
            </RouterLink>
            <button
              v-if="profile?.is_tutor"
              type="button"
              class="button button--quiet"
              @click="assignNote?.open()"
            >
              Zadaj jako pracę domową
            </button>
          </div>
          <AssignNote
            v-if="profile?.is_tutor && note"
            ref="assignNote"
            :exam="exam"
            :topic="topic"
            :note="note"
            :title="current.title"
          />
          <PrintButtons what="Drukuj notatkę" @print="(grayscale) => print(grayscale)" />
        </div>
      </div>
    </template>
  </div>
</template>

<style scoped>
.theory {
  --theory-pad: clamp(1rem, 0.8rem + 1vw, 1.5rem);

  min-height: 100svh;
}

.theory__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.theory__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-width: 0;
  min-height: 2.75rem;
  margin-left: -0.5rem;
  padding: 0 0.875rem 0 0.25rem;
  border-radius: 999px;
  font-size: 1.0625rem;
  font-weight: 700;
  text-decoration: none;
}

.theory__back:hover {
  background: var(--hairline);
}

.theory__chevron {
  flex: none;
  width: 1.25rem;
  height: 1.25rem;
}

.theory__marker {
  flex: none;
  font-size: 1.1rem;
}

.theory__exam {
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.theory__message {
  display: grid;
  gap: 1rem;
  justify-items: start;
  max-width: 48rem;
  margin: 2rem auto;
  padding-inline: var(--gutter);
}

/* Pasek tematu jak na mapie: nazwa dużym zwężonym krojem i tor w kolorze linii. */
.theory__topic {
  background: var(--surface);
}

.theory__topic-inner {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.25rem 1rem;
  width: min(100% - 2 * var(--gutter), 68rem);
  margin: 0 auto;
  padding: 1rem 0 0.8rem;
}

.theory__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
  overflow-wrap: anywhere;
}

.theory__eyebrow {
  color: var(--ink-soft);
  font-size: 0.8rem;
  font-weight: 650;
}

.theory__track {
  height: 5px;
  background: var(--theory-line);
}

.theory__layout {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
  width: min(100% - 2 * var(--gutter), 68rem);
  margin: 1.5rem auto 4rem;
}

.theory__dot {
  position: relative;
  z-index: 1;
  flex: none;
  width: 1.1rem;
  height: 1.1rem;
  border: 3px solid var(--ink);
  border-radius: 50%;
  background: var(--surface);
}

.theory__rail {
  position: sticky;
  top: 0;
  z-index: 2;
  align-self: start;
}

.theory__rail ol {
  margin: 0;
  padding: 0;
  list-style: none;
}

.theory__rail a {
  color: inherit;
  text-decoration: none;
}

.theory__rail small {
  color: var(--ink-soft);
  font-weight: 500;
}

/* Telefon: spis jako poziomy pasek z linią przez kropki, przewijany w bok. */
@media (max-width: 899px) {
  .theory__rail {
    margin: -1.5rem calc(-1 * var(--gutter)) 0;
    padding: 0.6rem var(--gutter);
    background: var(--ground);
  }

  .theory__rail-title {
    display: none;
  }

  .theory__rail ol {
    display: flex;
    overflow-x: auto;
    scrollbar-width: none;
  }

  .theory__rail li {
    position: relative;
    display: grid;
    flex: none;
    justify-items: center;
    gap: 0.3rem;
    padding: 0 0.6rem;
    font-size: 0.78rem;
    font-weight: 650;
  }

  .theory__rail li::before {
    content: '';
    position: absolute;
    top: 0.45rem;
    right: 0;
    left: 0;
    height: 4px;
    background: var(--theory-line);
  }

  .theory__rail li:first-child::before {
    left: 50%;
  }

  .theory__rail li:last-child::before {
    right: 50%;
  }
}

/* Komputer: spis jako pionowa linia w lewej kolumnie. */
@media (min-width: 900px) {
  .theory__layout {
    grid-template-columns: 15rem minmax(0, 1fr);
    gap: 2.5rem;
  }

  .theory__rail {
    top: 1.5rem;
  }

  .theory__rail-title {
    margin-bottom: 1rem;
  }

  .theory__rail ol {
    position: relative;
    display: grid;
    gap: 1.6rem;
  }

  .theory__rail ol::before {
    content: '';
    position: absolute;
    top: 0.6rem;
    bottom: 0.6rem;
    left: calc(0.55rem - 2.5px);
    width: 5px;
    border-radius: 3px;
    background: var(--theory-line);
  }

  .theory__rail li {
    display: flex;
    align-items: center;
    gap: 0.75rem;
    font-weight: 650;
  }
}

.theory__content {
  display: grid;
  gap: 1.25rem;
  min-width: 0;
}

.theory__lead {
  font-size: 1.15rem;
}

.theory__stop {
  display: grid;
  gap: 0.9rem;
  padding: var(--theory-pad);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
  scroll-margin-top: 4rem;
}

.theory__stop h2 {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  font-size: 1.3rem;
  font-weight: 750;
}

.theory__stop h2 .theory__dot {
  border-color: var(--theory-line);
}

.theory__stop--warning {
  border-left: 6px solid var(--danger);
}

.theory__example {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.5rem;
  padding: var(--theory-pad);
  border-radius: var(--radius-small);
  background: var(--theory-line-soft);
}

/* Pas i tło w kolorze linii od brzegu do brzegu ekranu odcinają ćwiczenia od notatki. */
.theory__pairs {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.6rem;
  margin: 1.5rem calc(-1 * var(--gutter)) 0;
  padding: 0 var(--gutter) 1.5rem;
  background: color-mix(in srgb, var(--theory-line) 20%, var(--surface));
  scroll-margin-top: 4rem;
}

.theory__pairs-head {
  display: grid;
  gap: 0.5rem;
  margin: 0 calc(-1 * var(--gutter)) 0.9rem;
  padding: 1.25rem var(--gutter);
  border-top: 5px solid var(--theory-line);
  background: color-mix(in srgb, var(--theory-line) 45%, var(--surface));
}

.theory__pairs-head h2 {
  font-size: clamp(1.4rem, 1.1rem + 1.4vw, 2rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 1;
  text-transform: uppercase;
}

.theory__pair {
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.theory__pair h3 {
  font-size: 1.1rem;
  font-weight: 700;
}

.theory__pair button {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  min-height: 3.25rem;
  padding: 0.6rem var(--theory-pad);
  border: 0;
  border-radius: inherit;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.theory__pair .theory__dot {
  border-color: var(--theory-line);
}

.theory__pair .theory__dot--done {
  background: var(--theory-line);
}

.theory__pair-chevron {
  flex: none;
  width: 1.25rem;
  height: 1.25rem;
  margin-left: auto;
}

[aria-expanded='true'] > .theory__pair-chevron {
  transform: rotate(90deg);
}

.theory__pair-body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.9rem;
  padding: 0.25rem var(--theory-pad) var(--theory-pad);
}

.theory__buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

/* Tytuł następnej notatki bywa dłuższy niż ekran telefonu. */
.theory__buttons .button {
  max-width: 100%;
  white-space: normal;
}

.theory__buttons .button--quiet:not(:hover) {
  background: var(--surface);
}

.theory__solutions {
  display: none;
}

@media print {
  .theory {
    min-height: 0;
  }

  .theory__top,
  .theory__rail,
  .no-print {
    display: none !important;
  }

  .theory__topic-inner,
  .theory__layout {
    width: 100%;
  }

  .theory__layout {
    display: block;
    margin: 1rem 0 0;
  }

  /* Bez ramek i odstępów kart notatka zajmuje mniej kartek. */
  .theory__stop {
    padding: 0;
    border-radius: 0;
    box-shadow: none;
  }

  .theory__stop--warning {
    padding-left: 0.75rem;
  }

  #zadania {
    gap: 0.6rem;
  }

  .theory__pairs,
  .theory__pairs-head {
    margin-inline: 0;
    padding-inline: 0;
    background: none;
  }

  /* Na kartce wszystkie pary są rozwinięte. */
  .theory__pair-body {
    display: grid !important;
    padding: 0;
  }

  .theory__pair {
    box-shadow: none;
  }

  .theory__pair button {
    min-height: 0;
    padding: 0.4rem 0;
  }

  .theory__pair h3 {
    break-after: avoid;
  }

  .theory__pair-chevron {
    display: none;
  }

  .theory__example {
    break-inside: avoid;
  }

  /* Na nową kartkę przechodzi cała tabela albo cały przykład, a nagłówek nie zostaje sam. */
  .theory__stop > * {
    break-inside: avoid;
  }

  /* Ćwiczenie może przejść na następną kartkę bez swojego przykładu. */
  .theory__stop > .theory-practice {
    break-inside: auto;
  }

  .theory__stop h2 {
    break-after: avoid;
  }

  /* Małe litery w dwóch kolumnach oszczędzają papier i tusz. */
  .theory__solutions {
    display: block;
    break-before: page;
    columns: 2;
    column-gap: 8mm;
    font-size: 9.5pt;
  }

  .theory__solutions h2 {
    column-span: all;
    margin-bottom: 0.75rem;
    font-size: 1.3rem;
    font-weight: 750;
  }

  .theory__solutions h3 {
    font-weight: 700;
  }

  .theory__solutions > div {
    margin-bottom: 0.75rem;
    break-inside: avoid;
  }

  .theory__solutions ol {
    margin: 0;
    padding-left: 1.2rem;
  }

  /* Rachunki pod kreską są wysokie i wąskie, więc stoją obok siebie. */
  .theory__solutions ol:has(.katex-hline) {
    display: grid;
    grid-template-columns: repeat(3, 1fr);
    gap: 0.6rem 1.4rem;
  }
}

@page note {
  size: A4;
  margin: 14mm;
}
</style>

<style>
/* Klasa na <html> tylko na czas wydruku czarno-białego (funkcja print). */
@media print {
  html.print-grayscale body {
    filter: grayscale(1);
  }

  html:has(.theory) {
    font-size: 14px;
  }

  html.print-practice .theory__content > :not(#cwiczenia, .theory__solutions--practice),
  html:not(.print-practice) :is(#cwiczenia, .theory__solutions--practice) {
    display: none;
  }

  html:has(.theory),
  html:has(.theory) body {
    min-height: 0;
    background: #fff;
  }

  /* Format na całym body: element za notatką w innym formacie dokładałby pustą kartkę. */
  html:has(.theory) body {
    page: note;
  }
}
</style>
