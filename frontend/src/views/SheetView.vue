<script setup lang="ts">
import {
  computed,
  nextTick,
  onBeforeUnmount,
  onMounted,
  provide,
  ref,
  useTemplateRef,
  watch,
} from 'vue'
import { sheetSolutions } from '@/components/task/solutionState'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import SheetCheck from '@/components/sheet/SheetCheck.vue'
import SheetTask from '@/components/sheet/SheetTask.vue'
import type { Photo } from '@/photo'
import { Rejected, type ChatMessage } from '@/practice'
import { plural, TASK_FORMS } from '@/utils/plural'
import {
  checkedResult,
  checkTask,
  countPause,
  doneCount,
  dropOutdated,
  dropProgress,
  elapsedSeconds,
  formatTime,
  handIn,
  handInBody,
  isAnswered,
  liveScore,
  loadProgress,
  loadSheet,
  loadUnfinished,
  openTask,
  formatPace,
  pacePercent,
  pause,
  pauseAt,
  planLead,
  readTyped,
  restoreProgress,
  resume,
  saveAnswers,
  saveProgress,
  sheetNumbers,
  sheetsPage,
  sheetTitle,
  startProgress,
  taskNumber,
  type Sheet,
  type SheetProgress,
  type UnfinishedAttempt,
} from '@/sheets'

const props = defineProps<{ exam: string; sheetKey: string }>()

const router = useRouter()
const sheet = ref<Sheet | null>(null)
const progress = ref<SheetProgress | null>(null)
const problem = ref('')
const offline = ref(false)
const busy = ref(false)
const confirming = ref(false)
const now = ref(Date.now())
let timer: ReturnType<typeof setInterval> | undefined
// Rozpoczęte podejście z serwera, gdy ta przeglądarka nie ma swojego zapisu.
const unfinished = ref<UnfinishedAttempt | null>(null)

// Po tylu minutach bez ruchu zegar cofa się do ostatniego ruchu. Krócej się nie da, bo długie
// zadanie liczy się na kartce, bez dotykania ekranu.
const IDLE_MINUTES = 30
const MOVES = ['pointerdown', 'pointermove', 'keydown', 'scroll']
let movedAt = Date.now()
const idle = ref(false)
// Strona schowana: zablokowany telefon albo inna karta. Zegar stoi, ale zadanie zostaje na
// ekranie, bo inaczej po zrobieniu zdjęcia aparatem znikałaby rozmowa z konduktorem.
const away = ref(false)

// Przy liczeniu na kartce telefon sam by się zablokował i zatrzymał zegar, więc podczas
// rozwiązywania ekran nie gaśnie.
let screenLock: WakeLockSentinel | null = null

async function keepScreenOn(running: boolean) {
  if (!running) {
    await screenLock?.release()
    screenLock = null
    return
  }
  try {
    screenLock = await navigator.wakeLock.request('screen')
  } catch {
    // Starsza przeglądarka albo tryb oszczędzania baterii: ekran gaśnie jak zwykle.
  }
}

const task = computed(() => sheet.value?.tasks[progress.value?.current ?? 0] ?? null)
provide(sheetSolutions, new Map())
const reviewed = computed(() => task.value && progress.value?.given[task.value.id]?.checked)
const elapsed = computed(() => (progress.value ? elapsedSeconds(progress.value, now.value) : 0))
const left = computed(() => (sheet.value ? sheet.value.minutes * 60 - elapsed.value : 0))
const lead = computed(() =>
  sheet.value && progress.value ? planLead(sheet.value, progress.value, now.value) : 0,
)
const leadText = computed(() => {
  if (Math.abs(lead.value) < 60) return 'zgodnie z planem'
  return `${formatTime(Math.abs(lead.value))} ${lead.value > 0 ? 'przed planem' : 'za planem'}`
})
const score = computed(() =>
  sheet.value && progress.value ? liveScore(sheet.value, progress.value) : null,
)
const donePercent = computed(() =>
  score.value ? Math.round((score.value.done / sheet.value!.points) * 100) : 0,
)
// Wskaźniki na bieżąco; kreska, dopóki nie ma z czego liczyć.
const stats = computed(() => {
  if (!sheet.value || !score.value) return []
  const { done, graded, points } = score.value
  const total = sheet.value.points
  return [
    {
      name: 'Zrobione',
      value: `${donePercent.value}%`,
      detail: `${done} z ${total} pkt`,
    },
    {
      name: 'Poprawne',
      value: graded ? `${Math.round((points / graded) * 100)}%` : '–',
      detail: graded ? `${points} z ${graded} pkt` : 'po pierwszym zadaniu',
    },
    {
      name: 'Tempo',
      value: done ? formatPace(pacePercent(sheet.value, done, elapsed.value)) : '–',
      detail: done ? leadText.value : 'po pierwszym zadaniu',
      late: done > 0 && lead.value < -60,
    },
  ]
})
const numbers = computed(() => (sheet.value ? sheetNumbers(sheet.value) : []))
const studied = computed(() => sheet.value?.tasks.filter((item) => item.studied).length ?? 0)
const RESULTS = { right: 'dobrze', partial: 'częściowo dobrze', wrong: 'źle' }

