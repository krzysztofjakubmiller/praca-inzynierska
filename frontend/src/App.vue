<script setup lang="ts">
import { computed, onMounted, ref, watchEffect } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import ServerProblem from '@/components/ServerProblem.vue'
import { refreshProfile } from '@/profile'
import { checkViewportSoon } from '@/stuckViewport'
import { darkShade, theme } from '@/theme'

const route = useRoute()
const router = useRouter()

// Każda strona aplikacji to osobny plik pobierany przy pierwszym wejściu. Bez serwera, albo po
// wdrożeniu nowej wersji, gdy stary plik zniknął, przejście się nie udaje i zostawała pusta strona.
// Ponowienie wczytuje adres od nowa, razem z aktualną wersją aplikacji.
const failedPath = ref<string | null>(null)
router.onError((_error, to) => {
  failedPath.value = to.fullPath
})

function reload() {
  window.location.assign(failedPath.value!)
}

// Motyw z ustawień konta dotyczy tylko aplikacji. Wizytówki z ankietą, logowanie z ustawianiem
// hasła i płatność mają własne, stałe kolory. Panel właściciela ma kolory aplikacji, ale zawsze
// jasne, bo porównuje odczyt ze zdjęciem strony arkusza. Te same reguły ma skrypt w index.html.
const FIXED_LOOK =
  /^\/($|(wizytowka3?|ankieta|style|logowanie|rejestracja|platnosc|potwierdz-adres|nie-pamietam-hasla|nowe-haslo)(\/|$))/
const OWNER_PANEL = /^\/panel(\/|$)/
const fixedLook = computed(() => FIXED_LOOK.test(route.path))
const ownerPanel = computed(() => OWNER_PANEL.test(route.path))

watchEffect(() => {
  const root = document.documentElement
  if (fixedLook.value) {
    delete root.dataset.theme
    delete root.dataset.shade
  } else if (theme.value === 'light' || ownerPanel.value) {
    root.dataset.theme = 'light'
    delete root.dataset.shade
  } else {
    root.dataset.theme = 'dark'
    root.dataset.shade = darkShade.value
  }
  // Pasek przeglądarki na telefonie ma kolor tła strony.
  document
    .querySelector('meta[name="theme-color"]')
    ?.setAttribute('content', getComputedStyle(root).getPropertyValue('--ground').trim())
})

router.afterEach(checkViewportSoon)

onMounted(() => {
  document.addEventListener('focusout', checkViewportSoon)
  document.addEventListener('touchend', checkViewportSoon, { passive: true })
  refreshProfile().catch(() => {
    // Bez serwera zostaje motyw zapamiętany w przeglądarce.
  })
})
</script>

<template>
  <main v-if="failedPath" class="app-problem">
    <ServerProblem @retry="reload" />
  </main>
  <RouterView v-else />
</template>

<style scoped>
.app-problem {
  display: grid;
  align-content: center;
  min-height: 100svh;
  max-width: 30rem;
  margin-inline: auto;
  padding: var(--gutter);
}
</style>
