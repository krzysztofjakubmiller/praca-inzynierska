<script setup lang="ts">
import type { Account } from '@/account'
import AccountTicket from '@/components/account/AccountTicket.vue'
import { myExams } from '@/profile'
import { annualTicketEnd } from '@/utils/tickets'

defineProps<{ account: Account }>()

const validUntil = new Intl.DateTimeFormat('pl-PL', {
  day: 'numeric',
  month: 'long',
  year: 'numeric',
}).format(annualTicketEnd(new Date()))

const FACTS = [
  { name: 'Ważny do', value: validUntil },
  { name: 'Cena', value: 'bezpłatnie' },
]
</script>

<template>
  <div class="payments">
    <AccountTicket
      v-for="exam in myExams"
      :key="exam.id"
      :exam="exam"
      :facts="FACTS"
      :email="account.email"
    />
    <section class="payments__change" aria-labelledby="payments-change">
      <h2 id="payments-change" class="payments__heading">Zmiana egzaminu</h2>
      <p>
        Możesz mieć bilet na jedną albo obie matury, albo na egzamin ósmoklasisty. Po zmianie twój
        postęp zostaje zapisany.
      </p>
      <p class="payments__note">Aplikacja jest na razie bezpłatna.</p>
      <RouterLink class="button button--quiet payments__button" :to="{ name: 'payment' }">
        Zmień egzaminy
      </RouterLink>
    </section>
  </div>
</template>

<style scoped>
.payments {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 20rem), 24rem));
  gap: 1rem;
  align-items: start;
}

.payments__change {
  display: grid;
  gap: 0.75rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.payments__heading {
  font-size: 1.25rem;
  font-weight: 750;
}

.payments__note {
  color: var(--ink-soft);
  font-size: 0.875rem;
}

.payments__button {
  justify-self: start;
}
</style>
