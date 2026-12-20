import type { MapProgress, TopicMap } from '@/maps/types'
import type { StatsIn } from '@/profile'

export const BADGES = [
  { id: 'pierwszy-kurs', name: 'Pierwszy kurs', rule: 'pierwsze dobrze rozwiązane zadanie' },
  { id: 'druga-proba', name: 'Powrót na trasę', rule: 'dobre rozwiązanie po wcześniejszym błędzie' },
  { id: 'pol-trasy', name: 'Pół trasy', rule: 'połowa zadań z jednego tematu' },
  { id: 'stacja-zaliczona', name: 'Stacja zaliczona', rule: 'wszystkie zadania z jednego tematu' },
  { id: 'pusty-peron', name: 'Pusty peron', rule: 'żadnej zaległej powtórki' },
  { id: 'caly-arkusz', name: 'Kurs do końca', rule: 'oddany cały arkusz' },
  { id: 'linia-przejechana', name: 'Linia przejechana', rule: 'wszystkie tematy z jednej linii' },
  { id: 'cala-siec', name: 'Cała sieć', rule: 'wszystkie tematy na mapie' },
] as const

export type BadgeId = (typeof BADGES)[number]['id']

/** Odznaki liczone z bieżącego postępu; nigdzie się ich nie zapisuje. */
export function earnedBadges(
  map: TopicMap,
  progress: MapProgress<string>,
  overdue: number,
  facts: StatsIn['badges'],
): BadgeId[] {
  // Temat bez zadań nie może ani dać odznaki, ani zablokować całej linii.
  const share = (id: string) => {
    const topic = progress.topics[id]
    return topic?.total ? topic.done / topic.total : undefined
  }
  const finished = (ids: string[]) => {
    const shares = ids.map(share).filter((value) => value !== undefined)
    return shares.length > 0 && shares.every((value) => value >= 1)
  }
  const topics = Object.keys(map.graph.stations)
  const earned: Record<BadgeId, boolean> = {
    'pierwszy-kurs': facts.solved,
    'druga-proba': facts.recovered,
    'pol-trasy': topics.some((id) => (share(id) ?? 0) >= 0.5),
    'stacja-zaliczona': topics.some((id) => finished([id])),
    'pusty-peron': facts.reviews && overdue === 0,
    'caly-arkusz': facts.sheet,
    'linia-przejechana': map.graph.lines.some((line) => finished([...line.stations])),
    'cala-siec': finished(topics),
  }
  return BADGES.map((badge) => badge.id).filter((id) => earned[id])
}
