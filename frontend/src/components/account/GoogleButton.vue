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
    shape: 'pill',
    theme: 'outline',
    text: 'continue_with',
    locale: 'pl',
    // Szerokość formularza; więcej niż 400 px Google nie przyjmuje.
    width: String(Math.min(container.value.clientWidth, 400)),
  })
})
</script>

<template>
  <!-- Google przyjmuje kliknięcie tylko w swój widoczny przycisk. Przezroczysty przycisk Google
       nałożony na nasz bywał ignorowany, więc widać przycisk Google w wersji pasującej do formularza. -->
  <div v-if="!unavailable" ref="container" class="google-button" />
  <p v-else class="google-button__problem">Nie udało się wczytać logowania przez Google.</p>
</template>

<style scoped>
.google-button {
  display: grid;
  justify-items: center;
  min-height: 44px;
  /* Ramka Google jest jasna. Przy ciemnym motywie strony Chrome zamalowałby jej tło na biało. */
  color-scheme: light;
}

.google-button__problem {
  color: var(--ink-soft);
}
</style>
