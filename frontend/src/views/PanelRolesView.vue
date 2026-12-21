<script setup lang="ts">
import { onMounted, ref } from 'vue'
import PanelTabs from '@/components/panel/PanelTabs.vue'
import { panelApi, type AccountRoles } from '@/panel/api'
import { useProblems } from '@/panel/format'
import '@/assets/panel.css'

const EMPTY: AccountRoles = { email: '', is_admin: false, is_tutor: false }

const { problems, run } = useProblems()
const accounts = ref<AccountRoles[]>([])
const added = ref({ ...EMPTY })

function load() {
  return run(async () => {
    accounts.value = await panelApi.roles()
  })
}

function save(roles: AccountRoles) {
  return run(async () => {
    await panelApi.saveRoles(roles)
    accounts.value = await panelApi.roles()
    added.value = { ...EMPTY }
  })
}

onMounted(load)
</script>

<template>
  <main class="panel">
    <PanelTabs />

    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <form class="panel__card" @submit.prevent="save(added)">
      <h2>Nadaj rolę</h2>
      <p>
        Konto musi już istnieć. Administrator otwiera panel, ankiety i archiwum, a korepetytor
        dostanie własny widok uczniów. Jedno konto może mieć obie role.
      </p>
      <label>
        Adres e-mail
        <input v-model="added.email" type="email" required />
      </label>
      <label class="roles__role">
        <input v-model="added.is_tutor" type="checkbox" />
        Korepetytor
      </label>
      <label class="roles__role">
        <input v-model="added.is_admin" type="checkbox" />
        Administrator
      </label>
      <button type="submit" class="button" :disabled="!added.is_admin && !added.is_tutor">
        Zapisz
      </button>
    </form>

    <section class="panel__card">
      <h2>Konta z rolami</h2>
      <p v-if="!accounts.length">
        Nikt nie ma jeszcze roli. Dopóki nie ma administratora, do panelu wystarcza hasło.
      </p>
      <div v-for="account in accounts" :key="account.email" class="roles__account">
        <strong>{{ account.label ?? account.email }}</strong>
        <label class="roles__role">
          <input
            type="checkbox"
            :checked="account.is_tutor"
            @change="save({ ...account, is_tutor: !account.is_tutor })"
          />
          Korepetytor
        </label>
        <label class="roles__role">
          <input
            type="checkbox"
            :checked="account.is_admin"
            @change="save({ ...account, is_admin: !account.is_admin })"
          />
          Administrator
        </label>
      </div>
    </section>
  </main>
</template>

<style scoped>
.roles__account {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem 1.5rem;
  align-items: center;
}

.panel .roles__role {
  display: flex;
  gap: 0.5rem;
  align-items: center;
}
</style>