function numberResult(index: number) {
  const item = sheet.value!.tasks[index]!
  return checkedResult(item, progress.value!.given[item.id]!)
}

const unanswered = computed(() =>
  sheet.value && progress.value
    ? sheet.value.tasks.filter((item) => !isAnswered(item, progress.value!.given[item.id]!))
    : [],
)

const startedCount = computed(() => {
  if (!sheet.value || !unfinished.value) return 0
  const { tasks } = sheet.value
  return doneCount(tasks, restoreProgress(tasks, unfinished.value))
})

async function load() {
  problem.value = ''
  offline.value = false
  try {
    sheet.value = await loadSheet(props.exam, props.sheetKey)
    const saved = loadProgress(props.exam, props.sheetKey)
    // Zapis z innego składu arkusza (np. po poprawce zadań) nie pasuje do zadań, więc przepada.
    const fits = saved && sheet.value.tasks.every((item) => saved.given[item.id])
    if (fits) dropOutdated(sheet.value.tasks, saved)
    // Zapis z idącym zegarem zostaje po nagłym zamknięciu przeglądarki.
    if (fits && saved.pausedAt === null) {
      pauseAt(saved, sheet.value.tasks, saved.savedAt ?? saved.enteredAt)
    }
    progress.value = fits ? saved : null
    if (fits) await finishIfChecked()
    else unfinished.value = await loadUnfinished(props.exam, props.sheetKey)
  } catch (error) {
    if (error instanceof Rejected && error.status === 401) {
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    if (error instanceof Rejected) problem.value = error.problems.join(' ')
    else offline.value = true
  }
}

function restore() {
  progress.value = restoreProgress(sheet.value!.tasks, unfinished.value!)
  dropOutdated(sheet.value!.tasks, progress.value)
  goOn()
  finishIfChecked()
}

function goOn() {
  resume(progress.value!, Date.now())
  idle.value = false
}

function countIdle() {
  countPause(progress.value!)
  idle.value = false
}

function checkIdle() {
  if (progress.value?.pausedAt !== null || Date.now() - movedAt < IDLE_MINUTES * 60_000) return
  pauseAt(progress.value, sheet.value!.tasks, movedAt)
  idle.value = true
  keepAnswers()
}

// Najpierw sprawdzenie: po wybudzeniu komputera pierwszy ruch myszy ukryłby długą przerwę.
function onMove() {
  checkIdle()
  movedAt = Date.now()
}

function onVisibility() {
  if (document.hidden) {
    checkIdle()
    away.value = progress.value?.pausedAt === null
    stopOnLeave()
  } else {
    if (away.value && progress.value) resume(progress.value, Date.now())
    away.value = false
    movedAt = Date.now()
  }
}

function start() {
  progress.value = startProgress(sheet.value!.tasks, Date.now())
}

async function keepAnswers() {
  try {
    await saveAnswers(props.exam, props.sheetKey, sheet.value!, progress.value!, Date.now())
  } catch {
    // Odpowiedzi są też w przeglądarce, a następny zapis albo oddanie wyśle wszystkie od nowa.
  }
}

function go(index: number) {
  if (progress.value!.pausedAt !== null) goOn()
  openTask(progress.value!, sheet.value!.tasks, index, Date.now())
  readTyped(sheet.value!.tasks, progress.value!)
    .catch(() => {
      // Bez serwera wpis zostaje w przeglądarce i odczyta się przy następnym przejściu albo oddaniu.
    })
    .then(keepAnswers)
  confirming.value = false
  window.scrollTo(0, 0)
}

function stop() {
  pause(progress.value!, sheet.value!.tasks, Date.now())
  keepAnswers()
}

// Wyjście ze strony zatrzymuje zegar, żeby czas poza arkuszem nie liczył się do zadania.
function stopOnLeave() {
  if (progress.value && progress.value.pausedAt === null) {
    stop()
    saveProgress(props.exam, props.sheetKey, progress.value)
  }
}

// Zdjęcia rozwiązań według id zadania. Tylko w pamięci strony, bo na zapis w przeglądarce są za
// duże; przejście do innego zadania ich nie gubi.
const photos = ref<Record<number, Photo | null>>({})
const unsent = computed(() =>
  (sheet.value?.tasks ?? []).filter(
    (item) => photos.value[item.id] && !progress.value?.given[item.id]?.checked,
  ),
)

const sheetCheck = useTemplateRef<InstanceType<typeof SheetCheck>>('sheetCheck')

async function check(messages?: ChatMessage[]) {
  busy.value = true
  const picture = photos.value[task.value!.id]?.picture
  let reply
  try {
    reply = await checkTask(
      props.exam,
      props.sheetKey,
      sheet.value!.tasks,
      progress.value!,
      Date.now(),
      messages ? { messages } : picture,
    )
  } finally {
    busy.value = false
  }
  finishIfChecked()
  return reply
}

// Sprawdzonej odpowiedzi nie da się zmienić, więc po sprawdzeniu wszystkich zadań nie ma na co
// czekać z oddaniem.
async function finishIfChecked() {
  if (sheet.value!.tasks.every((item) => progress.value?.given[item.id]!.checked)) await finish()
}

const finishBox = useTemplateRef<HTMLElement>('finishBox')

async function askToFinish() {
  confirming.value = true
  await nextTick()
  finishBox.value!.scrollIntoView({ block: 'center' })
}

async function finish() {
  if (progress.value!.pausedAt !== null) goOn()
  busy.value = true
  problem.value = ''
  try {
    await readTyped(sheet.value!.tasks, progress.value!)
    const body = handInBody(sheet.value!, progress.value!, Date.now())
    const { id } = await handIn(props.exam, props.sheetKey, body)
    dropProgress(props.exam, props.sheetKey)
    progress.value = null
    await router.replace({ name: 'sheet-result', params: { exam: props.exam, id } })
  } catch (error) {
    problem.value =
      error instanceof Rejected
        ? error.problems.join(' ')
        : 'Nie udało się oddać arkusza. Odpowiedzi są zapisane, spróbuj jeszcze raz.'
  } finally {
    busy.value = false
  }
}

watch(
  progress,
  (value) => {
    if (value) saveProgress(props.exam, props.sheetKey, value)
  },
  { deep: true },
)

watch(
  () => progress.value !== null && progress.value.pausedAt === null,
  (running) => keepScreenOn(running),
)

onMounted(() => {
  load()
  timer = setInterval(() => {
    now.value = Date.now()
    checkIdle()
  }, 1000)
  window.addEventListener('pagehide', stopOnLeave)
  document.addEventListener('visibilitychange', onVisibility)
  for (const move of MOVES) document.addEventListener(move, onMove, { passive: true })
})

onBeforeUnmount(() => {
  clearInterval(timer)
  window.removeEventListener('pagehide', stopOnLeave)
  document.removeEventListener('visibilitychange', onVisibility)
  for (const move of MOVES) document.removeEventListener(move, onMove)
  stopOnLeave()
  keepScreenOn(false)
  // Ocena wysłanego zdjęcia może przyjść już po wyjściu. Bez tego oddałaby arkusz i przeniosła
  // ucznia z innej strony na wynik.
  progress.value = null
})
</script>

<template>
  <div class="sheet" :style="{ '--exam': `var(--exam-${exam})` }">
    <header class="sheet__top app-bar">
      <RouterLink class="sheet__back" :to="sheetsPage(exam, sheet)">
        <AppIcon name="chevron-left" class="sheet__chevron" />
        Arkusze
      </RouterLink>
      <button
        v-if="progress && progress.pausedAt === null"
        type="button"
        class="sheet__pause"
        @click="stop"
      >
        Zatrzymaj zegar
      </button>
    </header>

    <ServerProblem v-if="offline" @retry="load" />
    <p v-else-if="problem && !sheet" class="sheet__problem" role="alert">{{ problem }}</p>

    <template v-else-if="sheet">
      <div class="sheet__bar">
        <h1 class="sheet__title">{{ sheetTitle(sheet) }}</h1>
        <div v-if="progress" class="sheet__clock" role="timer" aria-live="off">
          <strong :class="{ sheet__late: left < 0 }">
            {{ left < 0 ? `+${formatTime(-left)}` : formatTime(left) }}
          </strong>
          <span>{{ left < 0 ? 'po czasie' : 'zostało' }}</span>
        </div>
        <div
          class="sheet__track"
          role="progressbar"
          aria-label="Zrobione"
          aria-valuemin="0"
          aria-valuemax="100"
          :aria-valuenow="donePercent"
        >
          <span :style="{ width: `${donePercent}%` }" />
        </div>
      </div>

      <main class="sheet__main">
        <section v-if="!progress" class="sheet__card sheet__intro">
          <p>
            {{ sheet.tasks.length }} {{ plural(sheet.tasks.length, TASK_FORMS) }},
            {{ sheet.points }} pkt, {{ sheet.minutes }}
            {{ plural(sheet.minutes, ['minuta', 'minuty', 'minut'])
            }}{{ sheet.points < sheet.full_points ? '.' : ', jak na egzaminie.' }}
          </p>
          <p v-if="sheet.points < sheet.full_points" class="sheet__hint">
            Niektórych zadań z tego arkusza nie ma, bo zostały wycięte. Arkusz ma przez to
            {{ sheet.points }} z {{ sheet.full_points }} pkt, a czas jest krótszy w tej samej
            proporcji.
          </p>
          <p class="sheet__hint">
            Każde zadanie możesz sprawdzić od razu, ale sprawdzonej odpowiedzi nie da się już
            zmienić. W zadaniu otwartym wpisz wynik, wyślij zdjęcie całego rozwiązania albo opisz je
            Konduktorowi na czacie.
            Zegar możesz zatrzymać, a zablokowanie telefonu albo wyjście ze strony zatrzymuje go
            samo. Aplikacja zapisuje czas każdego zadania i porówna go z planem i z innymi uczniami.
          </p>
          <p v-if="studied" class="sheet__hint">
            ★ {{ studied }} {{ plural(studied, TASK_FORMS) }} z tematów już przerabianych,
            {{ sheet.tasks.length - studied }} z nowych.
          </p>
          <template v-if="unfinished">
            <p>
              Masz rozpoczęty ten arkusz. Zrobione zadania: {{ startedCount }} z
              {{ sheet.tasks.length }}, ostatnio
              {{ new Date(unfinished.last_at).toLocaleDateString('pl-PL', { dateStyle: 'long' }) }}.
            </p>
            <div class="sheet__steps">
              <button type="button" class="button" @click="restore">Dokończ</button>
              <button type="button" class="button button--quiet" @click="start">
                Zacznij od nowa
              </button>
            </div>
          </template>
          <button v-else type="button" class="button" @click="start">Zacznij arkusz</button>
        </section>

        <section v-else-if="progress.pausedAt !== null && !away" class="sheet__card sheet__intro">
          <p>Zegar zatrzymany.</p>
          <p v-if="idle">
            Przez {{ IDLE_MINUTES }} minut nic się tu nie działo, więc zegar cofnął się do ostatniego
            ruchu.
          </p>
          <p class="sheet__hint">
            Zostało {{ formatTime(Math.max(left, 0)) }}.
            <template v-if="reviewed">Zmiana zadania wznowi zegar.</template>
            <template v-else>Zadania są schowane do wznowienia.</template>
          </p>
          <div class="sheet__steps">
            <button type="button" class="button" @click="goOn">Wznów</button>
            <button v-if="idle" type="button" class="button button--quiet" @click="countIdle">
              Dolicz, liczę na kartce
            </button>
          </div>
        </section>

        <template v-if="progress && task && (progress.pausedAt === null || away || reviewed)">
          <dl class="sheet__stats">
            <div v-for="stat in stats" :key="stat.name" class="sheet__stat">
              <dt>{{ stat.name }}</dt>
              <dd class="sheet__value" :class="{ sheet__late: stat.late }">{{ stat.value }}</dd>
              <dd class="sheet__detail">{{ stat.detail }}</dd>
            </div>
          </dl>

          <section class="sheet__card">
            <p class="sheet__meta">
              Zadanie {{ taskNumber(task) }} · {{ task.max_points }} pkt
              <span v-if="task.studied" class="sheet__studied">★ temat już przerabiany</span>
            </p>
            <SheetTask
              :key="task.id"
              :given="progress.given[task.id]!"
              :task="task"
              :photo="photos[task.id] ?? null"
              checking
              :busy="busy"
              :board-key="`tablica-${progress.startedAt}-${task.id}`"
              @write="sheetCheck?.startAnswer()"
              @update:photo="(value) => (photos[task!.id] = value)"
              @update:given="(value) => (progress!.given[task!.id] = value)"
            />
            <SheetCheck
              ref="sheetCheck"
              :key="`sprawdzenie-${task.id}`"
              v-model:checked="progress.given[task.id]!.checked"
              :task="task"
              :given="progress.given[task.id]!"
              :photo="photos[task.id] ?? null"
              :about="`${task.topic_name} · ${sheetTitle(sheet)}, zad. ${taskNumber(task)}`"
              :check="check"
              :busy="busy"
            />
            <div class="sheet__steps">
              <button
                type="button"
                class="button button--quiet"
                :disabled="progress.current === 0"
                @click="go(progress.current - 1)"
              >
                Poprzednie
              </button>
              <button
                v-if="progress.current < sheet.tasks.length - 1"
                type="button"
                class="button"
                @click="go(progress.current + 1)"
              >
                Następne
              </button>
              <button v-else type="button" class="button" @click="askToFinish">
                Oddaj arkusz
              </button>
            </div>
          </section>

          <nav class="sheet__numbers" aria-label="Zadania arkusza">
            <template v-for="item in numbers" :key="item.label">
              <button
                v-if="item.index === null"
                type="button"
                class="sheet__number"
                disabled
                :title="`Zadania ${item.label} nie ma, zostało wycięte`"
              >
                {{ item.label }}
              </button>
              <button
                v-else
                type="button"
                class="sheet__number"
                :class="[
                  numberResult(item.index) && `sheet__number--${numberResult(item.index)}`,
                  {
                    'sheet__number--studied': sheet.tasks[item.index]!.studied,
                    'sheet__number--done': isAnswered(
                      sheet.tasks[item.index]!,
                      progress.given[sheet.tasks[item.index]!.id]!,
                    ),
                  },
                ]"
                :title="numberResult(item.index) ? RESULTS[numberResult(item.index)!] : undefined"
                :aria-current="item.index === progress.current ? 'step' : undefined"
                @click="go(item.index)"
              >
                {{ item.label }}
              </button>
            </template>
          </nav>
          <p v-if="sheet.missing.length" class="sheet__hint">
            Szare numery to zadania wycięte z arkusza.
          </p>
          <p class="sheet__hint">
            Zielony numer: dobrze, czerwony: źle, dwa kolory: część punktów.
          </p>
          <p class="sheet__hint">
            Tempo 0% to czas dokładnie według planu, plus znaczy szybciej, a minus wolniej. Do
            poprawnych liczą się tylko sprawdzone zadania.
          </p>
          <p v-if="studied" class="sheet__hint">
            ★ {{ studied }} {{ plural(studied, TASK_FORMS) }} z tematów już przerabianych,
            {{ sheet.tasks.length - studied }} z nowych.
          </p>

          <section ref="finishBox" class="sheet__finish">
            <button
              v-if="!confirming && progress.current < sheet.tasks.length - 1"
              type="button"
              class="button button--quiet"
              @click="askToFinish"
            >
              Oddaj arkusz
            </button>
            <template v-if="confirming">
              <p>
                <template v-if="unanswered.length">
                  Bez odpowiedzi: {{ unanswered.map(taskNumber).join(', ') }}.
                </template>
                <template v-if="unsent.length">
                  Zdjęcia dodane, ale niewysłane: {{ unsent.map(taskNumber).join(', ') }}.
                </template>
                Po oddaniu odpowiedzi nie da się już zmienić.
              </p>
              <div class="sheet__steps">
                <button type="button" class="button" :disabled="busy" @click="finish">Oddaj</button>
                <button type="button" class="button button--quiet" @click="confirming = false">
                  Wróć do zadań
                </button>
              </div>
            </template>
            <p v-if="problem" class="sheet__problem" role="alert">{{ problem }}</p>
          </section>
        </template>
      </main>
    </template>
  </div>
