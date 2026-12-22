import { describe, expect, it } from 'vitest'
import {
  deadlineText,
  duration,
  fieldValue,
  homeworkLink,
  isOverdue,
  nextLesson,
  progressText,
  type Homework,
} from '@/homework'

const work: Homework = {
  id: 1,
  exam: 'matura-podstawowa',
  kind: 'temat',
  item_key: 'logarytmy',
  whole_topic: false,
  message: null,
  due_at: null,
  created_at: '2026-12-22T10:00:00Z',
  available: true,
  title: 'Logarytmy',
  sheet: null,
  tasks: [],
  done: 4,
  correct: 3,
  total: 10,
  finished: false,
  result: null,
}

// 22 grudnia 2026 to wtorek.
const TUESDAY = new Date(2026, 11, 22, 16, 0)

describe('termin zajęć', () => {
  it.each([
    ['za tydzień, gdy dzisiejsze są dopiero za godzinę', 1, '17:00', new Date(2026, 11, 29, 17, 0)],
    ['za tydzień, gdy dzisiejsze już były', 1, '15:00', new Date(2026, 11, 29, 15, 0)],
    ['jutro', 2, '10:00', new Date(2026, 11, 23, 10, 0)],
    ['w niedzielę', 6, '10:00', new Date(2026, 11, 27, 10, 0)],
    ['w poniedziałek w następnym tygodniu', 0, '08:15', new Date(2026, 11, 28, 8, 15)],
    ['w piątek tego samego tygodnia', 4, '12:00', new Date(2026, 11, 25, 12, 0)],
  ])('%s', (_, weekday, time, expected) => {
    expect(nextLesson({ weekday, time }, TUESDAY)).toEqual(expected)
  })

  it('za dwa tygodnie wypada w ten sam dzień za 14 dni', () => {
    const later = nextLesson({ weekday: 1, time: '17:30' }, TUESDAY, 1)
    expect(later).toEqual(new Date(2027, 0, 5, 17, 30))
  })

  it('wpisuje się w pole w czasie lokalnym', () => {
    expect(fieldValue(new Date(2027, 0, 5, 8, 5))).toBe('2027-01-05T08:05')
  })
})

describe('odliczanie', () => {
  const MINUTE = 60_000
  it.each([
    [(2 * 24 * 60 + 5 * 60 + 9) * MINUTE, '2 dni 5 godz.'],
    [24 * 60 * MINUTE, '1 dzień'],
    [(5 * 60 + 12) * MINUTE, '5 godz. 12 min'],
    [7 * MINUTE, '7 min'],
    [20_000, 'mniej niż minuta'],
  ])('%i ms to %s', (milliseconds, text) => {
    expect(duration(milliseconds)).toBe(text)
  })

  it('mówi, ile zostało, a po terminie, ile minęło', () => {
    const due = (hours: number) => ({
      ...work,
      due_at: new Date(TUESDAY.getTime() + hours * 60 * MINUTE).toISOString(),
    })
    expect(deadlineText(due(3), TUESDAY)).toBe('Zostało: 3 godz. 0 min')
    expect(isOverdue(due(3), TUESDAY)).toBe(false)
    expect(deadlineText(due(-48), TUESDAY)).toBe('Po terminie: 2 dni')
    expect(isOverdue(due(-48), TUESDAY)).toBe(true)
    expect(isOverdue({ ...due(-48), finished: true }, TUESDAY)).toBe(false)
    expect(deadlineText(work, TUESDAY)).toBe('')
  })
})

describe('postęp i link', () => {
  it('opisuje każdy rodzaj pracy', () => {
    expect(progressText(work)).toBe('4 z 10 zadań, 3 dobrze')
    expect(progressText({ ...work, done: 12, correct: 9 })).toBe('12 zadań, 9 dobrze')
    expect(progressText({ ...work, kind: 'notatka', done: 2, total: 5 })).toBe('2 z 5 ćwiczeń')
    const sheet = { ...work, kind: 'arkusz' as const }
    expect(progressText({ ...sheet, done: 0, total: null })).toBe('Jeszcze nieoddany')
    expect(progressText(sheet)).toBe('W trakcie: 4 z 10 zadań, 3 dobrze')
    const result = { id: 7, points: 31, max_points: 50 }
    expect(progressText({ ...work, kind: 'arkusz', result })).toBe('Wynik: 31 z 50 pkt (62%)')
  })

  it('przy wybranych zadaniach prowadzi do pierwszego niezrobionego', () => {
    const tasks = [
      { id: 5, number: '3.1', done: true, correct: true },
      { id: 8, number: '3.4', done: false, correct: false },
    ]
    expect(homeworkLink({ ...work, kind: 'zadania', tasks })).toMatchObject({
      name: 'practice-task',
      params: { topic: 'logarytmy', taskId: 8 },
    })
  })

  it('nie prowadzi do rzeczy, której już nie ma', () => {
    expect(homeworkLink({ ...work, available: false })).toBeNull()
  })
})
