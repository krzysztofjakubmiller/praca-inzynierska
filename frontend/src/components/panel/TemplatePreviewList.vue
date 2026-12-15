<script setup lang="ts">
import { ref } from 'vue'
import MathText from '@/components/task/MathText.vue'
import TaskFigure from '@/components/figures/TaskFigure.vue'
import { coordinatePlaneSpan, numberLineRange } from '@/figures'
import { panelApi, type TemplateComment, type TemplatePreview } from '@/panel/api'
import { useProblems } from '@/panel/format'

// Oryginał i warianty obok siebie, tak jak zobaczy je uczeń, z uwagami właściciela pod spodem.
const props = defineProps<{
  taskId: number
  items: TemplatePreview[]
  comments: TemplateComment[]
}>()
const emit = defineEmits<{ comments: [comments: TemplateComment[]] }>()
const { problems, run } = useProblems()

// Tytuł wariantu, przy którym otwarte jest pole komentarza, albo WHOLE_TEMPLATE.
const writingAt = ref<string | null>(null)
const text = ref('')
const saving = ref(false)

const WHOLE_TEMPLATE = 'Cały szablon'

function title(variant: TemplatePreview['variant']): string {
  if (!variant) return 'Oryginał'
  return Object.entries(variant)
    .map(([name, value]) => `${name} = ${value}`)
    .join(', ')
}

function commentTitle(comment: TemplateComment): string {
  return comment.whole_template ? WHOLE_TEMPLATE : title(comment.variant)
}

function startComment(at: string) {
  writingAt.value = at
  text.value = ''
}

function saveComment(variant: TemplatePreview['variant'], wholeTemplate: boolean) {
  saving.value = true
  return run(async () => {
    const comment = { variant, whole_template: wholeTemplate, text: text.value }
    emit('comments', await panelApi.addTemplateComment(props.taskId, comment))
    writingAt.value = null
  }).finally(() => {
    saving.value = false
  })
}

function markDone(comment: TemplateComment, done: boolean) {
  return run(async () => {
    emit('comments', await panelApi.markTemplateComment(comment.id, done))
  })
}

function when(date: string): string {
  return new Date(date).toLocaleString('pl-PL', { dateStyle: 'short', timeStyle: 'short' })
}

function figuresOf(item: TemplatePreview) {
  const figures = Object.values(item.figures ?? {})
  return { range: numberLineRange(figures), span: coordinatePlaneSpan(figures) }
}
</script>

<template>
  <form
    v-if="writingAt === WHOLE_TEMPLATE"
    class="preview__comment"
    @submit.prevent="saveComment(null, true)"
  >
    <textarea v-model="text" rows="3" aria-label="Komentarz do szablonu" />
    <div class="preview__buttons">
      <button type="submit" class="button" :disabled="saving || !text.trim()">
        {{ saving ? 'Zapisuję…' : 'Zapisz' }}
      </button>
      <button type="button" class="button button--quiet" @click="writingAt = null">Anuluj</button>
    </div>
  </form>
  <button
    v-else
    type="button"
    class="button button--quiet preview__whole"
    @click="startComment(WHOLE_TEMPLATE)"
  >
    Komentarz do szablonu
  </button>

  <ol class="preview">
    <li v-for="item in items" :key="title(item.variant)">
      <h3>{{ title(item.variant) }}</h3>
      <MathText :text="item.content" />
      <TaskFigure
        v-if="item.figures?.content"
        :figure="item.figures.content"
        v-bind="figuresOf(item)"
      />
      <ol v-if="item.choices" class="preview__choices">
        <li v-for="(choice, label) in item.choices" :key="label">
          <strong>{{ label }}.</strong> <MathText :text="choice" />
          <TaskFigure
            v-if="item.figures?.[label]"
            :figure="item.figures[label]!"
            v-bind="figuresOf(item)"
          />
        </li>
      </ol>
      <p>Klucz: <MathText :text="item.answer" /></p>
      <form
        v-if="writingAt === title(item.variant)"
        class="preview__comment"
        @submit.prevent="saveComment(item.variant, false)"
      >
        <textarea v-model="text" rows="3" aria-label="Komentarz" />
        <div class="preview__buttons">
          <button type="submit" class="button" :disabled="saving || !text.trim()">
            {{ saving ? 'Zapisuję…' : 'Zapisz' }}
          </button>
          <button type="button" class="button button--quiet" @click="writingAt = null">
            Anuluj
          </button>
        </div>
      </form>
      <button
        v-else
        type="button"
        class="button button--quiet"
        @click="startComment(title(item.variant))"
      >
        Komentarz
      </button>
    </li>
  </ol>

  <ul v-if="problems.length" class="panel__problems">
    <li v-for="problem in problems" :key="problem">{{ problem }}</li>
  </ul>

  <ul v-if="comments.length" class="comments">
    <li v-for="comment in comments" :key="comment.id" :class="{ comments__done: comment.done }">
      <p class="comments__meta">{{ when(comment.created_at) }} · {{ commentTitle(comment) }}</p>
      <p class="comments__text">{{ comment.text }}</p>
      <label class="comments__toggle">
        <input
          type="checkbox"
          :checked="comment.done"
          @change="markDone(comment, ($event.target as HTMLInputElement).checked)"
        />
        poprawione
      </label>
    </li>
  </ul>
</template>

<style scoped>
.preview__comment,
.preview__buttons {
  display: flex;
  flex-wrap: wrap;
  gap: 0.5rem;
}

.preview__whole {
  width: fit-content;
}

.preview__comment textarea {
  flex-basis: 100%;
  font: inherit;
}

.comments {
  display: grid;
  gap: 0.75rem;
  margin-top: 1rem;
  list-style: none;
  padding: 0;
}

.comments > li {
  padding: 0.75rem 1rem;
  border-left: 3px solid var(--ink-soft);
  background: var(--ground);
}

.comments__done {
  opacity: 0.6;
}

.comments__meta {
  margin: 0;
  color: var(--ink-soft);
  font-size: 0.85rem;
}

.comments__toggle {
  display: flex;
  align-items: center;
  gap: 0.5rem;
}

.comments__text {
  margin: 0.25rem 0;
  white-space: pre-wrap;
}

.preview {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(min(100%, 18rem), 1fr));
  gap: 1rem;
  list-style: none;
  padding: 0;
}

.preview > li {
  display: grid;
  grid-template-columns: minmax(0, 1fr);
  align-content: start;
  gap: 0.5rem;
  padding: 1rem;
  border: 1px solid var(--hairline);
  border-radius: 0.75rem;
}

.preview h3 {
  margin: 0;
  font-size: 1rem;
}

.preview__choices {
  display: grid;
  gap: 0.3rem;
  list-style: none;
  padding: 0;
}
</style>
