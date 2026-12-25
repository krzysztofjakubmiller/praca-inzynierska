<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { API_URL } from '@/access'
import { topicName } from '@/theory'

interface Chapter {
  title: string
  topics: { number: string; title: string }[]
}

// Numery tematów z książki, np. ['1.3', '5.1'].
const marked = defineModel<string[]>({ required: true })

const chapters = ref<Chapter[]>([])
// Stacja mapy i tematy z książki, które trzeba do niej przerobić.
const stations = ref<Record<string, string[]>>({})
const problem = ref('')

onMounted(async () => {
  try {
    const response = await fetch(`${API_URL}/api/book/e8`, { credentials: 'include' })
    if (!response.ok) throw new Error()
    const book = await response.json()
    chapters.value = book.chapters
    stations.value = book.stations
  } catch {
    problem.value = 'Nie udało się wczytać spisu tematów.'
  }
})

const progress = computed(() =>
  Object.entries(stations.value).map(([code, needed]) => ({
    name: topicName('e8', code),
    needed,
    missing: needed.filter((number) => !marked.value.includes(number)),
  })),
)
const done = computed(() => progress.value.filter((station) => !station.missing.length))
const started = computed(() =>
  progress.value.filter(
    (station) => station.missing.length && station.missing.length < station.needed.length,
  ),
)

function markedIn(chapter: Chapter): number {
  return chapter.topics.filter((topic) => marked.value.includes(topic.number)).length
}

function toggleChapter(chapter: Chapter) {
  const numbers = chapter.topics.map((topic) => topic.number)
  const others = marked.value.filter((number) => !numbers.includes(number))
  marked.value = markedIn(chapter) === numbers.length ? others : [...others, ...numbers]
}
</script>

<template>
  <p v-if="problem" role="alert">{{ problem }}</p>
  <div v-else-if="chapters.length" class="book">
    <div class="book__chapters">
      <fieldset v-for="(chapter, index) in chapters" :key="chapter.title" class="book__chapter">
        <legend class="book__legend">{{ index + 1 }}. {{ chapter.title }}</legend>
        <label class="book__row book__row--chapter">
          <input
            type="checkbox"
            :checked="markedIn(chapter) === chapter.topics.length"
            :indeterminate="markedIn(chapter) > 0 && markedIn(chapter) < chapter.topics.length"
            @change="toggleChapter(chapter)"
          />
          <span>{{ index + 1 }}. {{ chapter.title }}</span>
        </label>
        <label v-for="topic in chapter.topics" :key="topic.number" class="book__row">
          <input v-model="marked" type="checkbox" :value="topic.number" />
          <span>{{ topic.number }} {{ topic.title }}</span>
        </label>
      </fieldset>
    </div>

    <div class="book__map">
      <h3>Stacje na mapie ucznia</h3>
      <p>
        <strong>Zrobione ({{ done.length }} z {{ progress.length }}):</strong>
        {{ done.map((station) => station.name).join(', ') || 'jeszcze żadna' }}
      </p>
      <ul v-if="started.length" class="book__missing">
        <li v-for="station in started" :key="station.name">
          {{ station.name }}: brakuje {{ station.missing.join(', ') }}
        </li>
      </ul>
      <p class="book__hint">
        Tematy 5.4 i 8.1 nie odhaczają żadnej stacji. Zadań z okręgami jest na egzaminie bardzo
        mało, a zadania na dowodzenie są w wielu stacjach.
      </p>
    </div>
  </div>
</template>

<style scoped>
.book {
  display: grid;
  gap: 1.25rem;
}

.book__chapters {
  columns: 16rem;
  column-gap: 1.5rem;
}

.book__chapter {
  min-width: 0;
  margin: 0;
  padding: 0 0 1rem;
  border: 0;
  break-inside: avoid;
}

/* Nazwę grupy słyszy czytnik ekranu, a widać ją przy polu całego działu. */
.book__legend {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
}

.book__row {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-height: 2.75rem;
  padding-left: 1.75rem;
  font-size: 1rem;
  font-weight: 500;
  cursor: pointer;
}

.book__row--chapter {
  padding-left: 0;
  font-weight: 700;
}

.book__row input {
  flex: none;
  width: 1.2rem;
  height: 1.2rem;
  margin: 0;
}

.book__map {
  display: grid;
  gap: 0.5rem;
}

.book__map h3 {
  font-weight: 700;
}

.book__missing {
  display: grid;
  gap: 0.25rem;
  padding: 0;
  list-style: none;
}

.book__hint {
  color: var(--ink-soft);
}
</style>
