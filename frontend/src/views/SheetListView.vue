<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRouter } from 'vue-router'
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import { EXAMS } from '@/config/exams'
import { savedPassword } from '@/access'
import { panelApi, type CompositionSummary } from '@/panel/api'
import { Rejected } from '@/practice'
import { plural, TASK_FORMS } from '@/utils/plural'
import {
  dropProgress,
  listCheckSheets,
  listSheets,
  loadProgress,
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
const drafts = ref<CompositionSummary[]>([])
const owner = savedPassword('panel') !== null

async function loadDrafts() {
  if (props.check && owner) {
    try {
      drafts.value = (await panelApi.sheetCompositions()).filter((row) => row.exam === props.exam && !row.approved)
    } catch {
      drafts.value = []
    }
  }
}
// Arkusze zaczęte w tej przeglądarce i jeszcze nieoddane.
const started = ref<string[]>([])

async function load() {
  offline.value = false
  try {
    sheets.value = await (props.check ? listCheckSheets : listSheets)(props.exam)
    started.value = sheets.value
      .filter((sheet) => loadProgress(props.exam, sheet.key))
      .map((sheet) => sheet.key)
  } catch (error) {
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

function startOver(key: string) {
  dropProgress(props.exam, key)
  started.value = started.value.filter((item) => item !== key)
}

onMounted(() => { void loadDrafts(); void load() })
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
      <h1 class="sheets__title">{{ check ? 'Arkusze sprawdzające' : 'Arkusze CKE' }}</h1>
      <section v-if="check" class="sheets__list">
        <RouterLink class="sheets__link" :to="{ name: 'panel-sheet-compositions' }">
          Panel właściciela · zapisane składy
        </RouterLink>
        <RouterLink v-for="draft in drafts" :key="draft.id" class="button button--quiet"
          :to="{ name: 'panel-composition-preview', params: { previewId: draft.id, exam, edition: 'dom' } }">
          Drukuj oryginał · {{ draft.title }} (nr {{ draft.id }})
        </RouterLink>
      </section>
      <p class="sheets__hint">
        <template v-if="check">
          Arkusze z wariantami zadań CKE oraz zestawy przygotowane na zajęcia i do domu.
        </template>
        <template v-else>
          Cały arkusz z zegarem, jak na egzaminie. Po oddaniu zobaczysz wynik i czas każdego
          zadania.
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
      <ul v-else-if="sheets" class="sheets__list">
        <li v-for="sheet in sheets" :key="sheet.key" class="sheets__item">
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
          <div class="sheets__actions">
            <RouterLink
              class="button"
              :class="{ 'button--quiet': sheet.last && !started.includes(sheet.key) }"
              :to="{ name: 'sheet', params: { exam, sheetKey: sheet.key } }"
            >
              {{ started.includes(sheet.key) ? 'Dokończ' : 'Rozwiąż' }}
            </RouterLink>
            <button
              v-if="started.includes(sheet.key)"
              type="button"
              class="sheets__link"
              @click="startOver(sheet.key)"
            >
              Zacznij od nowa
            </button>
            <RouterLink
              class="sheets__link"
              :to="{ name: 'sheet-print', params: { exam, sheetKey: sheet.key } }"
            >
              Drukuj
            </RouterLink>
          </div>
        </li>
      </ul>
    </main>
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
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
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

.sheets__link {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--ink-soft);
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}
</style>
