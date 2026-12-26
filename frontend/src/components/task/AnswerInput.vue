<script setup lang="ts">
import { computed, onMounted, ref, useId, watch } from 'vue'
import 'mathlive/fonts.css'
import MathText from '@/components/task/MathText.vue'
import { keysFor } from '@/keyboardKeys'
import { loadMathLive } from '@/mathKeyboard'
import { readAnswer, type ResultKind } from '@/practice'

// Pole na jeden wynik końcowy. Wynik wpisuje się w edytorze wzorów, a nie w zwykłym tekście:
// w tekście „18√3π” nie wiadomo, gdzie kończy się pierwiastek, a w edytorze pierwiastek ma
// własne okienko i resztę dopisuje się za nim w dowolnej kolejności. Pod polem jest to, co
// odczytał serwer, bo próba jest jedna i błąd zapisu kosztowałby punkty.
// correct: po sprawdzeniu pole jest zielone albo czerwone; null przed sprawdzeniem. Bez jawnego
// null Vue zamienia brak wartości logicznej na false i puste pole byłoby od razu czerwone.
const props = withDefaults(
  defineProps<{
    kind: ResultKind
    /** Kody egzaminu i tematu; razem z rodzajem odpowiedzi decydują o klawiszach. */
    exam: string
    topic: string
    label: string
    disabled?: boolean
    correct?: boolean | null
  }>(),
  { correct: null },
)

// Wpis w LaTeX-u, tak jak go oddaje edytor; serwer czyta LaTeX tak samo jak zwykły tekst.
const value = defineModel<string>({ required: true })
// true: serwer odczytał wpis, false: nie da się go odczytać, null: pusty albo jeszcze sprawdzany.
const readable = defineModel<boolean | null>('readable', { default: null })

// Sam sposób zapisu, bez liczb, żeby przykład nie podpowiadał wyniku. Edytor pokazuje
// podpowiedź jako wzór, więc słowa są w \text.
const PLACEHOLDERS: Record<ResultKind, string> = {
  liczba: '\\text{np. }\\frac{a}{b}\\text{ albo }a\\sqrt{b}',
  wartosci: '\\text{wyniki po średniku: }a;\\ b',
  przedzial: '\\text{np. }(a;\\ b)\\cup[c;\\ \\infty)',
  punkt: '\\text{np. }(a;\\ b)',
  punkty: '\\text{punkty po średniku: }(a;\\ b);\\ (c;\\ d)',
  serie: '\\text{serie po średniku: }a+k\\pi;\\ b+2k\\pi',
  rownanie: '\\text{np. }y=ax+b',
  wyrazenie: '\\text{np. }a(x+b)',
}

const keys = computed(() => keysFor(props.kind, props.exam, props.topic))
const WITHOUT_ROOT = ['ulamek', 'liczba', 'liczba-z-potega']
// W przykładzie są tylko znaki, które ma klawiatura.
const placeholder = computed(() => {
  if (keys.value === 'cyfry') return '\\text{liczba bez jednostki}'
  if (keys.value && WITHOUT_ROOT.includes(keys.value)) return '\\text{np. }\\frac{a}{b}'
  return PLACEHOLDERS[props.kind]
})

// Po tej przerwie w pisaniu pole pyta serwer o odczyt, a nie przy każdym znaku.
const PAUSE = 400

const id = useId()
// Wpis zapamiętany wcześniej (arkusz przy powrocie do zadania). Pole dostaje go tylko raz, bo
// przypisanie przy każdej zmianie przestawiałoby kursor w trakcie pisania.
const initial = value.value
const ready = ref(false)
const latex = ref<string | null>(null)
const failed = ref(false)
const hint = ref<string | null>(null)
let timer: ReturnType<typeof setTimeout> | undefined

// Edytor zapisuje każdy nawias jako \left( ... \right), a serwer nie czyta tak zapisanego punktu.
// Te znaczniki zmieniają tylko wysokość nawiasu, więc można je pominąć.
function plain(latex: string): string {
  return latex.replace(/\\(left|right)(?![a-z])/g, '')
}

