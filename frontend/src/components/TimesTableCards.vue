<script setup lang="ts">
import { computed, nextTick, onMounted, onUnmounted, ref, useTemplateRef } from 'vue'
import AppIcon from '@/components/AppIcon.vue'
import {
  afterAnswer,
  newDeck,
  saveMisses,
  savedMisses,
  shuffled,
  type Fact,
  type Misses,
} from '@/timesTable'

// Od tylu pikseli przesunięcie karty liczy się jako odpowiedź.
const SWIPE = 80
// Przy szybkim stukaniu palec zawsze trochę się przesunie, a to dalej ma być stuknięcie.
const TAP = 25

const deck = ref(newDeck())
// Pomyłki sprzed odpowiedzi są tu po to, żeby „Cofnij” mogło je przywrócić.
const answers = ref<{ known: boolean; missesBefore: Misses }[]>([])
const flipped = ref(false)
const drag = ref(0)
let dragStart: number | null = null

const card = useTemplateRef<HTMLButtonElement>('card')

const position = computed(() => answers.value.length)
const fact = computed<Fact | undefined>(() => deck.value[position.value])
const known = computed(() => answers.value.filter((answer) => answer.known).length)
const learning = computed(() => position.value - known.value)
const side = computed(() => {
  if (drag.value > SWIPE) return 'known'
  return drag.value < -SWIPE ? 'learning' : ''
})
const lastKnown = computed(() => answers.value[position.value - 1]?.known)

function answer(isKnown: boolean) {
  if (!fact.value) return
  const missesBefore = savedMisses()
  saveMisses(afterAnswer(missesBefore, fact.value, isKnown))
  answers.value.push({ known: isKnown, missesBefore })
  flipped.value = false
  drag.value = 0
}

// Spacja ma odwracać następną kartę, a nie wciskać drugi raz ten sam przycisk.
async function answerAndFocus(isKnown: boolean) {
  answer(isKnown)
  await nextTick()
  card.value?.focus({ preventScroll: true })
}

function undo() {
  const last = answers.value.pop()
  if (last) saveMisses(last.missesBefore)
  flipped.value = false
}

function shuffleRest() {
  deck.value = [
    ...deck.value.slice(0, position.value),
    ...shuffled(deck.value.slice(position.value)),
  ]
  flipped.value = false
}

function start(facts: Fact[]) {
  deck.value = facts
  answers.value = []
  flipped.value = false
}

const repeatLearning = () =>
  start(shuffled(deck.value.filter((_, index) => !answers.value[index]?.known)))

function startDrag(event: PointerEvent) {
  dragStart = event.clientX
  card.value?.setPointerCapture(event.pointerId)
}

function moveDrag(event: PointerEvent) {
  if (dragStart !== null) drag.value = event.clientX - dragStart
}

// Karta odwraca się przy puszczeniu palca, bo tuż po przesunięciu poprzedniej telefon nie wysyła
// kliknięcia i pierwsze stuknięcie by przepadło.
function endDrag() {
  if (dragStart === null) return
  dragStart = null
  if (side.value) answer(side.value === 'known')
  else if (Math.abs(drag.value) < TAP) flipped.value = !flipped.value
  drag.value = 0
}

// Przewijanie strony palcem przerywa przesuwanie karty i nie może liczyć się jako odpowiedź.
function cancelDrag() {
  dragStart = null
  drag.value = 0
}

// Kliknięcie z klawiatury ma detail równe 0. Te od palca i myszy obsłużyło już endDrag.
function flipByKey(event: MouseEvent) {
  if (event.detail === 0) flipped.value = !flipped.value
}

function onKey(event: KeyboardEvent) {
  if (event.key === 'ArrowRight') answerAndFocus(true)
  else if (event.key === 'ArrowLeft') answerAndFocus(false)
  else if (event.key === ' ' && event.target === document.body) {
    event.preventDefault()
    flipped.value = !flipped.value
  }
}

