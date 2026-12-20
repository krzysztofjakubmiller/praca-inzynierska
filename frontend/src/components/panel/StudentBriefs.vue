<script setup lang="ts">
import { onMounted, ref } from 'vue'
import MathText from '@/components/task/MathText.vue'
import { panelApi, type StudentBriefs } from '@/panel/api'
import { useProblems } from '@/panel/format'

// Panel i widok korepetytora pytają o te same briefy pod innymi adresami.
type BriefsApi = Pick<typeof panelApi, 'briefs' | 'writeBrief' | 'removeBrief'>
const props = withDefaults(defineProps<{ studentId: number; api?: BriefsApi }>(), {
  api: () => panelApi,
})

const { problems, run } = useProblems()
const data = ref<StudentBriefs | null>(null)
const busy = ref(false)
// Brief, przy którym czeka potwierdzenie usunięcia.
const removing = ref<number | null>(null)

function load(request: Promise<StudentBriefs>) {
  return run(async () => {
    data.value = await request
  })
}

onMounted(() => load(props.api.briefs(props.studentId)))

async function write() {
  busy.value = true
  await load(props.api.writeBrief(props.studentId))
  busy.value = false
}

async function remove(id: number) {
  await load(props.api.removeBrief(props.studentId, id))
  removing.value = null
}

function day(moment: string) {
  return new Date(moment).toLocaleDateString('pl-PL', { day: 'numeric', month: 'long' })
}
</script>

<template>
  <section class="panel__card">
    <h2>Rozmowy z Konduktorem</h2>
    <p>
      Krótka notatka o tym, co uczeń umie, a z czym ma kłopot, napisana przez AI z jego rozmów.
      Uczeń jej nie widzi.
    </p>
    <ul v-if="problems.length" class="panel__problems">
      <li v-for="problem in problems" :key="problem">{{ problem }}</li>
    </ul>

    <template v-if="data">
      <p v-if="data.new_talks === 0">Nie ma nowych rozmów.</p>
      <button v-else type="button" class="button" :disabled="busy" @click="write">
        {{ busy ? 'Czytam rozmowy…' : `Zrób brief (nowe rozmowy: ${data.new_talks})` }}
      </button>

      <article v-for="brief in data.briefs" :key="brief.id" class="brief">
        <h3>{{ day(brief.created_at) }}, rozmowy: {{ brief.talks }}</h3>
        <template v-if="brief.needs_work.length">
          <h4>Do pracy</h4>
          <ul>
            <li v-for="(item, index) in brief.needs_work" :key="index">
              <strong>{{ item.topic }}:</strong> <MathText :text="item.problem" />
            </li>
          </ul>
        </template>
        <template v-if="brief.can.length">
          <h4>Umie</h4>
          <ul>
            <li v-for="(item, index) in brief.can" :key="index"><MathText :text="item" /></li>
          </ul>
        </template>
        <h4>Następna lekcja</h4>
        <p><MathText :text="brief.next_step" /></p>

        <p v-if="removing === brief.id" class="brief__remove">
          Usunąć ten brief?
          <button type="button" class="button button--quiet" @click="remove(brief.id)">Usuń</button>
          <button type="button" class="button button--quiet" @click="removing = null">
            Zostaw
          </button>
        </p>
        <button v-else type="button" class="button button--quiet" @click="removing = brief.id">
          Usuń brief
        </button>
      </article>
    </template>
  </section>
</template>

<style scoped>
.button {
  justify-self: start;
}

.brief {
  display: grid;
  gap: 0.4rem;
  padding-top: 1rem;
  border-top: 1px solid var(--hairline);
  overflow-wrap: anywhere;
}

.brief h3,
.brief h4,
.brief p,
.brief ul {
  margin: 0;
}

.brief h4 {
  margin-top: 0.4rem;
}

.brief ul {
  display: grid;
  gap: 0.3rem;
  padding-left: 1.2rem;
}

.brief__remove {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.5rem;
}
</style>
