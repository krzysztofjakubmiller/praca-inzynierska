<script setup lang="ts">
import { useId } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import MathText from '@/components/task/MathText.vue'

// Zadanie z notatki zwinięte do tytułu. Które są otwarte, wie strona, bo może ich być najwyżej kilka.
defineProps<{ title: string; open: boolean; done?: boolean }>()

// Z tytułem, żeby strona utrzymała go w tym samym miejscu ekranu.
const emit = defineEmits<{ toggle: [title: HTMLElement] }>()

const bodyId = useId()
</script>

<template>
  <article class="theory-pair">
    <h3>
      <button
        type="button"
        :aria-expanded="open"
        :aria-controls="bodyId"
        @click="emit('toggle', $event.currentTarget as HTMLElement)"
      >
        <span class="theory-pair__dot" :class="{ 'theory-pair__dot--done': done }" />
        <MathText :text="title" />
        <AppIcon name="chevron-right" class="theory-pair__chevron" />
      </button>
    </h3>
    <div v-show="open" :id="bodyId" class="theory-pair__body">
      <slot />
    </div>
  </article>
</template>

<style scoped>
.theory-pair {
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.theory-pair h3 {
  font-size: 1.1rem;
  font-weight: 700;
}

.theory-pair button {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  min-height: 3.25rem;
  padding: 0.6rem var(--theory-pad);
  border: 0;
  border-radius: inherit;
  background: none;
  color: inherit;
  font: inherit;
  text-align: left;
  cursor: pointer;
}

.theory-pair__dot {
  flex: none;
  width: 1.1rem;
  height: 1.1rem;
  border: 3px solid var(--theory-line);
  border-radius: 50%;
  background: var(--surface);
}

.theory-pair__dot--done {
  background: var(--theory-line);
}

.theory-pair__chevron {
  flex: none;
  width: 1.25rem;
  height: 1.25rem;
  margin-left: auto;
}

[aria-expanded='true'] > .theory-pair__chevron {
  transform: rotate(90deg);
}

.theory-pair__body {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.9rem;
  padding: 0.25rem var(--theory-pad) var(--theory-pad);
}

@media print {
  /* Na kartce wszystkie zadania są rozwinięte. */
  .theory-pair__body {
    display: grid !important;
    padding: 0;
  }

  .theory-pair {
    box-shadow: none;
  }

  .theory-pair button {
    min-height: 0;
    padding: 0.4rem 0;
  }

  .theory-pair h3 {
    break-after: avoid;
  }

  .theory-pair__chevron {
    display: none;
  }
}
</style>
