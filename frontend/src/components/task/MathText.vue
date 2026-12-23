<script setup lang="ts">
import { computed } from 'vue'
import katex from 'katex'
import 'katex/dist/katex.min.css'
import { breakableLists, fullSizeFractions, mathTable, splitMath } from '@/panel/math'

const props = defineProps<{ text: string }>()

// CKE od formuły 2023 zapisuje przedziały domknięte jako [ ], a w starszych arkuszach jest ⟨ ⟩.
// Uczeń ma widzieć wszędzie jeden zapis.
const MACROS = { '\\langle': '[', '\\rangle': ']' }

// Błędny LaTeX nie przerywa strony: KaTeX pokazuje go na czerwono, co ułatwia kontrolę.
const pieces = computed(() =>
  splitMath(props.text).map((piece) => {
    if (piece.kind === 'text') return { text: piece.text, html: null, table: null }
    const table = piece.display ? mathTable(piece.tex) : null
    if (table) return { text: null, html: null, table }
    const html = katex.renderToString(breakableLists(fullSizeFractions(piece.tex)), {
      displayMode: piece.display,
      throwOnError: false,
      macros: MACROS,
    })
    return { text: null, html, table: null }
  }),
)
</script>

<template>
  <span class="math-text">
    <template v-for="(piece, index) in pieces" :key="index">
      <!-- eslint-disable-next-line vue/no-v-html -- HTML pochodzi z KaTeX, nie od użytkownika -->
      <span v-if="piece.html" v-html="piece.html" />
      <span v-else-if="piece.table" class="math-text__frame">
        <table class="math-text__table" :class="{ 'math-text__table--words': piece.table.words }">
          <caption v-if="piece.table.caption">
            {{
              piece.table.caption
            }}
          </caption>
          <tbody>
            <tr
              v-for="(row, rowIndex) in piece.table.rows"
              :key="rowIndex"
              :class="{ 'math-text__row--joined': !row.rule }"
            >
              <td
                v-for="(cell, column) in row.cells"
                :key="column"
                :class="{ 'math-text__cell--left': piece.table.align[column] === 'l' }"
              >
                <MathText :text="cell" />
              </td>
            </tr>
          </tbody>
        </table>
      </span>
      <span v-else class="math-text__plain">{{ piece.text }}</span>
    </template>
  </span>
</template>

<style scoped>
/* Za szeroki ułamek w zdaniu przewija się razem z tekstem, zamiast wychodzić poza kartę. Działa,
   gdy tekst stoi w siatce jako osobny blok; w środku akapitu overflow nic nie zmienia. Zapas
   i ujemny margines chronią przed przycięciem indeksów i kursywy na brzegu. */
@media screen {
  .math-text {
    overflow-x: auto;
    overflow-y: hidden;
    margin: -0.5rem -0.15rem;
    padding: 0.5rem 0.15rem;
  }
}

.math-text__plain {
  white-space: pre-line;
}

/* Ułamek w zdaniu nie dotyka wiersza powyżej i poniżej. */
.math-text :deep(.katex-base:has(.mfrac)) {
  margin-block: 0.15em;
}

/* KaTeX nie łamie wzorów w osobnej linii, więc szeroki wzór przewija się w bok. */
.math-text :deep(.katex-display) {
  overflow-x: auto;
  overflow-y: hidden;
  /* Cyfry wystają ponad ramkę wzoru i bez zapasu były przycięte. */
  padding-block: 0.4rem;
}

@media (max-width: 40rem) {
  .math-text :deep(.katex-display) {
    font-size: 0.9em;
  }
}

.math-text__frame {
  display: block;
  overflow-x: auto;
  margin-block: 1rem;
}

.math-text__table {
  margin-inline: auto;
  border-collapse: collapse;
  font-size: 0.95em;
  font-weight: 600;
  line-height: 1.3;
}

.math-text__table caption {
  padding-bottom: 0.4rem;
  font-weight: 700;
}

.math-text__table td {
  padding: 0.65em 0.9em;
  border: 1px solid currentColor;
  text-align: center;
}

@media (max-width: 40rem) {
  .math-text__table td {
    padding-inline: 0.5em;
  }

  /* Najdłuższe słowo wyznacza szerokość kolumny, więc napisy są mniejsze niż liczby. */
  .math-text__table--words {
    font-size: min(0.8em, 3.7vw);
    hyphens: auto;
  }

  .math-text__table--words td {
    padding-inline: 0.35em;
  }

  .math-text__table--words:has(td:nth-child(5)) {
    font-size: min(0.8em, 3.4vw);
  }

  .math-text__table--words:has(td:nth-child(5)) td {
    padding-inline: 0.2em;
  }
}

.math-text__table .math-text__cell--left {
  text-align: left;
}

.math-text__table .math-text__row--joined td {
  border-top: 0;
}

.math-text__table tr:has(+ .math-text__row--joined) td {
  border-bottom: 0;
}
</style>
