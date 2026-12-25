<script setup lang="ts">
import { computed, ref, watch } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import SheetActions from '@/components/sheet/SheetActions.vue'
import SheetTabs from '@/components/sheet/SheetTabs.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import { Rejected } from '@/practice'
import { plural, TASK_FORMS } from '@/utils/plural'
import {
  addVariant,
  dropProgress,
  listCheckSheets,
  listSheets,
  loadProgress,
  removeVariant,
  renameVariant,
  sheetTitle,
  type SheetSummary,
} from '@/sheets'

// check: arkusze sprawdzające zamiast arkuszy CKE.
const props = defineProps<{ exam: string; check?: boolean }>()

const router = useRouter()
const examInfo = computed(() => EXAMS.find((item) => item.id === props.exam)!)
const sheets = ref<SheetSummary[] | null>(null)
const offline = ref(false)
const needsLogin = ref(false)
// Arkusze zaczęte w tej przeglądarce i jeszcze nieoddane.
const started = ref<string[]>([])

// Po szybkiej zmianie zakładki lista z poprzedniej może przyjść jako ostatnia, więc przepada.
let request = 0

async function load() {
  const mine = ++request
  offline.value = false
  try {
    const listed = await (props.check ? listCheckSheets : listSheets)(props.exam)
    if (mine !== request) return
    sheets.value = listed
    started.value = sheets.value
      .filter((sheet) => loadProgress(props.exam, sheet.key))
      .map((sheet) => sheet.key)
  } catch (error) {
    if (mine !== request) return
    if (error instanceof Rejected && error.status === 401) {
      if (props.check) {
        needsLogin.value = true
        return
      }
      await router.replace({ name: 'login', query: { dalej: router.currentRoute.value.fullPath } })
      return
    }
    offline.value = true
  }
}

// Warianty stoją w karcie swojego arkusza, a nie jako osobne pozycje listy.
const originals = computed(() => sheets.value?.filter((sheet) => !sheet.variant_number) ?? [])

function variantsOf(sheet: SheetSummary) {
  return sheets.value!.filter((item) => item.variant_of === sheet.key)
}

// Wariant, którego nazwę uczeń właśnie zmienia, i wpisany tekst.
const renamed = ref<string | null>(null)
const newName = ref('')

function startRename(sheet: SheetSummary) {
  renamed.value = sheet.key
  newName.value = sheet.variant_name ?? ''
}

async function saveName(sheet: SheetSummary) {
  if (!(await attempt(() => renameVariant(props.exam, sheet.key, newName.value)))) return
  sheet.variant_name = newName.value.trim() || null
  renamed.value = null
}

// Arkusz z otwartym objaśnieniem wariantu.
const explained = ref<string | null>(null)
const busy = ref(false)
const problem = ref('')

const question = ref<HTMLDialogElement | null>(null)
const asked = ref<{ action: 'restart' | 'remove'; sheet: SheetSummary } | null>(null)

function ask(action: 'restart' | 'remove', sheet: SheetSummary) {
  asked.value = { action, sheet }
  question.value?.showModal()
}

async function confirm() {
  const { action, sheet } = asked.value!
  question.value?.close()
  if (action === 'remove') {
    if (!(await attempt(() => removeVariant(props.exam, sheet.key)))) return
  }
  dropProgress(props.exam, sheet.key)
  started.value = started.value.filter((item) => item !== sheet.key)
  // Następne warianty tego arkusza dostają od serwera nowe numery.
  if (action === 'remove') await load()
}

async function solveVariant(key: string) {
  await attempt(async () => {
    const variant = await addVariant(props.exam, key)
    await router.push({ name: 'sheet', params: { exam: props.exam, sheetKey: variant.key } })
  })
}

async function attempt(action: () => Promise<void>): Promise<boolean> {
  busy.value = true
  problem.value = ''
  try {
    await action()
    return true
  } catch (error) {
    problem.value =
      error instanceof Rejected ? error.problems.join(' ') : 'Brak połączenia. Spróbuj ponownie.'
    return false
  } finally {
    busy.value = false
  }
}

// Zakładki CKE i sprawdzające to ten sam widok, więc przy przejściu między nimi Vue go nie
// tworzy od nowa i lista musi się wczytać ponownie.
watch(() => [props.exam, props.check], load, { immediate: true })
</script>