onMounted(() => window.addEventListener('keydown', onKey))
onUnmounted(() => window.removeEventListener('keydown', onKey))
</script>

<template>
  <div class="cards">
    <div class="cards__counts">
      <p class="cards__count cards__count--learning">
        <b>{{ learning }}</b> Jeszcze się uczę
      </p>
      <p class="cards__count cards__count--known">
        Umiem <b>{{ known }}</b>
      </p>
    </div>

    <template v-if="fact">
      <div class="cards__stage">
        <Transition :name="lastKnown ? 'fly-right' : 'fly-left'">
          <button
            :key="position"
            ref="card"
            type="button"
            class="cards__card"
            :class="{
              'cards__card--flipped': flipped,
              'cards__card--dragged': drag,
              [`cards__card--${side}`]: side,
            }"
            :style="{ '--drag': `${drag}px`, '--tilt': `${drag / 25}deg` }"
            :aria-label="
              flipped
                ? `${fact.a} · ${fact.b} = ${fact.a * fact.b}`
                : `${fact.a} · ${fact.b}, odwróć fiszkę`
            "
            @click="flipByKey"
            @pointerdown.left="startDrag"
            @pointermove="moveDrag"
            @pointerup="endDrag"
            @pointercancel="cancelDrag"
          >
            <span class="cards__sides">
              <span class="cards__side">{{ fact.a }} · {{ fact.b }}</span>
              <span class="cards__side cards__side--back">{{ fact.a * fact.b }}</span>
            </span>
            <span v-if="side" class="cards__verdict">
              {{ side === 'known' ? 'Umiem' : 'Jeszcze się uczę' }}
            </span>
          </button>
        </Transition>
      </div>

      <div class="cards__controls">
        <button
          type="button"
          class="cards__small"
          aria-label="Cofnij"
          :disabled="!position"
          @click="undo"
        >
          <AppIcon name="undo" />
        </button>
        <button
          type="button"
          class="cards__answer cards__answer--learning"
          aria-label="Jeszcze się uczę"
          @click="answerAndFocus(false)"
        >
          <AppIcon name="close" />
        </button>
        <span class="cards__position">{{ position + 1 }} / {{ deck.length }}</span>
        <button
          type="button"
          class="cards__answer cards__answer--known"
          aria-label="Umiem"
          @click="answerAndFocus(true)"
        >
          <AppIcon name="check" />
        </button>
        <button type="button" class="cards__small" aria-label="Potasuj" @click="shuffleRest">
          <AppIcon name="shuffle" />
        </button>
      </div>
      <p class="drill__score">
        Stuknij kartę, żeby zobaczyć wynik. Przesuń w prawo, gdy umiesz, a w lewo, gdy jeszcze się
        uczysz.
      </p>
    </template>

    <div v-else class="drill__card">
      <p class="drill__task" role="status">
        {{ learning ? 'Dobra robota!' : 'Umiesz całą talię!' }}
      </p>
      <p>Umiesz {{ known }} z {{ deck.length }}.</p>
      <div class="cards__end">
        <button v-if="learning" type="button" class="button" @click="repeatLearning">
          Powtórz te, których się uczysz ({{ learning }})
        </button>
        <button
          type="button"
          class="button"
          :class="{ 'button--quiet': learning }"
          @click="start(newDeck())"
        >
          Zacznij od nowa
        </button>
        <button type="button" class="button button--quiet" @click="undo">
          Wróć do ostatniej fiszki
        </button>
      </div>
    </div>

    <div class="cards__progress">
      <span :style="{ width: `${(100 * position) / deck.length}%` }" />
    </div>
  </div>
</template>

<style scoped>
.cards {
  --learning: var(--line-5);

  display: grid;
  gap: 1rem;
}

.cards__counts {
  display: flex;
  justify-content: space-between;
  font-size: 0.9rem;
  font-weight: 650;
}

.cards__count b {
  display: inline-block;
  min-width: 2.5rem;
  padding: 0.15rem 0.6rem;
  border: 2px solid var(--count-color);
  border-radius: 999px;
  text-align: center;
}

