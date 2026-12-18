<script setup lang="ts">
import { computed, onMounted, reactive, ref } from 'vue'
import { useRoute } from 'vue-router'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import {
  panelApi,
  type CompositionSelection,
  type CompositionSummary,
  type SheetSource,
} from '@/panel/api'
import { taskNumber, useProblems } from '@/panel/format'
import '@/assets/panel.css'

const exams = {
  e8: { label: 'Egzamin ósmoklasisty', points: 30 },
  'matura-podstawowa': { label: 'Matura podstawowa', points: 50 },
  'matura-rozszerzona': { label: 'Matura rozszerzona', points: 50 },
}
const sourceNames: Record<string, string> = {
  'maj-2025-5-2023': 'Maj 2025',
  'maj-2026-5-2023': 'Maj 2026',
  'probny-2026-12-2023': 'Próbny grudzień 2026',
}
const mixedSources = ['maj-2026-5-2023', 'probny-2026-12-2023']
const route = useRoute()
const { problems, run } = useProblems()
const catalog = ref<SheetSource[]>([])
const saved = ref<CompositionSummary[]>([])
const active = ref<(CompositionSummary & { problems: string[] }) | null>(null)
const busy = ref(false)
const pointsToDraw = ref(30)
const form = reactive<CompositionSelection>({
  exam: 'e8',
  title: '',
  sources: [],
  task_ids: [],
  whole: false,
  shuffle: false,
  lesson: true,
  seed: 0,
})

const byId = computed(
  () =>
    new Map(
      catalog.value.flatMap((source) =>
        source.tasks.map((task) => [task.id, { ...task, source: source.key }] as const),
      ),
    ),
)
const selectedPoints = computed(() => {
  const ids = form.whole
    ? (catalog.value
        .find((source) => source.key === form.sources[0])
        ?.tasks.map((task) => task.id) ?? [])
    : form.task_ids
  return ids.reduce((points, id) => points + (byId.value.get(id)?.points ?? 0), 0)
})
const canSave = computed(
  () => form.title.trim() && (form.whole || (form.sources.length > 0 && form.task_ids.length > 0)),
)

function examLabel(exam: string) {
  return exams[exam as keyof typeof exams].label
}

async function act(action: () => Promise<void>) {
  if (busy.value) return
  busy.value = true
  try {
    await run(action)
  } finally {
    busy.value = false
  }
}

async function load(initialId?: number) {
  await act(async () => {
    saved.value = await panelApi.sheetCompositions()
    if (initialId) await selectSaved(initialId)
    else catalog.value = await panelApi.sheetSources(form.exam)
  })
}

async function selectSaved(id: number) {
  const entry = await panelApi.sheetComposition(id)
  const sources = await panelApi.sheetSources(entry.exam)
  Object.assign(form, entry.selection)
  pointsToDraw.value = exams[entry.exam as keyof typeof exams].points
  catalog.value = sources
  active.value = entry
}

async function changeExam() {
  form.sources = []
  form.task_ids = []
  form.whole = false
  form.title = ''
  catalog.value = []
  pointsToDraw.value = exams[form.exam as keyof typeof exams].points
  await act(async () => {
    catalog.value = await panelApi.sheetSources(form.exam)
  })
}

function mixed() {
  form.whole = false
  form.sources = [...mixedSources]
  form.task_ids = []
  form.title = 'Maj i próbny grudzień 2026'
}

function whole(source: string) {
  form.whole = true
  form.sources = [source]
  form.task_ids = []
  form.title = sourceNames[source] ?? source
}

function toggleSource(key: string) {
  if (form.sources.includes(key)) {
    form.sources = form.sources.filter((source) => source !== key)
    form.task_ids = form.task_ids.filter((id) => byId.value.get(id)?.source !== key)
  } else {
    form.sources.push(key)
  }
}

function move(index: number, offset: number) {
  const next = index + offset
  const id = form.task_ids[index]!
  form.task_ids.splice(index, 1)
  form.task_ids.splice(next, 0, id)
}

function newSeed() {
  form.seed = crypto.getRandomValues(new Uint32Array(1))[0]!
}

async function draw() {
  await act(async () => {
    const result = await panelApi.drawComposition({
      exam: form.exam,
      sources: form.sources,
      seed: form.seed,
      points: pointsToDraw.value,
    })
    form.task_ids = result.task_ids
  })
}

