<script setup lang="ts">
import TaskFigure from '@/components/figures/TaskFigure.vue'
import MathText from '@/components/task/MathText.vue'
import TheorySketch from '@/components/theory/TheorySketch.vue'
import type { NoteBlock } from '@/theory'

defineProps<{ block: NoteBlock }>()
</script>

<template>
  <p v-if="block.type === 'tekst'" class="theory-block__text">
    <MathText :text="block.text" />
  </p>

  <!-- Metoda jako odcinek linii metra: każdy krok to przystanek z numerem. -->
  <ol v-else-if="block.type === 'kroki'" class="theory-block__route">
    <li v-for="(step, index) in block.steps" :key="index">
      <b>{{ index + 1 }}</b>
      <p><MathText :text="step" /></p>
    </li>
  </ol>

  <ul v-else-if="block.type === 'lista'" class="theory-block__list">
    <li v-for="(item, index) in block.items" :key="index"><MathText :text="item" /></li>
  </ul>

  <div v-else-if="block.type === 'tabela'" class="theory-block__table-wrap">
    <table class="theory-block__table">
      <thead>
        <tr>
          <th v-for="(cell, index) in block.head" :key="index"><MathText :text="cell" /></th>
        </tr>
      </thead>
      <tbody>
        <tr v-for="(row, rowIndex) in block.rows" :key="rowIndex">
          <td v-for="(cell, index) in row" :key="index"><MathText :text="cell" /></td>
        </tr>
      </tbody>
    </table>
  </div>

  <div v-else-if="block.type === 'przyklad'" class="theory-block__example">
    <p class="theory-block__task"><MathText :text="block.task" /></p>
    <div class="theory-block__split">
      <ol class="theory-block__steps">
        <li v-for="(step, index) in block.steps" :key="index"><MathText :text="step" /></li>
      </ol>
      <TheorySketch v-if="block.sketch" :sketch="block.sketch" />
      <TaskFigure v-else-if="block.figure" class="theory-block__given" :figure="block.figure" />
    </div>
    <p>
      Odpowiedź: <span class="theory-block__answer"><MathText :text="block.answer" /></span>
    </p>
  </div>

  <figure v-else-if="block.type === 'rysunek'" class="theory-block__figure">
    <TaskFigure :figure="block.figure" />
    <figcaption v-if="block.caption"><MathText :text="block.caption" /></figcaption>
  </figure>

  <TheorySketch v-else-if="block.type === 'szkic'" :sketch="block" />
</template>

<style scoped>
.theory-block__route {
  display: grid;
  margin: 0;
  padding: 0;
  list-style: none;
}

.theory-block__route li {
  position: relative;
  display: grid;
  grid-template-columns: 2.4rem 1fr;
  gap: 0.8rem;
  padding-bottom: 1rem;
}

/* Odcinek linii od przystanku do następnego. */
.theory-block__route li::after {
  content: '';
  position: absolute;
  top: 1.4rem;
  bottom: -0.2rem;
  left: calc(1.2rem - 3px);
  width: 6px;
  background: var(--theory-line);
}

.theory-block__route li:last-child::after {
  display: none;
}

.theory-block__route b {
  position: relative;
  z-index: 1;
  display: grid;
  place-items: center;
  width: 2.4rem;
  height: 2.4rem;
  border: 3px solid var(--ink);
  border-radius: 50%;
  background: var(--surface);
  font-weight: 800;
}

.theory-block__route p {
  padding-top: 0.45rem;
}

@media (min-width: 1100px) {
  .theory-block__route {
    grid-template-columns: repeat(auto-fit, minmax(0, 1fr));
  }

  .theory-block__route li {
    grid-template-columns: 1fr;
    justify-items: center;
    padding: 0 0.4rem;
    text-align: center;
  }

  .theory-block__route li::after {
    top: calc(1.2rem - 3px);
    right: -50%;
    bottom: auto;
    left: 50%;
    width: auto;
    height: 6px;
  }

  .theory-block__route p {
    padding-top: 0;
    font-size: 0.92rem;
  }
}

.theory-block__list,
.theory-block__steps {
  display: grid;
  gap: 0.4rem;
  margin: 0;
  padding-left: 1.2rem;
}

.theory-block__table-wrap {
  overflow-x: auto;
}

.theory-block__table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.95rem;
}

.theory-block__table th {
  padding: 0.3rem 0.5rem;
  color: var(--ink-soft);
  font-size: 0.78rem;
  font-weight: 650;
  text-align: left;
}

.theory-block__table td {
  padding: 0.45rem 0.5rem;
  border-top: 1px solid var(--hairline);
  vertical-align: middle;
}

.theory-block__example {
  display: grid;
  gap: 0.9rem;
}

.theory-block__task {
  font-size: 1.1rem;
}

.theory-block__split {
  display: grid;
  gap: 1rem;
  align-items: start;
}

@media (min-width: 1100px) {
  .theory-block__split:has(> .theory-block__steps + *) {
    grid-template-columns: minmax(0, 1fr) 22rem;
  }
}

/* Na telefonie rysunek z treści zadania stoi od razu pod nią, a nie dopiero pod rozwiązaniem. */
@media screen and (max-width: 1099px) {
  .theory-block__given {
    order: -1;
  }
}

.theory-block__answer {
  display: inline-block;
  padding: 0.3rem 0.7rem;
  border-radius: 0.6rem;
  background: var(--theory-line-soft);
}

.theory-block__figure {
  margin: 0;
}

/* Rysunek obok kroków, żeby przykład zmieścił się na mniejszym kawałku kartki. */
@media print {
  .theory-block__route li {
    padding-bottom: 0.5rem;
  }

  .theory-block__split:has(> .theory-block__steps + *) {
    grid-template-columns: 1fr 15rem;
    align-items: center;
  }
}
</style>
