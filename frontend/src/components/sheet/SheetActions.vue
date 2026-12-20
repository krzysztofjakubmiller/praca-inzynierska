<script setup lang="ts">
import type { SheetSummary } from '@/sheets'

// Przyciski jednego arkusza na liście: te same przy arkuszu CKE i przy jego wariancie, a wariant
// da się jeszcze nazwać i usunąć.
defineProps<{ exam: string; sheet: SheetSummary; started: boolean; busy: boolean }>()
const emit = defineEmits<{ restart: []; rename: []; remove: [] }>()
</script>

<template>
  <div class="actions">
    <RouterLink
      class="button"
      :class="{ 'button--quiet': sheet.last && !started }"
      :to="{ name: 'sheet', params: { exam, sheetKey: sheet.key } }"
    >
      {{ started ? 'Dokończ' : 'Rozwiąż' }}
    </RouterLink>
    <button v-if="started" type="button" class="actions__link" @click="emit('restart')">
      Zacznij od nowa
    </button>
    <RouterLink
      class="actions__link"
      :to="{ name: 'sheet-print', params: { exam, sheetKey: sheet.key } }"
    >
      Drukuj
    </RouterLink>
    <template v-if="sheet.variant_number">
      <button type="button" class="actions__link" :disabled="busy" @click="emit('rename')">
        Zmień nazwę
      </button>
      <button type="button" class="actions__link" :disabled="busy" @click="emit('remove')">
        Usuń
      </button>
    </template>
  </div>
</template>

<style scoped>
.actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

.actions__link {
  display: inline-flex;
  align-items: center;
  min-height: 2.75rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--ink-soft);
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}
</style>
