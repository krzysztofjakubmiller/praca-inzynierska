<script setup lang="ts">
import { onMounted, ref } from 'vue'
import { WEEKDAYS } from '@/homework'
import { weeklyApi, type WeeklySettings } from '@/weekly'

const settings = ref<WeeklySettings | null>(null)
const address = ref('')
const problem = ref('')
const saved = ref(false)
const sending = ref(false)

async function attempt(action: () => Promise<WeeklySettings>) {
  sending.value = true
  problem.value = ''
  saved.value = false
  try {
    settings.value = await action()
    return true
  } catch (error) {
    problem.value = (error as Error).message
    return false
  } finally {
    sending.value = false
  }
}

onMounted(() => attempt(weeklyApi.settings))

async function save(changes: Partial<WeeklySettings>) {
  const { enabled, weekday } = { ...settings.value!, ...changes }
  saved.value = await attempt(() => weeklyApi.save(enabled, weekday))
}

async function changeEmail(email: string) {
  if (await attempt(() => weeklyApi.changeEmail(email))) address.value = ''
}
</script>

<template>
  <div class="weekly-mail">
    <p class="weekly-mail__hint">
      Raz w tygodniu przychodzi mail z krótkim opisem nauki: dni, zadania, arkusze, prace domowe i
      tematy do powtórzenia. Bez rozmów z Konduktorem i bez zdjęć. Możesz go wysyłać rodzicowi.
    </p>
    <template v-if="settings">
      <p v-if="!settings.running" class="weekly-mail__soon">
        Wysyłka jeszcze nie ruszyła. Ustawienia możesz wybrać już teraz.
      </p>
      <label class="weekly-mail__switch">
        <input
          type="checkbox"
          :checked="settings.enabled"
          :disabled="sending"
          @change="save({ enabled: !settings.enabled })"
        />
        Wysyłaj podsumowanie
      </label>

      <template v-if="settings.enabled">
        <label class="weekly-mail__field">
          Dzień
          <select
            :value="settings.weekday"
            :disabled="sending"
            @change="save({ weekday: Number(($event.target as HTMLSelectElement).value) })"
          >
            <option v-for="(name, index) in WEEKDAYS" :key="name" :value="index">{{ name }}</option>
          </select>
        </label>

        <p>
          Przychodzi na: <strong>{{ settings.email }}</strong>
        </p>
        <p v-if="settings.new_email" class="weekly-mail__hint" role="status">
          Na adres {{ settings.new_email }} wysłaliśmy link. Zmiana zadziała, gdy ktoś go tam
          potwierdzi.
        </p>
        <form class="weekly-mail__field" @submit.prevent="changeEmail(address)">
          <label for="weekly-address">Inny adres, na przykład rodzica</label>
          <input
            id="weekly-address"
            v-model="address"
            type="email"
            required
            autocomplete="off"
            :disabled="sending"
          />
          <button class="button button--quiet" type="submit" :disabled="sending">
            Wyślij link do potwierdzenia
          </button>
        </form>
        <button
          v-if="!settings.own_address"
          class="button button--quiet"
          type="button"
          :disabled="sending"
          @click="changeEmail(settings.account_email)"
        >
          Wróć do adresu konta
        </button>
      </template>
    </template>
    <p v-if="saved" class="weekly-mail__saved" role="status">Zapisano</p>
    <p v-if="problem" class="weekly-mail__problem" role="alert">{{ problem }}</p>
  </div>
</template>

<style scoped>
.weekly-mail {
  display: grid;
  gap: 1rem;
  justify-items: start;
  overflow-wrap: anywhere;
}

.weekly-mail__hint {
  max-width: 48ch;
  color: var(--ink-soft);
  font-size: 0.875rem;
  line-height: 1.4;
}

.weekly-mail__soon {
  font-weight: 650;
}

.weekly-mail__switch {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  min-height: 2.75rem;
  font-weight: 650;
}

.weekly-mail__switch input {
  width: 1.4rem;
  height: 1.4rem;
  accent-color: var(--ink);
}

.weekly-mail__field {
  display: grid;
  gap: 0.4rem;
  justify-items: start;
  width: min(100%, 22rem);
  font-weight: 650;
}

.weekly-mail__field select,
.weekly-mail__field input {
  width: 100%;
  min-height: 2.75rem;
  padding: 0 0.75rem;
  border: 2px solid var(--ink);
  border-radius: 0.6rem;
  background: var(--ground);
  color: var(--ink);
  font: inherit;
  font-weight: 400;
}

.weekly-mail__saved {
  font-weight: 650;
}

.weekly-mail__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
