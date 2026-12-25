<script setup lang="ts">
import { computed, ref, useId } from 'vue'
import { useRoute, useRouter, type RouteLocationRaw } from 'vue-router'
import { logOut } from '@/account'
import StationMarker from '@/components/landing/StationMarker.vue'
import NewsDot from '@/components/NewsDot.vue'
import { EXAM_PAGES, type Exam } from '@/config/exams'
import { isNew } from '@/news'
import { myExams, profile } from '@/profile'

// Ostatnio robiony temat; bez niego „Kontynuuj” nie ma dokąd prowadzić i znika z menu.
const props = defineProps<{ lastStation?: string }>()

const emit = defineEmits<{
  navigate: []
}>()

interface MenuItem {
  label: string
  to: RouteLocationRaw
  exam?: Exam
  isNew?: boolean
}

const route = useRoute()
const router = useRouter()

// Menu stoi na stronie egzaminu, więc postęp, powtórki i losowe otwierają się dla tego egzaminu.
const exam = computed(() => route.meta.exam ?? 'matura-podstawowa')
const groups = computed<{ title: string; items: MenuItem[] }[]>(() => [
  {
    title: 'Dziś',
    items: [
      ...(props.lastStation
        ? [
            {
              label: 'Kontynuuj',
              to: {
                name: 'practice-topic',
                params: { exam: exam.value, topic: props.lastStation },
              },
            },
          ]
        : []),
      ...(profile.value?.has_tutor
        ? [
            {
              label: 'Praca domowa',
              to: { name: 'homework', params: { exam: exam.value } },
              isNew: profile.value.new_homework,
            },
          ]
        : []),
      { label: 'Powtórki', to: { name: 'reviews', params: { exam: exam.value } } },
    ],
  },
  {
    title: 'Nauka',
    items: [
      { label: 'Notatki', to: { name: 'notes', params: { exam: exam.value } } },
      { label: 'Losowe zadanie', to: { name: 'random-task', params: { exam: exam.value } } },
      { label: 'Co bywa na egzaminie', to: { name: 'analysis', params: { exam: exam.value } } },
    ],
  },
  {
    title: 'Arkusze',
    items: [
      {
        label: 'Arkusz diagnostyczny',
        to: { name: 'diagnostic', params: { exam: exam.value } },
        isNew: isNew('diagnostic'),
      },
      {
        label: 'Arkusze sprawdzające',
        to: { name: 'check-sheets', params: { exam: exam.value } },
      },
      { label: 'Arkusze CKE', to: { name: 'sheets', params: { exam: exam.value } } },
    ],
  },
  {
    title: 'Moje wyniki',
    items: [
      {
        label: 'Postęp i prognoza',
        to: { name: 'account-progress', params: { exam: exam.value } },
      },
      {
        label: 'Rozwiązane arkusze',
        to: { name: 'solved-sheets', params: { exam: exam.value } },
      },
    ],
  },
  ...(myExams.value.length > 1
    ? [
        {
          title: 'Egzaminy',
          items: myExams.value.map((exam) => ({
            label: exam.name,
            to: EXAM_PAGES[exam.id],
            exam,
          })),
        },
      ]
    : []),
  ...(profile.value?.is_tutor
    ? [{ title: 'Korepetytor', items: [{ label: 'Moi uczniowie', to: { name: 'tutor' } }] }]
    : []),
  ...(profile.value?.is_admin
    ? [
        {
          title: 'Administrator',
          items: [
            { label: 'Panel', to: { name: 'panel' } },
            { label: 'Konta i koszty AI', to: { name: 'panel-accounts' } },
            { label: 'Wszystkie strony', to: { name: 'depot' } },
          ],
        },
      ]
    : []),
  {
    title: 'Konto',
    items: [
      { label: 'Profil', to: { name: 'account' } },
      { label: 'Bilet', to: { name: 'account-payments' } },
      { label: 'Ustawienia', to: { name: 'account-settings' } },
    ],
  },
])

const id = useId()
const offline = ref(false)

async function leave() {
  offline.value = false
  try {
    await logOut()
  } catch {
    offline.value = true
    return
  }
  emit('navigate')
  await router.push({ name: 'login' })
}
</script>

<template>
  <nav class="exam-menu" aria-label="Menu" :style="{ '--line': `var(--exam-${exam})` }">
    <div v-for="(group, index) in groups" :key="group.title" class="exam-menu__group">
      <h2 :id="`${id}-${index}`" class="exam-menu__title">{{ group.title }}</h2>
      <ul class="exam-menu__list" :aria-labelledby="`${id}-${index}`">
        <li v-for="item in group.items" :key="item.label">
          <RouterLink
            class="exam-menu__link"
            :to="item.to"
            :style="item.exam && { '--marker-fill': `var(--exam-${item.exam.id})` }"
            @click="emit('navigate')"
          >
            <StationMarker v-if="item.exam" :shape="item.exam.solid" class="exam-menu__marker" />
            {{ item.label }}
            <NewsDot v-if="item.isNew" label="nowość" />
          </RouterLink>
        </li>
        <li v-if="index === groups.length - 1">
          <button type="button" class="exam-menu__link" @click="leave">Wyloguj</button>
        </li>
      </ul>
    </div>
    <p v-if="offline" class="exam-menu__problem" role="alert">
      Serwer nie odpowiada. Spróbuj za chwilę.
    </p>
  </nav>
</template>

<style scoped>
.exam-menu {
  display: grid;
}

/* Grupy to stacje na jednej linii w kolorze egzaminu, jak na mapie tematów. */
.exam-menu__group {
  position: relative;
  padding: 0 0 1rem 2rem;
}

.exam-menu__group::before {
  content: '';
  position: absolute;
  inset: 1.125rem auto -1.125rem 0.6875rem;
  width: 4px;
  background: var(--line);
}

.exam-menu__group:last-of-type::before {
  bottom: 1rem;
}

.exam-menu__title {
  margin-bottom: 0.25rem;
  padding-inline: 0.75rem;
  border-radius: 0.6rem;
  background: color-mix(in srgb, var(--line) 20%, var(--surface));
  color: var(--ink);
  font-size: 1.0625rem;
  font-weight: 750;
  line-height: 2.25rem;
}

.exam-menu__title::before {
  content: '';
  position: absolute;
  top: 0.5625rem;
  left: 0.25rem;
  box-sizing: border-box;
  width: 1.125rem;
  height: 1.125rem;
  border: 4px solid var(--line);
  border-radius: 50%;
  background: var(--surface);
}

.exam-menu__list {
  padding: 0;
  list-style: none;
}

.exam-menu__link {
  display: flex;
  align-items: center;
  gap: 0.6rem;
  width: 100%;
  min-height: 2.5rem;
  padding-inline: 0.75rem;
  border: 0;
  border-radius: 999px;
  background: none;
  color: var(--ink);
  font-family: inherit;
  font-size: 1rem;
  font-weight: 550;
  line-height: 1.2;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
  transition: background-color 0.2s ease;
}

.exam-menu__link:hover {
  background: var(--hairline);
}

.exam-menu__link[aria-current='page'] {
  font-weight: 700;
}

.exam-menu__problem {
  padding-inline: 0.75rem;
  color: var(--ink-soft);
}

.exam-menu__marker {
  font-size: 1.1rem;
}

@media (pointer: fine) {
  .exam-menu__link {
    min-height: 2.25rem;
  }
}
</style>