async function save() {
  await act(async () => {
    const entry = await panelApi.saveComposition(form)
    saved.value.unshift(entry)
    active.value = entry
  })
}

async function approve(id: number) {
  await act(async () => {
    const entry = await panelApi.approveComposition(id)
    saved.value = saved.value.map((row) => (row.id === id ? entry : row))
    active.value = { ...entry, problems: [] }
  })
}

onMounted(() => load(Number(route.query.sklad) || undefined))
</script>

<template>
  <main class="panel">
    <PanelTabs />
    <h1>Składanie arkuszy</h1>
    <ul v-if="problems.length" class="panel__problems" role="alert">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <form class="panel__card" @submit.prevent="save">
      <fieldset :disabled="busy" class="composition__fields">
        <legend>Nowy skład</legend>
        <label>
          Egzamin
          <select v-model="form.exam" @change="changeExam">
            <option v-for="(exam, code) in exams" :key="code" :value="code">
              {{ exam.label }}
            </option>
          </select>
        </label>
        <div class="composition__actions">
          <button
            v-if="form.exam !== 'matura-rozszerzona'"
            class="button button--quiet"
            type="button"
            @click="mixed"
          >
            Maj + próbny grudzień 2026
          </button>
          <button
            v-if="form.whole"
            class="button button--quiet"
            type="button"
            @click="form.whole = false"
          >
            Przejdź do doboru zadań
          </button>
        </div>

        <section v-for="source in catalog" :key="source.key" class="composition__source">
          <div class="composition__actions">
            <label class="composition__check">
              <input
                :checked="form.sources.includes(source.key)"
                :disabled="form.whole"
                type="checkbox"
                @change="toggleSource(source.key)"
              />
              {{ sourceNames[source.key] }}
            </label>
            <button type="button" class="button button--quiet" @click="whole(source.key)">
              Wybierz cały arkusz
            </button>
          </div>
          <p v-for="problem in source.problems" :key="problem" class="composition__problem">
            {{ problem }}
          </p>
          <details v-if="source.tasks.length">
            <summary>
              {{ source.tasks.length }} zadań ·
              {{ source.tasks.filter((task) => task.problems.length).length }} z brakami
            </summary>
            <ul class="composition__tasks">
              <li v-for="task in source.tasks" :key="task.id">
                <div class="composition__actions">
                  <label
                    v-if="!form.whole && form.sources.includes(source.key)"
                    class="composition__check"
                  >
                    <input v-model="form.task_ids" type="checkbox" :value="task.id" />
                    Zad. {{ taskNumber(task) }} · {{ task.topic }} · {{ task.points }} pkt
                  </label>
                  <span v-else
                    >Zad. {{ taskNumber(task) }} · {{ task.topic }} · {{ task.points }} pkt</span
                  >
                  <RouterLink :to="{ name: 'panel-task', params: { id: task.id } }"
                    >Otwórz zadanie</RouterLink
                  >
                </div>
                <p v-if="task.problems.length" class="composition__problem">
                  {{ task.problems.join(' · ') }}
                </p>
                <p v-else-if="task.without_variant">
                  Decyzja właściciela o pozostawieniu oryginału
                </p>
              </li>
            </ul>
          </details>
        </section>

        <div v-if="!form.whole">
          <label>
            Punkty do losowania
            <input
              v-model.number="pointsToDraw"
              type="number"
              min="1"
              :max="exams[form.exam as keyof typeof exams].points"
              required
            />
          </label>
          <button
            type="button"
            class="button button--quiet"
            :disabled="!form.sources.length || !Number.isInteger(pointsToDraw)"
            @click="draw"
          >
            Losuj skład
          </button>
        </div>
        <div v-if="form.whole || form.task_ids.length">
          <h2>Wybrane zadania · {{ selectedPoints }} pkt</h2>
          <ol v-if="!form.whole" class="composition__selected">
            <li v-for="(id, index) in form.task_ids" :key="id">
              <div class="composition__actions">
                <span v-if="byId.has(id)">
                  {{ sourceNames[byId.get(id)!.source] }} · zad. {{ taskNumber(byId.get(id)!) }}
                </span>
                <span v-else>Zadanie {{ id }} jest niedostępne</span>
                <button
                  type="button"
                  class="button button--quiet"
                  :disabled="index === 0"
                  @click="move(index, -1)"
                >
                  Wyżej
                </button>
                <button
                  type="button"
                  class="button button--quiet"
                  :disabled="index === form.task_ids.length - 1"
                  @click="move(index, 1)"
                >
                  Niżej
                </button>
                <button
                  type="button"
                  class="button button--quiet"
                  @click="form.task_ids.splice(index, 1)"
                >
                  Usuń
                </button>
              </div>
            </li>
          </ol>
        </div>
        <label>
          Nazwa zestawu
          <input v-model="form.title" type="text" maxlength="120" required />
        </label>
        <div class="composition__actions">
          <label>
            Ziarno losowania
            <input v-model.number="form.seed" type="number" min="0" max="4294967295" required />
          </label>
          <button type="button" class="button button--quiet" @click="newSeed">Nowe ziarno</button>
        </div>
        <label class="composition__check">
          <input v-model="form.lesson" type="checkbox" />
          Dodaj wersję na lekcję z innymi liczbami (wymaga sprawdzonych szablonów)
        </label>
        <label v-if="form.lesson" class="composition__check">
          <input v-model="form.shuffle" type="checkbox" />
          Pomieszaj kolejność w wersji na lekcję
        </label>
        <div>
          <button type="submit" class="button" :disabled="!canSave">Zapisz nowy skład</button>
        </div>
        <p v-if="active" aria-live="polite">
          Otwarty zapis nr {{ active.id }} · <a href="#zapisane-sklady">Zobacz stan i podgląd</a>
        </p>
      </fieldset>
    </form>

    <section id="zapisane-sklady" class="panel__card">
      <h2>Zapisane składy</h2>
      <p v-if="!saved.length">Brak zapisanych składów.</p>
      <div v-for="entry in saved" :key="entry.id" class="composition__actions">
        <button
          type="button"
          class="button button--quiet"
          :disabled="busy"
          @click="act(() => selectSaved(entry.id))"
        >
          {{ entry.title }} · {{ examLabel(entry.exam) }} · nr {{ entry.id }}
        </button>
        <span>{{
          entry.approved
            ? 'Udostępniony'
            : entry.frozen
              ? 'Gotowy do zatwierdzenia'
              : 'Szkic z brakami'
        }}</span>
      </div>
      <div v-if="active" class="composition__fields">
        <h3>{{ active.title }} · zapis nr {{ active.id }}</h3>
        <ul v-if="active.problems.length" class="panel__problems">
          <li v-for="problem in active.problems" :key="problem">{{ problem }}</li>
        </ul>
        <div class="composition__actions">
          <RouterLink
            v-for="edition in active.frozen ? active.editions : ['dom']"
            :key="edition"
            class="button button--quiet"
            :to="{
              name: 'panel-composition-preview',
              params: { previewId: active.id, exam: active.exam, edition },
            }"
          >
            {{ edition === 'dom' ? 'Podgląd oryginału' : 'Podgląd na lekcję' }}
          </RouterLink>
        </div>
        <div v-if="active.frozen && !active.approved && !active.problems.length">
          <button class="button" type="button" :disabled="busy" @click="approve(active.id)">
            Zatwierdź i udostępnij uczniom
          </button>
          <p>Arkusz pojawi się w „Arkuszach sprawdzających” tego egzaminu.</p>
        </div>
      </div>
    </section>
  </main>
</template>

<style scoped>
.composition__fields {
  display: grid;
  gap: 1rem;
  min-width: 0;
  padding: 0;
  border: 0;
}

.composition__fields legend {
  margin-bottom: 0.75rem;
  font-size: 1.15rem;
  font-weight: 700;
}

.composition__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem 1rem;
}

.composition__check {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.composition__source {
  display: grid;
  gap: 0.5rem;
  padding: 0.75rem 0;
  border-block-start: 1px solid var(--hairline);
}

.composition__tasks,
.composition__selected {
  display: grid;
  gap: 0.6rem;
  padding-inline-start: 1.25rem;
}

.composition__problem {
  color: var(--ink-soft);
  font-size: 0.9rem;
}

summary {
  cursor: pointer;
}
</style>