</template>

<style scoped>
.sheet {
  min-height: 100svh;
}

.sheet__top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.sheet__back {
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

.sheet__back:hover {
  background: var(--hairline);
}

.sheet__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.sheet__pause {
  min-height: 2.75rem;
  padding: 0 0.25rem;
  border: 0;
  background: none;
  color: var(--ink);
  font: inherit;
  font-weight: 650;
  text-decoration: underline;
  text-underline-offset: 0.25em;
  cursor: pointer;
}

.sheet__bar {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.75rem 1rem;
  align-items: center;
  padding: clamp(1rem, 0.7rem + 1.2vw, 1.75rem) var(--gutter) 0;
}

.sheet__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
  overflow-wrap: anywhere;
}

.sheet__clock {
  display: grid;
  justify-items: end;
  color: var(--ink-soft);
  font-size: 0.875rem;
  font-weight: 650;
}

.sheet__clock strong {
  color: var(--ink);
  font-size: clamp(1.35rem, 1.2rem + 0.6vw, 1.75rem);
  font-weight: 800;
  font-stretch: 82%;
  font-variant-numeric: tabular-nums;
}

.sheet__clock .sheet__late,
.sheet__late {
  color: var(--danger);
}

.sheet__track {
  grid-column: 1 / -1;
  height: 0.3rem;
  margin-inline: calc(-1 * var(--gutter));
  background: var(--track);
}

