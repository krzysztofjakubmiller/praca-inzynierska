<script setup lang="ts">
import { computed, onMounted, ref } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { EXAMS, EXAM_PAGES, type Exam } from '@/config/exams'
import { usePageGround } from '@/landing2/pageGround'
import { accountExamId } from '@/lastExam'
import { profile, refreshProfile, updateProfile } from '@/profile'
import { purchasedExam } from '@/purchase'
import ArrowIcon from '@/components/landing/ArrowIcon.vue'
import StationMarker from '@/components/landing/StationMarker.vue'
import SolidFigure from '@/components/landing2/SolidFigure.vue'

// Wybór egzaminów na koncie, pokazany jak kupowanie biletów. Aplikacja jest na razie bezpłatna,
// więc zamiast płatności jest sam odbiór.
const route = useRoute()
const router = useRouter()

const chosen = ref<Exam['id'][]>([])
const sending = ref(false)
const problem = ref('')

const shown = computed(
  () => EXAMS.find((item) => item.id === chosen.value[chosen.value.length - 1]) ?? EXAMS[1]!,
)
const changing = computed(() => Boolean(profile.value?.exams.length))

// Uczeń przygotowuje się albo do E8, albo do matury, więc jedno wyklucza drugie.
function blocked(id: Exam['id']): boolean {
  if (id === 'e8') return chosen.value.some((item) => item !== 'e8')
  return chosen.value.includes('e8')
}

usePageGround('#16224f')

// Bilet należy do konta, więc niezalogowany idzie stąd na logowanie z tym samym wyborem.
onMounted(async () => {
  try {
    await refreshProfile()
  } catch {
    problem.value = 'Serwer nie odpowiada. Spróbuj za chwilę.'
    return
  }
  if (!profile.value) {
    await router.replace({ name: 'login', query: route.query })
    return
  }
  chosen.value = [...profile.value.exams]
  const wanted = purchasedExam(route.query)
  if (!wanted || chosen.value.includes(wanted.id)) return
  chosen.value = blocked(wanted.id) ? [wanted.id] : [...chosen.value, wanted.id]
})

async function collect() {
  sending.value = true
  problem.value = ''
  try {
    const found = await updateProfile({ exams: chosen.value })
    if (found.length) problem.value = found.join(' ')
    else await router.push(EXAM_PAGES[accountExamId.value])
  } catch {
    problem.value = 'Serwer nie odpowiada. Spróbuj za chwilę.'
  } finally {
    sending.value = false
  }
}
</script>

<template>
  <main class="pay" :style="{ '--exam': `var(--solid-${shown.id})` }">
    <header class="pay__head">
      <div class="pay__solid" aria-hidden="true">
        <SolidFigure :key="shown.id" :kind="shown.solid" :spin="0.2" :fill="0.9" :weight="0.04" />
      </div>
      <div>
        <h1 class="pay__title">Bilety</h1>
        <p class="pay__exam">Do czego się przygotowujesz?</p>
      </div>
    </header>

    <form class="pay__form" @submit.prevent="collect">
      <fieldset class="pay__group">
        <legend>Egzaminy</legend>
        <label
          v-for="item in EXAMS"
          :key="item.id"
          class="pay__option"
          :style="{ '--marker-fill': `var(--solid-${item.id})` }"
        >
          <input
            v-model="chosen"
            type="checkbox"
            name="egzaminy"
            :value="item.id"
            :disabled="blocked(item.id)"
          />
          <span class="pay__name">{{ item.name }}</span>
          <span class="pay__note">
            <template v-if="!blocked(item.id)">bezpłatnie</template>
            <template v-else-if="item.id === 'e8'">Nie łączy się z maturą.</template>
            <template v-else>Nie łączy się z egzaminem ósmoklasisty.</template>
          </span>
          <StationMarker :shape="item.solid" class="pay__marker" />
        </label>
      </fieldset>

      <p class="pay__total">
        <span>Do zapłaty</span>
        <strong>bezpłatnie</strong>
      </p>
      <p v-if="changing" class="pay__note">
        Zmiana egzaminu nie usuwa postępu. Wróci razem z biletem.
      </p>
      <p v-if="problem" role="alert">{{ problem }}</p>

      <button class="button pay__submit" type="submit" :disabled="!chosen.length || sending">
        {{ chosen.length > 1 ? 'Odbierz bilety' : 'Odbierz bilet' }}
        <ArrowIcon />
      </button>
    </form>
  </main>
</template>

<style scoped>
.pay {
  --ground: #16224f;
  --ink: #fff;
  --ink-soft: rgb(255 255 255 / 0.82);
  --hairline: rgb(255 255 255 / 0.28);
  --solid-e8: #7fb0ff;
  --solid-matura-podstawowa: #4fd58d;
  --solid-matura-rozszerzona: #ff7a69;
  display: grid;
  gap: 2rem;
  align-content: center;
  max-width: 34rem;
  min-height: 100svh;
  margin-inline: auto;
  padding: var(--gutter);
  color: var(--ink);
}

.pay :focus-visible {
  outline-color: #fff;
}

.pay__head {
  display: flex;
  align-items: center;
  gap: 1.25rem;
}

.pay__solid {
  flex: none;
  width: 6.5rem;
  height: 6.5rem;
  color: var(--exam);
}

.pay__title {
  font-size: clamp(2.6rem, 2rem + 3vw, 4rem);
  font-weight: 800;
  font-stretch: 75%;
  line-height: 0.9;
  text-transform: uppercase;
}

.pay__exam {
  margin-top: 0.4rem;
  font-size: 1.2rem;
  font-weight: 700;
}

.pay__form {
  display: grid;
  gap: 1.75rem;
}

.pay__group {
  display: grid;
  gap: 0.5rem;
  padding: 0;
  border: 0;
}

.pay__group legend {
  margin-bottom: 0.6rem;
  color: var(--ink-soft);
  font-size: 0.8125rem;
  font-weight: 700;
  letter-spacing: 0.09em;
  text-transform: uppercase;
}

/* Cała pozycja jest polem wyboru. Wybrana wypełnia się bielą, a zablokowana blednie. */
.pay__option {
  position: relative;
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.1rem 1rem;
  align-items: center;
  min-height: 3.5rem;
  padding: 0.7rem 1.1rem;
  border: 1.5px solid var(--hairline);
  border-radius: 1rem;
  cursor: pointer;
  transition:
    background-color 0.15s ease,
    color 0.15s ease;
}

.pay__option input {
  position: absolute;
  inset: 0;
  margin: 0;
  border-radius: inherit;
  opacity: 0;
  cursor: pointer;
}

.pay__option:has(input:checked) {
  border-color: #fff;
  background: #fff;
  color: #16224f;
}

.pay__option:has(input:disabled),
.pay__option input:disabled {
  cursor: not-allowed;
}

.pay__option:has(input:disabled) {
  opacity: 0.55;
}

.pay__option:has(input:focus-visible) {
  outline: 3px solid #fff;
  outline-offset: 3px;
}

.pay__name {
  font-size: 1.1rem;
  font-weight: 750;
}

.pay__note {
  grid-column: 1;
  font-size: 0.9375rem;
  opacity: 0.82;
}

.pay__marker {
  grid-row: 1 / span 2;
  grid-column: 2;
  font-size: 1.6rem;
}

.pay__total {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  padding-top: 1rem;
  border-top: 1px solid var(--hairline);
  font-size: 1.1rem;
}

.pay__total strong {
  font-size: 1.5rem;
  font-weight: 800;
  font-stretch: 82%;
}

.pay__submit {
  justify-self: start;
}
</style>
