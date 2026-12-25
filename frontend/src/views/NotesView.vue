<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import { TOPIC_MAPS } from '@/maps'
import { Rejected } from '@/practice'
import { profile } from '@/profile'
import { notesInExam, topicName, type TopicNotes } from '@/theory'

// Zbiór wszystkich notatek egzaminu. Notatki są ułożone liniami jak na mapie, a tematy spoza
// mapy mają osobne karty: fundamenty na początku, materiał z podstawy na końcu. Gość bez konta
// widzi całą listę, a przeczyta tylko przykładowe notatki, zebrane na samej górze.
const props = defineProps<{ exam: string }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const topics = ref<TopicNotes[] | null>(null)
const offline = ref(false)
const search = ref('')

interface Group {
  name: string
  hint?: string
  color: string
  topics: { name: string; topic: string; notes: TopicNotes['notes'] }[]
}

async function load() {
  const { exam } = props
  offline.value = false
  topics.value = null
  try {
    const loaded = await notesInExam(exam)
    if (exam === props.exam) topics.value = loaded
  } catch (error) {
    if (exam !== props.exam) return
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
  }
}

// „ulamki” znajduje „Ułamki”; ł nie rozkłada się na literę i znak, więc ma osobną zamianę.
function plain(text: string) {
  return text.toLowerCase().replace(/ł/g, 'l').normalize('NFD').replace(/\p{M}/gu, '')
}

const DRILLS = [
  { name: 'Tabliczka mnożenia', to: { name: 'times-table' } },
  { name: 'Działania pisemne', to: { name: 'written-calculation' } },
]

const groups = computed<Group[]>(() => {
  const examples = (topics.value ?? []).flatMap(({ topic, notes }) => {
    const open = notes.filter((note) => note.open)
    return open.length ? [{ topic, name: topicName(props.exam, topic), notes: open }] : []
  })
  const left = new Map((topics.value ?? []).map((item) => [item.topic, item.notes]))
  // Stacja przesiadkowa leży na kilku liniach, a jej notatki pokazują się tylko przy pierwszej.
  const take = (ids: readonly string[]) =>
    ids.flatMap((topic) => {
      const notes = left.get(topic)
      left.delete(topic)
      return notes ? [{ topic, name: topicName(props.exam, topic), notes }] : []
    })
  const basics = take(['fundamenty'])
  const map = TOPIC_MAPS.find((item) => item.examId === props.exam)!
  const lines = map.graph.lines.map((line) => ({
    name: `Linia ${line.name}`,
    color: `var(--line-${line.color})`,
    topics: take(line.stations),
  }))
  return [
    {
      name: 'Otwarte bez konta',
      color: 'var(--marker-fill)',
      topics: profile.value ? [] : examples,
    },
    {
      name: 'Fundamenty',
      hint: 'Przydają się w każdym temacie.',
      color: 'var(--ink)',
      topics: basics,
    },
    ...lines,
    {
      name: 'Z matury podstawowej',
      hint: 'Na rozszerzeniu też obowiązuje.',
      color: 'var(--exam-matura-podstawowa)',
      topics: take([...left.keys()]),
    },
  ]
})

const shown = computed(() => {
  const wanted = plain(search.value.trim())
  return groups.value
    .map((group) => ({
      ...group,
      topics: group.topics
        .map((topic) => ({
          ...topic,
          notes: topic.notes.filter((note) => plain(`${topic.name} ${note.title}`).includes(wanted)),
        }))
        .filter((topic) => topic.notes.length),
    }))
    .filter((group) => group.topics.length)
})

const drills = computed(() => {
  const wanted = plain(search.value.trim())
  return props.exam === 'e8' ? DRILLS.filter((drill) => plain(drill.name).includes(wanted)) : []
})

watch(() => props.exam, load, { immediate: true })
</script>