.sheet__track span {
  display: block;
  height: 100%;
  background: var(--exam);
}

.sheet__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.25rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.sheet__card {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1.5rem;
  padding: clamp(1.25rem, 0.9rem + 1.8vw, 2.5rem);
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.sheet__intro {
  justify-items: start;
  gap: 1rem;
  font-size: 1.125rem;
  font-weight: 650;
}

.sheet__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 400;
}

.sheet__stats {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 0.5rem;
  margin: 0;
}

.sheet__stat {
  display: grid;
  align-content: start;
  gap: 0.2rem;
  padding: 0.75rem;
  border-radius: 0.8rem;
  background: var(--surface);
  color: var(--ink-soft);
  font-size: 0.8125rem;
  line-height: 1.25;
}

.sheet__stat dd {
  margin: 0;
}

.sheet__value {
  color: var(--ink);
  font-size: 1.5rem;
  font-weight: 800;
  font-stretch: 82%;
  font-variant-numeric: tabular-nums;
  line-height: 1.1;
}

.sheet__value.sheet__late {
  color: var(--danger);
}

.sheet__detail {
  font-variant-numeric: tabular-nums;
}

.sheet__meta {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 650;
}

.sheet__studied {
  margin-left: 0.35rem;
  color: var(--exam);
  white-space: nowrap;
}

