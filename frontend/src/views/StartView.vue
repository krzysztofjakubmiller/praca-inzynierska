<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

// Strona tymczasowa na czas budowy aplikacji: szybkie przejście do każdej strony. Stare strony
// są w archiwum, za hasłem panelu.
const PAGES: { label: string; to: RouteLocationRaw }[] = [
  { label: 'Matura podstawowa (mapa tematów)', to: { name: 'basic-matura' } },
  { label: 'Matura rozszerzona (mapa tematów)', to: { name: 'extended-matura' } },
  { label: 'Egzamin ósmoklasisty (mapa tematów)', to: { name: 'e8-exam' } },
  {
    label: 'Analiza arkuszy (statystyki tematów)',
    to: { name: 'analysis', params: { exam: 'matura-podstawowa' } },
  },
  { label: 'Logowanie', to: { name: 'login' } },
  { label: 'Rejestracja', to: { name: 'register' } },
  { label: 'Konto', to: { name: 'account' } },
]
</script>

<template>
  <main class="start">
    <h1>Strony</h1>
    <ul class="start__list">
      <li v-for="page in PAGES" :key="page.label">
        <RouterLink :to="page.to">{{ page.label }}</RouterLink>
      </li>
    </ul>

    <section class="start__admin">
      <p>Dostęp tylko po wpisaniu hasła administratora:</p>
      <ul class="start__list">
        <li><RouterLink :to="{ name: 'panel' }">Panel właściciela</RouterLink></li>
        <li><RouterLink :to="{ name: 'archive' }">Archiwum</RouterLink></li>
      </ul>
    </section>
  </main>
</template>

<style scoped>
.start {
  display: grid;
  gap: 1.5rem;
  max-width: 40rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.start h1 {
  font-size: 2rem;
  font-weight: 800;
}

.start__admin {
  display: grid;
  gap: 0.75rem;
  margin-top: 1.5rem;
  padding-top: 1.5rem;
  border-top: 1px solid var(--hairline);
}

.start__admin p {
  color: var(--ink-soft);
}

.start__list {
  display: grid;
  gap: 0.75rem;
  font-size: 1.15rem;
  font-weight: 600;
}
</style>
