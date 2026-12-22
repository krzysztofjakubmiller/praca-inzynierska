<script setup lang="ts">
import { ref } from 'vue'
import { aiProblem, rereadPhoto, type Graded } from '@/practice'

// Szybszy model czasem źle odczytuje pismo. Na prośbę ucznia to samo zdjęcie czyta i ocenia jeszcze
// raz mocniejszy, raz na zdjęcie.
const props = defineProps<{ taskId: number; solutionId: number }>()

const emit = defineEmits<{ graded: [result: Graded] }>()

const busy = ref(false)
const problem = ref('')

async function reread() {
  busy.value = true
  problem.value = ''
  try {
    emit('graded', await rereadPhoto(props.taskId, props.solutionId))
  } catch (error) {
    problem.value = aiProblem(error, 'Nie udało się połączyć z serwerem. Spróbuj jeszcze raz.').text
  } finally {
    busy.value = false
  }
}
</script>

<template>
  <div class="photo-reread">
    <p class="photo-reread__hint">
      Konduktor źle odczytał twoje pismo? Może przeczytać to samo zdjęcie jeszcze raz, dokładniej.
      Punktów przez to nie stracisz.
    </p>
    <button type="button" class="button button--quiet" :disabled="busy" @click="reread">
      {{ busy ? 'Czytam jeszcze raz' : 'Przeczytaj zdjęcie dokładniej' }}
    </button>
    <p v-if="problem" class="photo-reread__problem" role="alert">{{ problem }}</p>
  </div>
</template>

<style scoped>
.photo-reread {
  display: grid;
  justify-items: start;
  gap: 0.6rem;
}

.photo-reread__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.photo-reread__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
