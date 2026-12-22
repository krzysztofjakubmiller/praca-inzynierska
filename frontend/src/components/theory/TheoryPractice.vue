<script setup lang="ts">
import MathText from '@/components/task/MathText.vue'
import TheoryBlock from '@/components/theory/TheoryBlock.vue'
import type { Practice } from '@/theory'

// Para ze zbioru ćwiczeń: rozwiązany przykład i podpunkty do samodzielnej pracy w zeszycie.
defineProps<{ practice: Practice; number: number }>()
</script>

<template>
  <div class="theory-practice">
    <h3>{{ number }}. {{ practice.title }}</h3>
    <div class="theory-practice__example">
      <h4>Przykład {{ number }}</h4>
      <TheoryBlock :block="{ type: 'przyklad', ...practice.example }" />
    </div>
    <div class="theory-practice__exercise">
      <h4>Ćwiczenie {{ number }}</h4>
      <p><MathText :text="practice.task" /></p>
      <ol type="a">
        <li v-for="(item, index) in practice.items" :key="index">
          <MathText :text="item.content" />
          <details>
            <summary>Rozwiązanie</summary>
            <MathText :text="item.solution" />
          </details>
        </li>
      </ol>
    </div>
  </div>
</template>

<style scoped>
.theory-practice {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.9rem;
  padding-top: 1.2rem;
  border-top: 1px solid var(--hairline);
}

.theory-practice h3 {
  font-size: 1.15rem;
  font-weight: 750;
}

.theory-practice h4 {
  margin: 0;
  font-weight: 700;
}

.theory-practice__example,
.theory-practice__exercise {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  gap: 0.7rem;
}

.theory-practice__example {
  padding: var(--theory-pad);
  border-left: 5px solid var(--theory-line);
  border-radius: var(--radius-small);
  background: var(--theory-line-soft);
}

.theory-practice ol {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(min(100%, 14rem), 1fr));
  gap: 0.9rem 2.2rem;
  margin: 0;
  padding-left: 1.6rem;
}

.theory-practice li::marker {
  font-weight: 700;
}

/* Rozwiązanie bywa dłuższe niż kolumna podpunktu. */
.theory-practice li:has(details[open]) {
  grid-column: 1 / -1;
}

.theory-practice summary {
  width: fit-content;
  padding-block: 0.3rem;
  color: var(--ink-soft);
  font-size: 0.85rem;
  font-weight: 650;
  cursor: pointer;
}

@media print {
  .theory-practice {
    gap: 0.6rem;
    padding-top: 0.8rem;
  }

  .theory-practice h3 {
    break-after: avoid;
  }

  .theory-practice__example,
  .theory-practice__exercise {
    break-inside: avoid;
  }

  .theory-practice__example {
    padding: 0.6rem 0.9rem;
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }

  .theory-practice ol {
    grid-template-columns: repeat(3, 1fr);
    gap: 0.6rem 1.6rem;
  }

  .theory-practice li:has(details[open]) {
    grid-column: auto;
  }

  .theory-practice details {
    display: none;
  }
}
</style>