<template>
  <div class="sheets" :style="{ '--marker-fill': `var(--exam-${exam})` }">
    <header class="sheets__top app-bar">
      <RouterLink class="sheets__back" :to="`/${exam}`">
        <AppIcon name="chevron-left" class="sheets__chevron" />
        <StationMarker :shape="examInfo.solid" class="sheets__marker" />
        <span>{{ examInfo.name }}</span>
      </RouterLink>
    </header>

    <main class="sheets__main">
      <SheetTabs :exam="exam" />
      <h1 class="sheets__title">{{ check ? 'Arkusze sprawdzające' : 'Arkusze CKE' }}</h1>
      <p class="sheets__hint">
        <template v-if="check">
          Arkusze ułożone z zadań CKE. Po oddaniu zobaczysz punkty i klucz odpowiedzi.
        </template>
        <template v-else>
          Cały arkusz z zegarem, jak na egzaminie. Odpowiedzi możesz sprawdzać po kolei albo
          dopiero po oddaniu, a na końcu zobaczysz wynik i czas każdego zadania.
        </template>
      </p>

      <ServerProblem v-if="offline" @retry="load" />
      <RouterLink v-else-if="needsLogin" class="button"
        :to="{ name: 'login', query: { dalej: router.currentRoute.value.fullPath } }">
        Zaloguj się, aby rozwiązać arkusz
      </RouterLink>
      <p v-else-if="sheets && !sheets.length" class="sheets__hint">
        <template v-if="check">
          Nie ma jeszcze dostępnych arkuszy sprawdzających.
        </template>
        <template v-else>Nie ma jeszcze pełnych arkuszy tego egzaminu.</template>
      </p>
      <p v-if="problem" class="sheets__problem" role="alert">{{ problem }}</p>
      <ul v-if="sheets?.length" class="sheets__list">
        <li v-for="sheet in originals" :key="sheet.key" class="sheets__item">
          <div>
            <h2 class="sheets__name">{{ sheetTitle(sheet) }}</h2>
            <p class="sheets__hint">
              {{ sheet.tasks }} {{ plural(sheet.tasks, TASK_FORMS) }} ·
              <template v-if="sheet.points < sheet.full_points">
                {{ sheet.points }} z {{ sheet.full_points }} pkt · niektórych zadań nie ma
              </template>
              <template v-else>{{ sheet.points }} pkt</template>
            </p>
            <RouterLink
              v-if="sheet.last"
              class="sheets__last"
              :to="{ name: 'sheet-result', params: { exam, id: sheet.last.id } }"
            >
              Ostatnio {{ sheet.last.points }} z {{ sheet.points }} pkt
            </RouterLink>
          </div>
          <SheetActions
            :exam="exam"
            :sheet="sheet"
            :started="started.includes(sheet.key)"
            :busy="busy"
            @restart="ask('restart', sheet)"
          />
          <div class="sheets__variant">
            <div class="sheets__actions">
              <button
                type="button"
                class="button button--quiet"
                :disabled="busy || !sheet.variant_tasks"
                @click="solveVariant(sheet.key)"
              >
                Rozwiąż wariant
              </button>
              <button
                type="button"
                class="sheets__info"
                aria-label="Co to jest wariant"
                :aria-expanded="explained === sheet.key"
                @click="explained = explained === sheet.key ? null : sheet.key"
              >
                i
              </button>
            </div>
            <p v-if="explained === sheet.key" class="sheets__hint">
              Wariant to ten sam arkusz z innymi, losowymi liczbami. Zadania są w tej samej
              kolejności.
              <template v-if="sheet.variant_tasks">
                Tutaj zmieniają się liczby w {{ sheet.variant_tasks }} z {{ sheet.tasks }} zadań{{
                  sheet.variant_tasks < sheet.tasks ? ', pozostałe są takie jak w oryginale' : ''
                }}. Każdy wariant zapisuje się pod tym arkuszem, w „Moich wariantach”.
              </template>
              <template v-else>
                Zadania z tego arkusza nie mają jeszcze przygotowanych wariantów.
              </template>
            </p>
            <details v-if="variantsOf(sheet).length" class="sheets__saved">
              <summary>Moje warianty ({{ variantsOf(sheet).length }})</summary>
              <ul class="sheets__list">
                <li
                  v-for="variant in variantsOf(sheet)"
                  :key="variant.key"
                  class="sheets__saved-item"
                >
                  <form
                    v-if="renamed === variant.key"
                    class="sheets__actions"
                    @submit.prevent="saveName(variant)"
                  >
                    <input
                      v-model="newName"
                      class="sheets__input"
                      maxlength="60"
                      aria-label="Nazwa wariantu"
                      :placeholder="sheetTitle({ ...variant, variant_name: null })"
                    />
                    <button type="submit" class="button" :disabled="busy">Zapisz</button>
                    <button type="button" class="button button--quiet" @click="renamed = null">
                      Anuluj
                    </button>
                  </form>
                  <template v-else>
                    <h3 class="sheets__variant-name">{{ sheetTitle(variant) }}</h3>
                    <RouterLink
                      v-if="variant.last"
                      class="sheets__last"
                      :to="{ name: 'sheet-result', params: { exam, id: variant.last.id } }"
                    >
                      Ostatnio {{ variant.last.points }} z {{ variant.points }} pkt
                    </RouterLink>
                    <SheetActions
                      :exam="exam"
                      :sheet="variant"
                      :started="started.includes(variant.key)"
                      :busy="busy"
                      @restart="ask('restart', variant)"
                      @rename="startRename(variant)"
                      @remove="ask('remove', variant)"
                    />
                  </template>
                </li>
              </ul>
            </details>
          </div>
        </li>
      </ul>
    </main>

    <dialog ref="question" class="sheets__question" aria-labelledby="sheets-question">
      <template v-if="asked">
        <h2 id="sheets-question" class="sheets__name">
          Czy na pewno chcesz
          {{ asked.action === 'remove' ? 'usunąć ten wariant' : 'zacząć arkusz od nowa' }}?
        </h2>
        <p>
          <template v-if="asked.action === 'remove'">
            {{ sheetTitle(asked.sheet) }} zniknie z listy razem z odpowiedziami, których jeszcze nie oddano. Tego nie da
            się cofnąć.
          </template>
          <template v-else>
            {{ sheetTitle(asked.sheet) }}: cały postęp w tym arkuszu zostanie utracony. Tego nie da
            się cofnąć.
          </template>
        </p>
        <div class="sheets__actions">
          <button type="button" class="button" @click="confirm">
            {{ asked.action === 'remove' ? 'Usuń wariant' : 'Zacznij od nowa' }}
          </button>
          <button type="button" class="button button--quiet" @click="question?.close()">
            Anuluj
          </button>
        </div>
      </template>
    </dialog>
  </div>
