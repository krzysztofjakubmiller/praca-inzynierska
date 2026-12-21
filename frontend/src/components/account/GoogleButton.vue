<script setup lang="ts">
import { onMounted, ref, useTemplateRef } from 'vue'
import { GOOGLE_CLIENT_ID, loadGoogleScript } from '@/google'

const emit = defineEmits<{ credential: [credential: string] }>()

const container = useTemplateRef('container')
const unavailable = ref(false)

onMounted(async () => {
  try {
    await loadGoogleScript()
  } catch {
    unavailable.value = true
    return
  }
  // Użytkownik mógł przejść na inną stronę, zanim skrypt się wczytał.
  if (!container.value) return
  const google = window.google!.accounts.id
  google.initialize({
    client_id: GOOGLE_CLIENT_ID,
    callback: (response) => emit('credential', response.credential),
    // Aplikacja zainstalowana na telefonie nie otwiera okienka Google, więc wybór konta pokazuje
    // sam Chrome (FedCM). Przeglądarka bez FedCM dostaje zwykłe okienko.
    use_fedcm_for_button: true,
  })
  google.renderButton(container.value, {
    size: 'large',
    text: 'continue_with',
    locale: 'pl',
    // Szerokość formularza; więcej niż 400 px Google nie przyjmuje.
    width: String(Math.min(container.value.clientWidth, 400)),
  })
})
</script>

<template>
  <!-- Google nie pozwala zmienić wyglądu swojego przycisku ani zalogować bez niego. Widać więc
       nasz, a kliknięcie trafia w przezroczysty przycisk Google, który leży na nim. -->
  <div v-if="!unavailable" class="google-button">
    <span class="button google-button__face" aria-hidden="true">
      <svg viewBox="0 0 24 24" width="20" height="20">
        <path
          fill="#4285f4"
          d="M23.5 12.3c0-.8-.1-1.6-.2-2.3H12v4.5h6.5a5.5 5.5 0 0 1-2.4 3.6v3h3.9c2.2-2.1 3.5-5.2 3.5-8.8Z"
        />
        <path
          fill="#34a853"
          d="M12 24c3.2 0 6-1.1 8-2.9l-3.9-3c-1.1.7-2.5 1.2-4.1 1.2-3.1 0-5.8-2.1-6.7-5H1.2v3.1A12 12 0 0 0 12 24Z"
        />
        <path fill="#fbbc05" d="M5.3 14.3a7.2 7.2 0 0 1 0-4.6V6.6H1.2a12 12 0 0 0 0 10.8l4.1-3.1Z" />
        <path
          fill="#ea4335"
          d="M12 4.7c1.8 0 3.3.6 4.6 1.8l3.4-3.4A12 12 0 0 0 1.2 6.6l4.1 3.1c.9-2.9 3.6-5 6.7-5Z"
        />
      </svg>
      Kontynuuj przez Google
    </span>
    <div ref="container" class="google-button__slot" />
  </div>
  <p v-else class="google-button__problem">Nie udało się wczytać logowania przez Google.</p>
</template>

<style scoped>
.google-button {
  position: relative;
  overflow: hidden;
  border-radius: 999px;
}

.google-button__face {
  width: 100%;
  border-color: var(--ink);
  background: var(--surface);
  color: var(--ink);
}

.google-button:hover .google-button__face {
  background: var(--ink);
  color: var(--ground);
}

.google-button:focus-within {
  outline: 3px solid var(--ink);
  outline-offset: 3px;
}

/* Przycisk Google ma najwyżej 400 na 40 px, więc jest powiększony, żeby przykrył cały nasz. */
.google-button__slot {
  position: absolute;
  inset: 0;
  display: grid;
  justify-items: center;
  align-items: start;
  scale: 1.3;
  transform-origin: top;
  opacity: 0;
}

.google-button__problem {
  color: var(--ink-soft);
}
</style>
