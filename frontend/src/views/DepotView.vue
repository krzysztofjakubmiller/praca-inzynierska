<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

// Skróty dla administratora: szybkie przejście do każdej strony, panelu i archiwum.
const PAGES: { label: string; to: RouteLocationRaw }[] = [
  { label: 'Wizytówka', to: { name: 'landing' } },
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
  <main class="depot">
    <h1>Zajezdnia</h1>
    <ul class="depot__list">
      <li v-for="page in PAGES" :key="page.label">
        <RouterLink :to="page.to">{{ page.label }}</RouterLink>
      </li>
    </ul>

    <section class="depot__admin">
      <h2>Administrator</h2>
      <ul class="depot__list">
        <li><RouterLink :to="{ name: 'panel' }">Panel właściciela</RouterLink></li>
        <li><RouterLink :to="{ name: 'panel-survey' }">Wyniki ankiety</RouterLink></li>
        <li><RouterLink :to="{ name: 'archive' }">Archiwum</RouterLink></li>
      </ul>
    </section>
  </main>
</template>

<style scoped>
.depot {
  display: grid;
  gap: 1.5rem;
  max-width: 40rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.depot h1 {
  font-size: 2rem;
  font-weight: 800;
}

.depot__admin {
  display: grid;
  gap: 0.75rem;
  margin-top: 1.5rem;
  padding-top: 1.5rem;
  border-top: 1px solid var(--hairline);
}

.depot__admin h2 {
  font-size: 1.35rem;
  font-weight: 750;
}

.depot__list {
  display: grid;
  gap: 0.75rem;
  font-size: 1.15rem;
  font-weight: 600;
}
</style>
