<script setup lang="ts">
import { ref } from 'vue'
import { useRoute } from 'vue-router'
import { PRODUCT_NAME } from '@/config/product'
import { weeklyApi } from '@/weekly'

const route = useRoute()
const email = ref('')
const problem = ref('')

async function confirm() {
  problem.value = ''
  try {
    email.value = (await weeklyApi.confirm(String(route.query.klucz ?? ''))).email
  } catch (error) {
    problem.value = (error as Error).message
  }
}
</script>

<template>
  <main class="confirm">
    <p class="confirm__brand">{{ PRODUCT_NAME }}</p>
    <h1 class="confirm__title">Podsumowanie nauki co tydzień</h1>
    <p v-if="email" role="status">
      Gotowe. Podsumowania będą przychodzić na adres <strong>{{ email }}</strong
      >.
    </p>
    <template v-else>
      <p>
        Raz w tygodniu dostaniesz krótki mail o tym, jak idzie nauka matematyki. W każdym jest link
        do wyłączenia.
      </p>
      <button class="button" type="button" @click="confirm">Tak, chcę je dostawać</button>
    </template>
    <p v-if="problem" class="confirm__problem" role="alert">{{ problem }}</p>
  </main>
</template>

<style scoped>
.confirm {
  display: grid;
  gap: 1.25rem;
  justify-items: start;
  max-width: 34rem;
  margin-inline: auto;
  padding: var(--gutter);
}

.confirm__brand {
  font-weight: 750;
}

.confirm__title {
  font-size: clamp(2.25rem, 1.8rem + 2vw, 3rem);
  font-weight: 800;
  font-stretch: 75%;
  line-height: 1;
}

.confirm__problem {
  color: var(--danger);
  font-weight: 600;
}
</style>
