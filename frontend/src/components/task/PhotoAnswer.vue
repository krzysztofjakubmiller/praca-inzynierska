<script setup lang="ts">
import { ref } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import { readPhoto, type Photo } from '@/photo'

// Odpowiedź do zadania otwartego jako zdjęcie rozwiązania. Wysyła je ten sam przycisk, który
// wysyła wpisany wynik. proof: zdjęcie to jedyna odpowiedź, a nie druga możliwość. label:
// własny napis nad przyciskami tam, gdzie zdjęcie idzie od razu do Konduktora. chat: zamiast
// zdjęcia można też opisać rozwiązanie w rozmowie z Konduktorem.
defineProps<{ disabled?: boolean; proof?: boolean; label?: string; chat?: boolean }>()

const emit = defineEmits<{ write: [] }>()

const photo = defineModel<Photo | null>({ required: true })

const problem = ref('')

async function pick(event: Event) {
  const input = event.target as HTMLInputElement
  const file = input.files?.[0]
  // Bez tego ponowny wybór tego samego pliku nie wywołałby zdarzenia.
  input.value = ''
  if (!file) return
  problem.value = ''
  try {
    photo.value = await readPhoto(file)
  } catch {
    problem.value = 'Nie udało się wczytać zdjęcia. Zrób je jeszcze raz.'
  }
}
</script>

<template>
  <div v-if="photo" class="photo-answer">
    <p class="photo-answer__label">Twoja odpowiedź: zdjęcie rozwiązania</p>
    <img :src="photo.preview" alt="Zdjęcie rozwiązania" class="photo-answer__preview" />
    <template v-if="!disabled">
      <p class="photo-answer__hint">
        Konduktor oceni całe rozwiązanie według zasad CKE. Masz jedną próbę.
      </p>
      <button type="button" class="photo-answer__remove" @click="photo = null">Usuń zdjęcie</button>
    </template>
  </div>
  <div v-else-if="!disabled" class="photo-answer">
    <p class="photo-answer__label">
      {{
        label ??
        (proof
          ? 'Pokaż rozwiązanie Konduktorowi, a on je oceni'
          : 'Albo pokaż całe rozwiązanie Konduktorowi, a on je oceni')
      }}
    </p>
    <div class="photo-answer__sources">
      <!-- Przeglądarka nie pozwala ostylować pola pliku, więc klikana jest etykieta wokół niego. -->
      <label class="button button--quiet photo-answer__source">
        <input
          type="file"
          accept="image/*"
          capture="environment"
          class="photo-answer__file"
          @change="pick"
        />
        <AppIcon name="camera" />
        Zrób zdjęcie
      </label>
      <label class="button button--quiet photo-answer__source">
        <input type="file" accept="image/*" class="photo-answer__file" @change="pick" />
        <AppIcon name="image" />
        Z galerii
      </label>
      <button
        v-if="chat"
        type="button"
        class="button button--quiet photo-answer__source"
        @click="emit('write')"
      >
        <AppIcon name="pen" />
        Napisz na czacie
      </button>
    </div>
    <p class="photo-answer__hint">
      Zdjęcie oceni AI: pokaż samą kartkę, bez twarzy i nazwiska.
    </p>
    <p v-if="chat" class="photo-answer__hint">
      Na czacie piszesz własnymi słowami, jakie masz obliczenia i wynik. Gdy czegoś zabraknie,
      Konduktor dopyta przed oceną.
    </p>
    <p v-if="problem" class="photo-answer__problem" role="alert">{{ problem }}</p>
  </div>
</template>

<style scoped>
.photo-answer {
  display: grid;
  justify-items: start;
  gap: 0.6rem;
}

.photo-answer__label {
  font-weight: 650;
}

.photo-answer__hint {
  color: var(--ink-soft);
  font-size: 0.9375rem;
}

.photo-answer__preview {
  max-width: 100%;
  max-height: 18rem;
  border: 1px solid var(--hairline);
  border-radius: 0.75rem;
}

.photo-answer__sources {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.photo-answer__source {
  position: relative;
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
  cursor: pointer;
}

.photo-answer__source:has(.photo-answer__file:focus-visible) {
  outline: 2px solid var(--ink);
}

/* Pole zostaje w dokumencie, żeby działało z klawiatury i czytnika ekranu. */
.photo-answer__file {
  position: absolute;
  width: 1px;
  height: 1px;
  opacity: 0;
}

.photo-answer__remove {
  padding: 0;
  border: 0;
  background: none;
  color: inherit;
  font: inherit;
  text-decoration: underline;
  cursor: pointer;
}

.photo-answer__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
