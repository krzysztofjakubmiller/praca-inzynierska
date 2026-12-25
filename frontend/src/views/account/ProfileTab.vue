<script setup lang="ts">
import { computed, inject, ref } from 'vue'
import { useRouter } from 'vue-router'
import { accountLabel, changeName, logOut, type Account } from '@/account'
import AccountSecurity from '@/components/account/AccountSecurity.vue'
import NoDataYet from '@/components/profile/NoDataYet.vue'
import ServerProblem from '@/components/ServerProblem.vue'
import ForecastRange from '@/components/stats/ForecastRange.vue'
import LineProgress from '@/components/stats/LineProgress.vue'
import StatCard from '@/components/stats/StatCard.vue'
import WeekNumbers from '@/components/stats/WeekNumbers.vue'
import { accountExamId } from '@/lastExam'
import { profile } from '@/profile'
import { ACCOUNT_STATS } from '@/stats/stats'

const props = defineProps<{ account: Account }>()

const router = useRouter()
const problem = ref('')
const name = ref(props.account.name ?? '')
const savedName = ref(props.account.name)
const nameSaved = ref(false)

async function saveName() {
  try {
    savedName.value = await changeName(name.value)
    name.value = savedName.value ?? ''
    nameSaved.value = true
  } catch {
    problem.value = 'Serwer nie odpowiada. Spróbuj za chwilę.'
  }
}

// Dni do egzaminu są w polu na górze konta, które pobiera też statystyki dla tej zakładki.
const { stats, loaded, offline, load } = inject(ACCOUNT_STATS)!
const lastSheet = computed(() => {
  const done = stats.value?.sheets.filter((sheet) => sheet.percent !== undefined) ?? []
  return done[done.length - 1]?.percent
})
const eighthGrade = computed(() => stats.value?.examId === 'e8')

async function logOutAndGoToLogin() {
  try {
    await logOut()
    await router.replace({ name: 'login' })
  } catch {
    problem.value = 'Serwer nie odpowiada. Spróbuj za chwilę.'
  }
}
</script>

<template>
  <div class="profile-tab">
    <section class="profile-tab__account" aria-labelledby="account-heading">
      <h2 id="account-heading" class="profile-tab__heading">Konto</h2>
      <p>Zalogowano jako {{ accountLabel({ name: savedName, email: account.email }) }}</p>
      <form class="auth__form profile-tab__name" @submit.prevent="saveName">
        <label>
          <span class="as-label">Nazwa</span>
          <input
            v-model="name"
            type="text"
            autocomplete="name"
            maxlength="60"
            placeholder="np. imię"
            @input="nameSaved = false"
          />
        </label>
        <button class="button button--quiet" type="submit">Zapisz nazwę</button>
        <p v-if="nameSaved" role="status">Zapisano.</p>
      </form>
      <button class="button button--quiet" type="button" @click="logOutAndGoToLogin">
        Wyloguj
      </button>
      <p v-if="problem" class="profile-tab__problem" role="alert">{{ problem }}</p>
      <AccountSecurity :has-password="account.has_password" />
    </section>

    <div v-if="stats" class="profile-tab__charts">
      <StatCard
        v-slot="{ width }"
        title="Ostatnie 4 tygodnie"
        note="Dni nauki z rzędu łączy linia. Liczby pod spodem dotyczą ostatnich 7 dni."
      >
        <WeekNumbers
          :days="stats.days"
          :recent-score="stats.recentScore"
          :today="stats.today"
          :width="width"
        />
      </StatCard>
      <StatCard
        v-if="stats.forecast"
        v-slot="{ width }"
        title="Prognoza wyniku"
        :note="`Szacunek na dzień ${eighthGrade ? 'egzaminu' : 'matury'}, liczony z twoich zadań i wag tematów.`"
      >
        <ForecastRange
          :forecast="stats.forecast"
          :target="profile?.target_percent ?? null"
          :last-sheet="lastSheet"
          :hide-pass="eighthGrade"
          :width="width"
        />
      </StatCard>
      <StatCard v-else-if="stats.forecastMissing" title="Prognoza wyniku">
        <p>{{ stats.forecastMissing }}</p>
      </StatCard>
      <StatCard title="Linie mapy">
        <LineProgress :lines="stats.lines" />
      </StatCard>
      <RouterLink
        class="button button--quiet profile-tab__more"
        :to="{ name: 'account-progress', params: { exam: accountExamId } }"
      >
        Cały postęp
      </RouterLink>
    </div>
    <ServerProblem v-else-if="offline" @retry="load" />
    <NoDataYet v-else-if="loaded" :exam-id="accountExamId" />
  </div>
</template>

<style scoped>
.profile-tab {
  display: grid;
  gap: 1.75rem;
}

.profile-tab__charts {
  display: grid;
  gap: 0.75rem;
}

.profile-tab__more {
  justify-self: start;
}

.profile-tab__account {
  display: grid;
  justify-items: start;
  gap: 1rem;
  padding: clamp(1.25rem, 1rem + 1vw, 1.75rem);
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
}

.profile-tab__name {
  width: 100%;
  max-width: 28rem;
}

.profile-tab__heading {
  font-size: 1.375rem;
  font-weight: 750;
  font-variation-settings: 'wdth' 90;
}

.profile-tab__problem {
  color: var(--danger);
  font-weight: 600;
}

.profile-tab__account :deep(.security) {
  max-width: 28rem;
  margin-top: 0.5rem;
  padding-top: 1.5rem;
  border-top: 1px solid var(--hairline);
}
</style>
