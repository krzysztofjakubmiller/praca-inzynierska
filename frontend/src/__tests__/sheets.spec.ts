import { describe, expect, it } from 'vitest'
import { withChoice, withMatching, withTrueFalse, type PracticeTask } from '@/practice'
import {
  elapsedSeconds,
  formatTime,
  handInBody,
  isAnswered,
  openTask,
  pause,
  planLead,
  resume,
  sheetNumbers,
  sheetTitle,
  startProgress,
  type Sheet,
} from '@/sheets'

function task(id: number, changes: Partial<PracticeTask> = {}): PracticeTask {
  return {
    id,
    exam: 'matura-podstawowa',
    topic: 'logarytmy',
    topic_name: 'Logarytmy',
    topic_number: 3,
    number_in_topic: 1,
    source: 'Maj',
    year: 2025,
    formula: 2023,
    number: id,
    subnumber: null,
    max_points: 1,
    content: 'Treść',
    answer_format: 'wielokrotny-wybor',
    choices: { A: '1', B: '2', C: '3', D: '4' },
    connector: null,
    figures: null,
    ...changes,
  }
}

const open = task(2, {
  answer_format: 'otwarte',
  choices: null,
  max_points: 2,
  results: [{ kind: 'liczba' }],
})

const sheet: Sheet = {
  key: 'maj-2025-5-2023',
  source: 'Maj',
  year: 2025,
  month: 5,
  formula: 2023,
  minutes: 180,
  points: 50,
  full_points: 50,
  missing: [],
  check: null,
  tasks: [task(1), open].map((item) => ({ ...item, studied: false })),
}

const SECOND = 1000

describe('formatTime', () => {
  it('pisze minuty i sekundy, a od godziny także godziny', () => {
    expect(formatTime(75)).toBe('1:15')
    expect(formatTime(3725)).toBe('1:02:05')
    expect(formatTime(-5)).toBe('0:00')
  })
})

describe('sheetTitle', () => {
  it('przy próbnym dopisuje miesiąc, przy starej formule formułę', () => {
    expect(sheetTitle(sheet)).toBe('Maj 2025')
    expect(sheetTitle({ ...sheet, source: 'Próbny', month: 12, year: 2024 })).toBe(
      'Próbny grudzień 2024',
    )
    expect(sheetTitle({ ...sheet, formula: 2015 })).toBe('Maj 2025, formuła 2015')
    expect(sheetTitle({ ...sheet, check: 1 })).toBe('Arkusz sprawdzający 1')
  })
})

describe('sheetNumbers', () => {
  it('wstawia wycięte numery między zadania, a podpunkty zostawia w kolejności', () => {
    const tasks = [
      task(1),
      task(4, { number: 3, subnumber: 1 }),
      task(5, { number: 3, subnumber: 2 }),
    ]

    expect(sheetNumbers({ tasks, missing: [2] })).toEqual([
      { label: '1', index: 0 },
      { label: '2', index: null },
      { label: '3.1', index: 1 },
      { label: '3.2', index: 2 },
    ])
  })
})

describe('czas zadań', () => {
  it('liczy czas zadania przy każdym powrocie do niego', () => {
    const progress = startProgress(sheet.tasks, 0)
    openTask(progress, sheet.tasks, 1, 30 * SECOND)
    openTask(progress, sheet.tasks, 0, 100 * SECOND)
    openTask(progress, sheet.tasks, 1, 110 * SECOND)

    expect(progress.given[1]!.seconds).toBe(40)
    expect(progress.given[2]!.seconds).toBe(70)
  })

  it('nie liczy pauzy ani do zadania, ani do czasu arkusza', () => {
    const progress = startProgress(sheet.tasks, 0)
    pause(progress, sheet.tasks, 20 * SECOND)
    expect(elapsedSeconds(progress, 500 * SECOND)).toBe(20)
    resume(progress, 320 * SECOND)
    openTask(progress, sheet.tasks, 1, 330 * SECOND)

    expect(progress.given[1]!.seconds).toBe(30)
    expect(elapsedSeconds(progress, 330 * SECOND)).toBe(30)
  })
})

describe('isAnswered', () => {
  it('rozpoznaje pełną odpowiedź w każdym rodzaju zadania', () => {
    const given = startProgress(sheet.tasks, 0).given
    expect(isAnswered(sheet.tasks[0]!, given[1]!)).toBe(false)
    expect(isAnswered(sheet.tasks[0]!, { ...given[1]!, answer: 'B' })).toBe(true)
    const trueFalse = task(3, { answer_format: 'prawda-falsz', choices: { 1: 'a', 2: 'b' } })
    expect(isAnswered(trueFalse, { ...given[1]!, answer: 'P ' })).toBe(false)
    expect(isAnswered(trueFalse, { ...given[1]!, answer: 'PF' })).toBe(true)
    expect(isAnswered(open, { ...given[2]!, answers: ['3'] })).toBe(true)
    const proof = task(4, { answer_format: 'otwarte', choices: null, results: [] })
    expect(isAnswered(proof, { ...given[2]!, seconds: 0 })).toBe(false)
    expect(isAnswered(proof, { ...given[2]!, seconds: 12 })).toBe(true)
  })
})

describe('planLead', () => {
  it('porównuje plan zrobionych zadań z czasem, który minął', () => {
    const progress = startProgress(sheet.tasks, 0)
    progress.given[1]!.answer = 'B'
    // Plan to 180 minut na 50 pkt, czyli 216 s za punkt; zrobione zadanie za 1 pkt.
    expect(planLead(sheet, progress, 100 * SECOND)).toBe(116)
    expect(planLead(sheet, progress, 300 * SECOND)).toBe(-84)
  })
})

describe('handInBody', () => {
  it('wysyła nieodczytany wynik jako puste pole', () => {
    const progress = startProgress(sheet.tasks, 0)
    progress.given[2] = { answer: '', answers: ['3\\frac{'], readable: [false], seconds: 0 }

    const body = handInBody(sheet, progress, 50 * SECOND)

    expect(body.answers).toEqual([
      { task_id: 1, seconds: 50, answer: '' },
      { task_id: 2, seconds: 0, answers: [''] },
    ])
  })
})

describe('wybór odpowiedzi', () => {
  it('składa odpowiedź z kolejnych kliknięć', () => {
    expect(withTrueFalse('', 3, 1, 'F')).toBe(' F ')
    expect(withChoice(' ', 'dwa-wybory', 'D')).toBe(' D')
    expect(withChoice('B', 'wielokrotny-wybor', 'C')).toBe('C')
    expect(withMatching('A2', 'B')).toBe('B2')
  })
})