</template>

<style scoped>
.sheets {
  min-height: 100svh;
}

.sheets__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.sheets__back {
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

.sheets__back:hover {
  background: var(--hairline);
}

.sheets__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.sheets__marker {
  font-size: 1.1rem;
}

.sheets__main {
  display: grid;
  gap: 1rem;
  align-content: start;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.sheets__title {
  font-size: clamp(1.6rem, 1.2rem + 1.8vw, 2.6rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.sheets__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.sheets__list {
  display: grid;
  gap: 0.75rem;
  margin: 0;
  padding: 0;
  list-style: none;
}

.sheets__item {
  display: grid;
  gap: 1rem;
  padding: 1.25rem 1.5rem;
  border-radius: 1.25rem;
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.sheets__name {
  font-size: 1.25rem;
  font-weight: 750;
}

.sheets__last {
  font-size: 0.9375rem;
  font-weight: 650;
  text-underline-offset: 0.25em;
}

.sheets__actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.sheets__variant {
  display: grid;
  gap: 0.5rem;
  padding-top: 1rem;
  border-top: 1px solid var(--hairline);
}

.sheets__saved summary {
  min-height: 2.75rem;
  align-content: center;
  font-weight: 650;
  cursor: pointer;
}

.sheets__saved-item {
  display: grid;
  gap: 0.5rem;
  padding-block: 0.75rem;
  border-top: 1px solid var(--hairline);
}

.sheets__variant-name {
  font-size: 1.0625rem;
  font-weight: 700;
  overflow-wrap: anywhere;
}

.sheets__input {
  flex: 1 1 14rem;
  min-width: 0;
  min-height: 2.75rem;
  padding: 0 0.75rem;
  border: 1px solid var(--hairline);
  border-radius: 0.6rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
}

.sheets__info {
  width: 2.75rem;
  height: 2.75rem;
  border: 1px solid var(--hairline);
  border-radius: 50%;
  background: none;
  color: var(--ink-soft);
  font: inherit;
  font-weight: 700;
  cursor: pointer;
}

.sheets__problem {
  font-weight: 650;
}

.sheets__question {
  width: min(28rem, calc(100vw - 2rem));
  margin: auto;
  padding: 1.5rem;
  border: 0;
  border-radius: 1.25rem;
  background: var(--surface);
  color: var(--ink);
}

.sheets__question[open] {
  display: grid;
  gap: 1rem;
}

.sheets__question::backdrop {
  background: rgb(0 0 0 / 45%);
}
</style>
