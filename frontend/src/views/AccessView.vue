<script setup lang="ts">
import { ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { tryPassword } from '@/access'
import AuthShell from '@/components/account/AuthShell.vue'

const route = useRoute()
const router = useRouter()

const password = ref('')
const checking = ref(false)
const problem = ref('')

async function enter() {
  checking.value = true
  problem.value = ''
  try {
    const refusal = await tryPassword(password.value)
    if (!refusal) {
      const next = route.query.dalej
      await router.replace(typeof next === 'string' && next.startsWith('/') ? next : '/panel')
      return
    }
    problem.value = refusal
  } catch {
    problem.value = 'Serwer nie odpowiada. Spróbuj za chwilę.'
  } finally {
    checking.value = false
  }
}
</script>

<template>
  <AuthShell>
    <h1 class="as-title auth__title">Panel</h1>
    <p>Wejście dla administratora, za osobnym hasłem.</p>
    <form class="auth__form" @submit.prevent="enter">
      <label>
        <span class="as-label">Hasło</span>
        <input v-model="password" type="password" autocomplete="current-password" required />
      </label>
      <button class="button as-cta" type="submit" :disabled="checking">Wejdź</button>
    </form>
    <p v-if="checking">Sprawdzam hasło.</p>
    <p v-if="problem" class="auth__problem" role="alert">{{ problem }}</p>
  </AuthShell>
</template>