.cards__count--learning {
  --count-color: var(--learning);
}

.cards__count--known {
  --count-color: var(--correct);
}

/* Odlatująca karta nie może poszerzać strony na telefonie. */
.cards__stage {
  position: relative;
  height: clamp(17rem, 48svh, 24rem);
  margin-inline: calc(-1 * var(--gutter));
  overflow: hidden;
}

.cards__card {
  position: absolute;
  inset: 0.5rem var(--gutter) 1.5rem;
  padding: 0;
  border: 0;
  background: none;
  color: var(--ink);
  font: inherit;
  cursor: pointer;
  transform: translateX(var(--drag)) rotate(var(--tilt));
  transition: transform 0.2s ease;
  perspective: 110rem;
  touch-action: pan-y;
  user-select: none;
  -webkit-tap-highlight-color: transparent;
}

.cards__card--dragged {
  transition: none;
}

.cards__sides {
  display: block;
  height: 100%;
  transform-style: preserve-3d;
  transition: transform 0.3s ease-out;
}

.cards__card--flipped .cards__sides {
  transform: rotateX(180deg);
}

.cards__side {
  position: absolute;
  inset: 0;
  display: grid;
  place-items: center;
  border: 3px solid transparent;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: var(--card-shadow);
  font-size: clamp(3rem, 2rem + 6vw, 5rem);
  font-weight: 650;
  backface-visibility: hidden;
}

.cards__side--back {
  transform: rotateX(180deg);
}

.cards__card--known {
  --verdict: var(--correct);
}

.cards__card--learning {
  --verdict: var(--learning);
}

.cards__card:is(.cards__card--known, .cards__card--learning) .cards__side {
  border-color: var(--verdict);
}

.cards__verdict {
  position: absolute;
  top: 1.25rem;
  left: 50%;
  padding: 0.35rem 1rem;
  border: 2px solid var(--verdict);
  border-radius: 999px;
  background: var(--surface);
  font-weight: 700;
  white-space: nowrap;
  translate: -50%;
}

.cards__card.fly-right-leave-active,
.cards__card.fly-left-leave-active {
  z-index: 1;
  transition:
    transform 0.2s ease-out,
    opacity 0.2s ease-out;
  pointer-events: none;
}

.cards__card.fly-right-leave-to {
  opacity: 0;
  transform: translateX(110%) rotate(12deg);
}

.cards__card.fly-left-leave-to {
  opacity: 0;
  transform: translateX(-110%) rotate(-12deg);
}

.cards__controls {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 0.5rem;
}

.cards__answer,
.cards__small {
  display: grid;
  place-items: center;
  border: 2px solid var(--hairline);
  border-radius: 999px;
  background: var(--surface);
  color: var(--ink);
  cursor: pointer;
  touch-action: manipulation;
}

.cards__answer {
  width: 4.5rem;
  height: 3.25rem;
}

.cards__small {
  width: 2.75rem;
  height: 2.75rem;
  border-color: transparent;
  background: none;
}

.cards__small:disabled {
  opacity: 0.35;
  cursor: default;
}

.cards__answer--learning {
  border-color: var(--learning);
}

.cards__answer--known {
  border-color: var(--correct);
  color: var(--correct);
}

.cards__position {
  min-width: 4rem;
  font-weight: 650;
  font-variant-numeric: tabular-nums;
  text-align: center;
}

.cards__end {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.cards__end .button {
  max-width: 100%;
  white-space: normal;
}

.cards__progress {
  height: 5px;
  border-radius: 3px;
  background: var(--track);
  overflow: hidden;
}

.cards__progress span {
  display: block;
  height: 100%;
  background: var(--exam-e8);
  transition: width 0.2s ease;
}

@media (prefers-reduced-motion: reduce) {
  .cards__card,
  .cards__sides,
  .cards__card.fly-right-leave-active,
  .cards__card.fly-left-leave-active {
    transition: none;
  }
}
</style>
