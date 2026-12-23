import { describe, expect, it } from 'vitest'
import {
  dayText,
  deadlineText,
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

describe('dzień zajęć', () => {
  it.each([
    ['za tydzień, gdy zajęcia są dziś', 1, new Date(2026, 11, 29)],
    ['jutro', 2, new Date(2026, 11, 23)],
    ['w niedzielę', 6, new Date(2026, 11, 27)],
    ['w poniedziałek w następnym tygodniu', 0, new Date(2026, 11, 28)],
    ['w piątek tego samego tygodnia', 4, new Date(2026, 11, 25)],
  ])('%s', (_, weekday, expected) => {
    expect(nextLesson(weekday, TUESDAY)).toEqual(expected)
  })

  it('za dwa tygodnie wypada w ten sam dzień za 14 dni', () => {
    expect(nextLesson(1, TUESDAY, 1)).toEqual(new Date(2027, 0, 5))
  })

  it('wpisuje się w pole jako sama data', () => {
    expect(fieldValue(new Date(2027, 0, 5))).toBe('2027-01-05')
    expect(dayText('2027-01-05')).toBe('wtorek, 5 stycznia')
  })
})

describe('odliczanie dni', () => {
  it.each([
    ['2026-12-22', 'Na dziś', false],
    ['2026-12-23', 'Na jutro', false],
    ['2026-12-25', 'Zostało: 3 dni', false],
    ['2026-12-21', 'Po terminie: 1 dzień', true],
    ['2026-12-20', 'Po terminie: 2 dni', true],
  ])('praca na %s: %s', (due_at, text, overdue) => {
    expect(deadlineText({ ...work, due_at }, TUESDAY)).toBe(text)
    expect(isOverdue({ ...work, due_at }, TUESDAY)).toBe(overdue)
  })

  it('w dniu terminu praca nie jest zaległa do północy', () => {
    const friday = { ...work, due_at: '2026-12-25' }
    expect(isOverdue(friday, new Date(2026, 11, 25, 23, 59))).toBe(false)
    expect(isOverdue(friday, new Date(2026, 11, 26, 0, 0))).toBe(true)
  })

  it('zmiana czasu nie gubi dnia', () => {
    // 28 marca 2027 doba ma w Polsce 23 godziny.
    const now = new Date(2027, 2, 27, 12, 0)
    expect(deadlineText({ ...work, due_at: '2027-03-29' }, now)).toBe('Zostało: 2 dni')
  })

  it('milczy bez terminu i po zrobieniu', () => {
    expect(deadlineText(work, TUESDAY)).toBe('')
    const finished = { ...work, due_at: '2026-12-20', finished: true }
    expect(deadlineText(finished, TUESDAY)).toBe('')
    expect(isOverdue(finished, TUESDAY)).toBe(false)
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
    expect(progressText({ ...sheet, correct: null })).toBe('W trakcie: 4 z 10 zadań')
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
