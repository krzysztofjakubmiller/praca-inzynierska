<script setup lang="ts">
import { computed } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import MathText from '@/components/task/MathText.vue'

// Odpowiedź Konduktora: tekst z wzorami i linki do notatek zapisane jako
// [tytuł](notatka:temat/nazwa). Notatka otwiera się w nowej karcie, żeby zadanie i rozmowa
// zostały na swoim miejscu.
const props = defineProps<{ text: string }>()

const LINK = /\[([^\]$]+)\]\(notatka:([a-z0-9-]+)\/([a-z0-9-]+)\)/g
// Odpowiedź przychodzi kawałkami, więc link bywa przez chwilę urwany.
const UNFINISHED = /\[[^\]$]+\]\((n[^)]*)?$/

const pieces = computed(() => {
  const text = props.text.replace(UNFINISHED, '')
  const found = []
  let start = 0
  for (const match of text.matchAll(LINK)) {
    found.push({ text: text.slice(start, match.index), note: null })
    found.push({ text: match[1]!, note: { topic: match[2]!, note: match[3]! } })
    start = match.index + match[0].length
  }
  found.push({ text: text.slice(start), note: null })
  return found.filter((piece) => piece.text)
})
</script>

<template>
  <template v-for="(piece, index) in pieces" :key="index">
    <RouterLink
      v-if="piece.note"
      class="tutor-note"
      :to="{ name: 'theory-note', params: piece.note }"
      target="_blank"
    >
      Notatka: {{ piece.text }}
      <AppIcon name="chevron-right" class="tutor-note__arrow" />
    </RouterLink>
    <MathText v-else :text="piece.text" />
  </template>
</template>

<style scoped>
.tutor-note {
  display: inline-flex;
  align-items: center;
  gap: 0.25rem;
  margin: 0.2rem 0;
  padding: 0.35rem 0.5rem 0.35rem 0.85rem;
  border: 2px solid currentColor;
  border-radius: 999px;
  font-weight: 650;
  line-height: 1.25;
  text-decoration: none;
}

.tutor-note:hover {
  background: var(--hairline);
}

.tutor-note__arrow {
  flex: none;
  width: 1.1rem;
  height: 1.1rem;
}
</style>
