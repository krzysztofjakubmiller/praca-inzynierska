<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { profile } from '@/profile'
import { tutorApi } from '@/tutor'

// Połączenie konta ucznia z korepetytorem: kod od korepetytora albo odłączenie.
const tutor = ref<string | null>(null)
const code = ref('')
const problem = ref('')
const sending = ref(false)

async function attempt(action: () => Promise<void>) {
  sending.value = true
  problem.value = ''
  try {
    await action()
  } catch (error) {
    problem.value = (error as Error).message
  } finally {
    sending.value = false
  }
}

onMounted(() =>
  attempt(async () => {
    tutor.value = (await tutorApi.myTutor()).tutor
  }),
)

function link() {
  return attempt(async () => {
    tutor.value = (await tutorApi.link(code.value)).tutor
    code.value = ''
    if (profile.value) profile.value.has_tutor = true
  })
}

function unlink() {
  return attempt(async () => {
    await tutorApi.unlink()
    tutor.value = null
    if (profile.value) profile.value.has_tutor = false
  })
}
</script>

<template>
  <div class="tutor-link">
    <template v-if="tutor">
      <p>
        Twój korepetytor: <strong>{{ tutor }}</strong>
      </p>
      <p class="tutor-link__hint">
        Widzi Twój postęp, rozwiązane arkusze i notatki z rozmów z Konduktorem. Po odłączeniu traci
        do nich dostęp, a nowy kod połączy Cię z innym korepetytorem.
      </p>
      <button class="button button--quiet" type="button" :disabled="sending" @click="unlink">
        Odłącz
      </button>
    </template>
    <form v-else class="tutor-link__form" @submit.prevent="link">
      <label class="tutor-link__label" for="tutor-code">Kod od korepetytora</label>
      <p class="tutor-link__hint">Kod działa raz i przez 24 godziny od wygenerowania.</p>
      <div class="tutor-link__row">
        <input
          id="tutor-code"
          v-model="code"
          class="tutor-link__input"
          autocomplete="off"
          autocapitalize="characters"
          required
        />
        <button class="button" type="submit" :disabled="sending">Połącz</button>
      </div>
    </form>
    <p v-if="problem" class="tutor-link__problem" role="alert">{{ problem }}</p>
  </div>
</template>

<style scoped>
.tutor-link,
.tutor-link__form {
  display: grid;
  justify-items: start;
  gap: 0.6rem;
}

.tutor-link__label {
  font-size: 0.9375rem;
  font-weight: 650;
}

.tutor-link__hint {
  color: var(--ink-soft);
}

.tutor-link__row {
  display: flex;
  flex-wrap: wrap;
  gap: 0.6rem;
}

.tutor-link__input {
  width: 9rem;
  padding: 0.5rem 0.75rem;
  border: 2px solid var(--ink);
  border-radius: 0.6rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  letter-spacing: 0.12em;
  text-transform: uppercase;
}

.tutor-link__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