onMounted(async () => {
  await loadMathLive()
  ready.value = true
})

watch(
  value,
  (text, before) => {
    clearTimeout(timer)
    // Wpis odczytany wcześniej zostaje odczytany po powrocie do zadania.
    if (before !== undefined) readable.value = null
    latex.value = null
    hint.value = null
    failed.value = false
    if (!text.trim()) return
    timer = setTimeout(async () => {
      try {
        const read = await readAnswer(props.kind, text)
        // Uczeń mógł w tym czasie pisać dalej; wtedy liczy się nowszy odczyt.
        if (text !== value.value) return
        latex.value = read.latex
        hint.value = read.hint ?? null
        readable.value = read.latex !== null
      } catch {
        failed.value = true
      }
    }, PAUSE)
  },
  { immediate: true },
)
</script>

<template>
  <div class="answer-input">
    <label :for="id" class="answer-input__label">
      {{ label }}
      <span v-if="correct === true" class="answer-input__sign answer-input__sign--correct">✓ dobrze</span>
      <span v-else-if="correct === false" class="answer-input__sign answer-input__sign--wrong">✗ źle</span>
    </label>
    <math-field
      v-if="ready"
      :id="id"
      :data-keys="keys"
      class="answer-input__field"
      :class="{
        'answer-input__field--correct': correct === true,
        'answer-input__field--wrong': correct === false,
      }"
      math-virtual-keyboard-policy="auto"
      :placeholder="placeholder"
      :aria-label="label"
      :value.prop="initial"
      :disabled="disabled"
      @input="value = plain(($event.target as HTMLInputElement).value)"
    />
    <p class="answer-input__read" aria-live="polite">
      <template v-if="latex">Odczytano: <MathText :text="`$${latex}$`" /></template>
      <MathText v-else-if="hint" :text="hint" />
      <MathText
        v-else-if="readable === false"
        :text="`Nie rozumiem tego zapisu. Wpisz go inaczej, $${placeholder}$.`"
      />
      <template v-else-if="failed">Nie udało się sprawdzić zapisu. Spróbuj jeszcze raz.</template>
    </p>
  </div>
</template>

<style scoped>
.answer-input {
  display: grid;
  gap: 0.4rem;
  max-width: 24rem;
}

.answer-input__label {
  color: var(--ink-soft);
  font-size: 0.9375rem;
  font-weight: 650;
}

/* MathLive podświetla w aktywnym polu fragmenty tekstu, także słowa podpowiedzi („np.”,
   „albo”), co wyglądało jak zaznaczenie. W wyniku tekstu się nie wpisuje. */
.answer-input__field {
  --text-highlight-background-color: transparent;

  width: 100%;
  min-width: 0;
  min-height: 3.25rem;
  padding: 0.35em 0.6em;
  border: 2px solid var(--ink);
  border-radius: 0.8rem;
  background: var(--ground);
  color: var(--ink);
  font-size: 1.4rem;
}

/* Kolor nie jest jedynym sygnałem: przy etykiecie stoi też ✓ albo ✗. */
.answer-input__field--correct,
.answer-input__field--wrong {
  --result: var(--correct);

  border-color: var(--result);
  outline: 2px solid var(--result);
  outline-offset: -5px;
}

.answer-input__field--wrong {
  --result: var(--danger);
}

.answer-input__sign {
  margin-left: 0.4rem;
  font-weight: 700;
}

.answer-input__sign--correct {
  color: var(--correct);
}

.answer-input__sign--wrong {
  color: var(--danger);
}

.answer-input__field:focus-within {
  outline: 2px solid var(--ink);
  outline-offset: 1px;
}

/* Menu MathLive (macierze, kolory, tryby) nie jest potrzebne przy wyniku. Ikona klawiatury
   zostaje, bo na komputerze klawiatura wzorów nie otwiera się sama. */
.answer-input__field::part(menu-toggle) {
  display: none;
}

.answer-input__read {
  min-height: 1.5em;
  color: var(--ink-soft);
}
</style>
