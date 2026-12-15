<script setup lang="ts">
import type { RouteLocationRaw } from 'vue-router'

// Stare strony z listy na stronie głównej. Same strony działają dalej pod swoimi adresami,
// bo testerzy ankiety mają do nich bezpośrednie linki.
const PAGES: { label: string; to: RouteLocationRaw }[] = [
  { label: 'Wizytówka', to: { name: 'landing' } },
  { label: 'Ankieta wizytówek', to: { name: 'survey' } },
  { label: 'Style stron: wizytówka i jej podstrony', to: { name: 'styles' } },
  { label: 'Wizytówka 3.0: nowe strony, mapy i bilety', to: { name: 'variants-3' } },
  { label: 'Wkrótce', to: { name: 'coming-soon' } },
  { label: 'Strona 404', to: '/nie-ma-takiej-strony' },
]
</script>

<template>
  <main class="archive">
    <RouterLink :to="{ name: 'home' }">Strony</RouterLink>
    <h1>Archiwum</h1>
    <ul class="archive__list">
      <li v-for="page in PAGES" :key="page.label">
        <RouterLink :to="page.to">{{ page.label }}</RouterLink>
      </li>
    </ul>
  </main>
</template>

<style scoped>
.archive {
  display: grid;
  gap: 1.5rem;
  max-width: 40rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.archive h1 {
  font-size: 2rem;
  font-weight: 800;
}

.archive__list {
  display: grid;
  gap: 0.75rem;
  font-size: 1.15rem;
  font-weight: 600;
}
</style>
