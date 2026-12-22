<script setup lang="ts">
import AppIcon from '@/components/AppIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import { EXAMS } from '@/config/exams'

// Wspólna rama krótkich ćwiczeń z E8: działania pisemne i tabliczka mnożenia.
defineProps<{ title: string; lead: string }>()

const exam = EXAMS.find((item) => item.id === 'e8')!
</script>

<template>
  <div class="drill">
    <header class="drill__top app-bar">
      <RouterLink class="drill__back" to="/e8">
        <AppIcon name="chevron-left" class="drill__chevron" />
        <StationMarker :shape="exam.solid" class="drill__marker" />
        <span>{{ exam.name }}</span>
      </RouterLink>
    </header>
    <main class="drill__main">
      <h1 class="drill__title">{{ title }}</h1>
      <p class="drill__lead">{{ lead }}</p>
      <slot />
    </main>
  </div>
</template>

<style scoped>
.drill {
  --marker-fill: var(--exam-e8);

  min-height: 100svh;
}

.drill__top {
  display: flex;
  align-items: center;
  height: var(--header-h);
  padding-inline: var(--gutter);
  border-bottom: 1px solid var(--hairline);
}

.drill__back {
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

.drill__back:hover {
  background: var(--hairline);
}

.drill__chevron {
  width: 1.25rem;
  height: 1.25rem;
}

.drill__marker {
  font-size: 1.1rem;
}

.drill__main {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 1rem;
  max-width: 48rem;
  margin-inline: auto;
  padding: clamp(1.25rem, 0.9rem + 2vw, 3rem) var(--gutter) 4rem;
}

.drill__title {
  font-size: clamp(2rem, 1.4rem + 2.4vw, 3.2rem);
  font-weight: 800;
  font-stretch: 76%;
  line-height: 0.95;
  text-transform: uppercase;
}

.drill__lead {
  color: var(--ink-soft);
}

.drill__main :deep(.drill__card) {
  display: grid;
  gap: 1rem;
  justify-items: start;
  padding: clamp(1.1rem, 0.9rem + 1.2vw, 2rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.drill__main :deep(.drill__task) {
  font-size: clamp(1.7rem, 1.2rem + 2.4vw, 2.8rem);
  font-weight: 750;
  font-variant-numeric: tabular-nums;
  line-height: 1.2;
}

.drill__main :deep(.drill__form) {
  display: flex;
  flex-wrap: wrap;
  align-items: end;
  gap: 0.75rem;
}

.drill__main :deep(.drill__form label) {
  display: grid;
  gap: 0.35rem;
  color: var(--ink-soft);
  font-size: 0.85rem;
  font-weight: 650;
}

.drill__main :deep(.drill__form input) {
  width: 11rem;
  min-height: 3.25rem;
  padding: 0 1rem;
  border: 2px solid var(--ink);
  border-radius: 0.8rem;
  background: var(--surface);
  color: var(--ink);
  font: inherit;
  font-size: 1.25rem;
  font-weight: 650;
}

.drill__main :deep(.drill__right) {
  color: var(--correct);
  font-weight: 700;
}

.drill__main :deep(.drill__wrong) {
  color: var(--danger);
  font-weight: 650;
}

.drill__main :deep(.drill__score) {
  color: var(--ink-soft);
  font-size: 0.9rem;
}
</style>