<template>
  <div class="notes" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="notes__top app-bar">
      <RouterLink class="notes__back" :to="profile ? `/${exam}` : '/'">
        <AppIcon name="chevron-left" class="notes__chevron" />
        <template v-if="profile">
          <StationMarker :shape="examInfo.solid" class="notes__marker" />
          <span>{{ examInfo.name }}</span>
        </template>
        <span v-else>Strona główna</span>
      </RouterLink>
    </header>

    <main class="notes__main">
      <h1 class="notes__title">Notatki</h1>
      <p v-if="profile" class="notes__lead">
        Krótka teoria i zadania do przećwiczenia krok po kroku. Liczba przy notatce to zadania, które
        masz już zrobione.
      </p>
      <template v-else>
        <p class="notes__lead">
          Krótka teoria i zadania do przećwiczenia krok po kroku. Kilka notatek przeczytasz bez
          konta, pozostałe po zalogowaniu.
        </p>
        <nav class="notes__exams" aria-label="Egzamin">
          <RouterLink
            v-for="item in EXAMS"
            :key="item.id"
            class="notes__exam"
            :to="{ name: 'notes', params: { exam: item.id } }"
          >
            {{ item.name }}
          </RouterLink>
        </nav>
      </template>

      <ServerProblem v-if="offline" @retry="load" />
      <template v-else-if="topics">
        <input
          v-model="search"
          type="search"
          class="notes__search"
          placeholder="Szukaj, np. ułamki"
          aria-label="Szukaj notatki"
        />
        <p v-if="!shown.length && !drills.length" class="notes__lead" role="status">Nie ma takiej notatki.</p>
        <div class="notes__groups">
          <section
            v-if="drills.length"
            class="notes__group"
            :style="{ '--notes-line': 'var(--marker-fill)' }"
          >
            <h2 class="notes__line">Ćwiczenia</h2>
            <p class="notes__hint">Liczenie bez kalkulatora.</p>
            <ol class="notes__stations">
              <li v-for="drill in drills" :key="drill.name" class="notes__station">
                <RouterLink class="notes__note" :to="drill.to">
                  <span class="notes__dot" />
                  <span class="notes__name">{{ drill.name }}</span>
                  <span v-if="!profile" class="notes__count">po zalogowaniu</span>
                </RouterLink>
              </li>
            </ol>
          </section>
          <section
            v-for="group in shown"
            :key="group.name"
            class="notes__group"
            :style="{ '--notes-line': group.color }"
          >
            <h2 class="notes__line">{{ group.name }}</h2>
            <p v-if="group.hint" class="notes__hint">{{ group.hint }}</p>
            <ol class="notes__stations">
              <li v-for="topic in group.topics" :key="topic.topic" class="notes__station">
                <h3 v-if="topic.topic !== 'fundamenty'" class="notes__topic">{{ topic.name }}</h3>
                <RouterLink
                  v-for="note in topic.notes"
                  :key="note.slug"
                  class="notes__note"
                  :class="{ 'notes__note--done': note.done === note.exercises }"
                  :to="{ name: 'theory-note', params: { exam, topic: topic.topic, note: note.slug } }"
                >
                  <span class="notes__dot" />
                  <span class="notes__name">{{ note.title }}</span>
                  <span v-if="profile" class="notes__count">{{ note.done }}/{{ note.exercises }}</span>
                  <span v-else-if="!note.open" class="notes__count">po zalogowaniu</span>
                </RouterLink>
              </li>
            </ol>
          </section>
        </div>
      </template>
    </main>
  </div>
</template>

<style scoped>
.notes {
  min-height: 100svh;
}

.notes__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.notes__back {
  display: inline-flex;
  align-items: center;
  gap: 0.45rem;
  min-height: 2.75rem;
  margin-left: -0.5rem;
  padding: 0 0.875rem 0 0.25rem;
  border-radius: 999px;
  font-size: 1.0625rem;
  font-weight: 700;
  text-decoration: none;
}

.notes__back:hover {
  background: var(--hairline);
}

.notes__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.notes__marker {
  font-size: 1.1rem;
}

.notes__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  align-content: start;
  max-width: 76rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.notes__title {
  font-size: clamp(2rem, 1.4rem + 2.4vw, 3.2rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.notes__lead {
  max-width: 40rem;
  color: var(--ink-soft);
}

.notes__exams {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.notes__exam {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  padding: 0 1.1rem;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  font-weight: 650;
  text-decoration: none;
}

.notes__exam:hover {
  border-color: var(--ink);
}

.notes__exam.router-link-active {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--ground);
}

.notes__search {
  width: min(100%, 26rem);
  min-height: 3rem;
  padding: 0 1.1rem;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  background: var(--surface);
  color: inherit;
  font: inherit;
}

.notes__search:focus-visible {
  border-color: var(--ink);
  outline: none;
}

/* Karty linii mają różną wysokość, więc układają się kolumnami, a nie w rzędach. */
.notes__groups {
  columns: 21rem;
  column-gap: 1rem;
}

.notes__group {
  break-inside: avoid;
  margin-bottom: 1rem;
  padding: 1.25rem 1.25rem 1rem;
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.notes__line {
  font-size: 1.25rem;
  font-weight: 750;
}

.notes__hint,
.notes__count {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.notes__stations {
  position: relative;
  display: grid;
  gap: 0.9rem;
  margin: 0.9rem 0 0;
  padding: 0;
  list-style: none;
}

/* Tor linii za kropkami przystanków. */
.notes__stations::before {
  content: '';
  position: absolute;
  top: 0.5rem;
  bottom: 1.2rem;
  left: calc(0.55rem - 3px);
  width: 6px;
  border-radius: 3px;
  background: var(--notes-line);
}

.notes__topic {
  padding-left: 1.85rem;
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-weight: 650;
}

.notes__note {
  position: relative;
  display: grid;
  grid-template-columns: 1.1rem minmax(0, 1fr) auto;
  gap: 0.75rem;
  align-items: center;
  min-height: 2.75rem;
  text-decoration: none;
}

.notes__note:hover .notes__name {
  text-decoration: underline;
  text-underline-offset: 0.2em;
}

.notes__dot {
  width: 1.1rem;
  height: 1.1rem;
  border: 3px solid var(--ink);
  border-radius: 50%;
  background: var(--surface);
}

.notes__note--done .notes__dot {
  background: var(--ink);
}

.notes__name {
  font-weight: 650;
  line-height: 1.25;
}

.notes__count {
  font-variant-numeric: tabular-nums;
}
</style>