.sheet__steps {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.sheet__numbers {
  display: flex;
  flex-wrap: wrap;
  gap: 0.4rem;
}

.sheet__number {
  position: relative;
  min-width: 2.75rem;
  min-height: 2.75rem;
  padding: 0 0.5rem;
  border: 2px solid var(--hairline);
  border-radius: 0.6rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-weight: 700;
  font-variant-numeric: tabular-nums;
  cursor: pointer;
}

.sheet__number:disabled {
  border-style: dashed;
  background: var(--track);
  color: var(--ink-soft);
  cursor: not-allowed;
}

/* Znaki leżą w rogach, żeby wszystkie numery miały tę samą szerokość. */
.sheet__number::before,
.sheet__number::after {
  position: absolute;
  right: 0.15rem;
  font-size: 0.6875rem;
  line-height: 1;
}

.sheet__number--studied::after {
  content: '★';
  top: 0.1rem;
}

.sheet__number--done {
  border-color: var(--ink);
  background: var(--ink);
  color: var(--surface);
}

.sheet__number--right,
.sheet__number--partial,
.sheet__number--wrong {
  border-color: transparent;
  background: var(--correct) border-box;
  color: var(--surface);
}

.sheet__number--wrong {
  background: var(--danger) border-box;
}

.sheet__number--partial {
  background: linear-gradient(135deg, var(--correct) 50%, var(--danger) 50%) border-box;
}

/* Sam kolor nie wystarczy osobie, która nie odróżnia czerwonego od zielonego. */
.sheet__number--right::before {
  content: '✓';
  bottom: 0.1rem;
}

.sheet__number--wrong::before {
  content: '✗';
  bottom: 0.1rem;
}

.sheet__number[aria-current='step'] {
  outline: 3px solid var(--exam);
  outline-offset: 2px;
}

.sheet__finish {
  display: grid;
  justify-items: start;
  gap: 0.75rem;
}

.sheet__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
