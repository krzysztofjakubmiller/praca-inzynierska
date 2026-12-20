<script setup lang="ts">
defineProps<{ exam: string }>()

const TABS = [
  { label: 'CKE', name: 'sheets' },
  { label: 'Sprawdzające', name: 'check-sheets' },
  { label: 'Rozwiązane', name: 'solved-sheets' },
]
</script>

<template>
  <nav class="tabs" aria-label="Arkusze">
    <RouterLink
      v-for="tab in TABS"
      :key="tab.name"
      :to="{ name: tab.name, params: { exam } }"
      class="tabs__tab"
      exact-active-class="tabs__tab--active"
    >
      {{ tab.label }}
    </RouterLink>
  </nav>
</template>

<style scoped>
.tabs {
  display: flex;
  border-bottom: 1px solid var(--hairline);
}

.tabs__tab {
  display: grid;
  place-items: center;
  min-height: 2.75rem;
  margin-bottom: -1px;
  padding-inline: clamp(0.6rem, 3vw, 1rem);
  border-bottom: 3px solid transparent;
  color: var(--ink-soft);
  font-weight: 650;
  text-decoration: none;
}

.tabs__tab:hover {
  color: var(--ink);
}

.tabs__tab--active {
  border-bottom-color: var(--ink);
  color: var(--ink);
}
</style>
