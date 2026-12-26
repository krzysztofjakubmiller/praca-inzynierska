import { describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import router from '@/router'
import SheetPrintView from '@/views/SheetPrintView.vue'
import { profile, type Profile } from '@/profile'
import { withChoice, withMatching, withTrueFalse, type PracticeTask } from '@/practice'
import {
  canCheck,
  elapsedSeconds,
  formatTime,
  handInBody,
  isAnswered,
  keyText,
  liveScore,
  openTask,
  formatPace,
  pacePercent,
  countPause,
  pause,
  pauseAt,
  planLead,
  restoreProgress,
  resume,
  scoreGroups,
  sheetNumbers,
  sheetTitle,
  startProgress,
  type Sheet,
  type SheetResultTask,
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
  tasks: [task(1), open].map((item) => ({ ...item, studied: false })),
}

const SECOND = 1000

it.each([true, false])('drukuje zestaw bez klucza (podgląd szkicu: %s)', async (draft) => {
  const key = 'zestaw-1-dom'
  const fetcher = vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(
    draft ? { sheet, answers: sheet.tasks.map(task => ({ task_id: task.id, key: 'B' })) } : sheet,
  )))
  vi.stubGlobal('fetch', fetcher)
  const print = vi.spyOn(window, 'print').mockImplementation(() => {})
  const wrapper = mount(SheetPrintView, {
    props: { exam: 'matura-podstawowa', sheetKey: key, ...(draft ? { previewId: '1', edition: 'dom' } : {}) },
    global: { plugins: [router], stubs: { MathText: true, RouterLink: true } },
  })
  try {
    await flushPromises()
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      draft ? '/api/panel/sheet-compositions/1/preview/dom' : '/api/sheets/matura-podstawowa/' + key,
    ])
    expect(wrapper.findAll('article')).toHaveLength(2)
    expect(wrapper.find('.print-sheet__key').exists()).toBe(false)
    expect(wrapper.findAll('details.no-print')).toHaveLength(draft ? 2 : 0)
    const boxes = wrapper.findAll('input[type="checkbox"]')
    expect(boxes).toHaveLength(draft ? 2 : 1)
    const toggle = boxes[0]!
    const color = boxes[boxes.length - 1]!
    expect(wrapper.find('.print-sheet--color').exists()).toBe(false)
    await color.setValue(true)
    expect(wrapper.find('.print-sheet--color').exists()).toBe(true)
    if (draft) await toggle.setValue(true)
    expect(wrapper.findAll('.print-sheet__key tbody tr')).toHaveLength(draft ? 2 : 0)
    if (draft) await toggle.setValue(false)
    expect(wrapper.find('.print-sheet__key').exists()).toBe(false)
    await wrapper.get('button').trigger('click')
    expect(print).toHaveBeenCalledOnce()
  } finally {
    wrapper.unmount()
    print.mockRestore()
    vi.unstubAllGlobals()
  }
})

it('korepetytor drukuje arkusz z kluczem bez hasła panelu', async () => {
  profile.value = { is_tutor: true } as Profile
  const keys = sheet.tasks.map((item) => ({ task_id: item.id, key: 'B' }))
  const fetcher = vi.fn<typeof fetch>().mockImplementation(async (url) =>
    new Response(JSON.stringify(String(url).endsWith('/answers') ? keys : sheet)),
  )
  vi.stubGlobal('fetch', fetcher)
  const wrapper = mount(SheetPrintView, {
    props: { exam: 'matura-podstawowa', sheetKey: sheet.key },
    global: { plugins: [router], stubs: { MathText: true, RouterLink: true } },
  })
  try {
    await flushPromises()
    expect(fetcher.mock.calls.map(([url]) => url)).toEqual([
      `/api/sheets/matura-podstawowa/${sheet.key}`,
      `/api/tutor/sheets/matura-podstawowa/${sheet.key}/answers`,
    ])
    expect(wrapper.text()).toContain('Klucz odpowiedzi na końcu')
    expect(wrapper.find('.print-sheet__key').exists()).toBe(false)
    await wrapper.get('input[type="checkbox"]').setValue(true)
    expect(wrapper.findAll('.print-sheet__key tbody tr')).toHaveLength(2)
  } finally {
    wrapper.unmount()
    vi.unstubAllGlobals()
    profile.value = null
  }
})

it('mieści na stronie nagłówek z pierwszym zadaniem i zadanie z dużymi rysunkami', async () => {
  const MILLIMETRE = 96 / 25.4
  const twoTasks = { ...sheet, tasks: [task(1), task(2)].map((item) => ({ ...item, studied: false })) }
  vi.stubGlobal('fetch', vi.fn<typeof fetch>().mockResolvedValue(new Response(JSON.stringify(twoTasks))))
  // Nagłówek ma 45 mm, treść pierwszego zadania 215 mm, a drugiego 300 mm przy pełnych rysunkach.
  const measure = vi
    .spyOn(HTMLElement.prototype, 'getBoundingClientRect')
    .mockImplementation(function (this: HTMLElement) {
      const scale = Number(this.style.getPropertyValue('--figure-scale') || 1)
      const height = this.id === 'zadanie-1' ? 215 + 20 : 300 * scale + 20
      return new DOMRect(0, this.id === 'zadanie-1' ? 45 * MILLIMETRE : 0, 0, height * MILLIMETRE)
    })
  const wrapper = mount(SheetPrintView, {
    props: { exam: 'matura-podstawowa', sheetKey: sheet.key },
    global: { plugins: [router], stubs: { MathText: true, RouterLink: true } },
  })
  try {
    await flushPromises()
    const [first, second] = wrapper.findAll<HTMLElement>('article')
    expect(first!.find('.print-sheet__space').exists()).toBe(false)
    expect(first!.element.style.getPropertyValue('--figure-scale')).toBe('')
    const scale = Number(second!.element.style.getPropertyValue('--figure-scale'))
    expect(300 * scale).toBeLessThanOrEqual(262)
    expect(300 * scale).toBeGreaterThan(250)
    expect(wrapper.get('main').classes()).not.toContain('print-sheet__paper--a4')
  } finally {
    wrapper.unmount()
    measure.mockRestore()
    vi.unstubAllGlobals()
  }
})

it('zegar cofnięty w trakcie arkusza nie daje ujemnych czasów', () => {
  const progress = startProgress(sheet.tasks, 60 * SECOND)
  progress.pausedSeconds = -5
  const body = handInBody(sheet, progress, 20 * SECOND)
  expect(body.answers[0]!.seconds).toBe(0)
  expect(body.paused_seconds).toBe(0)
})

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
    expect(sheetTitle({ ...sheet, variant_number: 2 })).toBe('Maj 2025, wariant 2')
    expect(sheetTitle({ ...sheet, variant_number: 0 })).toBe('Maj 2025, usunięty wariant')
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
  it('cofa zegar do ostatniego ruchu, a na prośbę dolicza ten czas z powrotem', () => {
    const progress = startProgress(sheet.tasks, 0)
    pauseAt(progress, sheet.tasks, 60 * SECOND)
    expect(elapsedSeconds(progress, 5 * 3600 * SECOND)).toBe(60)
    expect(progress.given[1]!.seconds).toBe(60)

    countPause(progress)
    openTask(progress, sheet.tasks, 1, 2000 * SECOND)
    expect(progress.given[1]!.seconds).toBe(2000)
    expect(elapsedSeconds(progress, 2000 * SECOND)).toBe(2000)

    // Ostatni ruch sprzed wejścia do zadania nie daje ujemnego czasu.
    pauseAt(progress, sheet.tasks, 1500 * SECOND)
    expect(progress.given[2]!.seconds).toBe(0)
  })

  it('odtwarza arkusz z serwera z czasem sprawdzonych zadań', () => {
    const checked = { id: 5, points: 1, max_points: 1, answer: 'B' }
    const progress = restoreProgress(sheet.tasks, {
      attempt_id: 9,
      started_at: '2026-12-19T10:00:00Z',
      last_at: '2026-12-19T15:00:00Z',
      solutions: [{ task_id: 1, answer: 'B', answers: null, seconds: 90, checked }],
    })

    expect(progress.attemptId).toBe(9)
    expect(progress.given[1]).toMatchObject({ answer: 'B', seconds: 90, checked })
    expect(progress.current).toBe(1)
    expect(elapsedSeconds(progress, Date.parse('2026-12-26T10:00:00Z'))).toBe(90)
  })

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

it('sprawdza zadanie z jednym z kilku wyników, ale bez nieczytelnego wpisu', () => {
  const two = { ...open, results: [...open.results!, ...open.results!] }
  const given = { answer: '', answers: ['3', ''], readable: [true, null], seconds: 0 }

  expect(canCheck(two, given)).toBe(true)
  expect(canCheck(two, { ...given, answers: ['3', '4{'], readable: [true, false] })).toBe(false)
  expect(canCheck(two, { ...given, answers: ['', ''], readable: [null, null] })).toBe(false)
})

it('liczy do zrobionych każdą odpowiedź, a do poprawnych tylko ocenione zadania', () => {
  const proof = task(3, { answer_format: 'otwarte', choices: null, max_points: 3, results: [] })
  const tasks = [task(1), open, proof].map((item) => ({ ...item, studied: false }))
  const own = { ...sheet, key: 'zestaw-2-dom', tasks, points: 6, minutes: 18 }
  const progress = startProgress(tasks, 0)
  progress.given[3]!.seconds = 60
  expect(liveScore(own, progress)).toEqual({ done: 0, graded: 0, points: 0 })
  expect(planLead(own, progress, 0)).toBe(0)
  progress.given[1]!.answer = 'A'
  expect(liveScore(own, progress)).toEqual({ done: 1, graded: 0, points: 0 })
  progress.given[1]!.answer = ''

  const checked = { id: 1, answer: 'B', max_points: 2 }
  progress.given[2]!.checked = { ...checked, points: 1 }
  progress.given[3]!.checked = { ...checked, points: 0, max_points: 3 }
  expect(liveScore(own, progress)).toEqual({ done: 5, graded: 2, points: 1 })

  // 5 pkt po 3 minuty to 15 minut planu.
  expect(pacePercent(own, 5, 10 * 60)).toBe(50)
  expect(pacePercent(own, 5, 20 * 60)).toBe(-25)
  expect(planLead(own, progress, 10 * 60 * SECOND)).toBe(5 * 60)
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

describe('scoreGroups', () => {
  function done(topic: string, points: number, max: number, studied: boolean): SheetResultTask {
    return {
      solution_id: 1,
      task_id: 1,
      topic,
      topic_name: topic,
      studied,
      number: 1,
      subnumber: null,
      answer_format: 'otwarte',
      content: '',
      choices: null,
      connector: null,
      figures: null,
      max_points: max,
      points,
      tutor_graded: false,
      photo: false,
      chat: false,
      told: false,
      can_reread: false,
      student_points: null,
      admin_points: null,
      answer: null,
      answers: null,
      key: '',
      variant: null,
      seconds: 0,
      solved_at: null,
      plan_seconds: 0,
      average_seconds: null,
      rating: null,
    in_reviews: false,
    }
  }

  it('dzieli tematy na przerabiane i nieprzerabiane, najsłabsze na górze', () => {
    const groups = scoreGroups([
      done('ciagi', 2, 2, true),
      done('potegi', 0, 1, true),
      done('ciagi', 1, 2, true),
      done('planimetria', 1, 4, false),
    ])

    expect(groups).toEqual([
      {
        title: 'Tematy już przerabiane',
        points: 3,
        max_points: 5,
        topics: [
          { name: 'potegi', points: 0, max_points: 1 },
          { name: 'ciagi', points: 3, max_points: 4 },
        ],
      },
      {
        title: 'Tematy jeszcze nieprzerabiane',
        points: 1,
        max_points: 4,
        topics: [{ name: 'planimetria', points: 1, max_points: 4 }],
      },
    ])
  })

  it('liczy ocenę admina przed oceną ucznia, a ucznia przed automatyczną', () => {
    const student = { ...done('ciagi', 0, 2, false), student_points: 1 }
    const admin = { ...done('potegi', 0, 2, false), student_points: 1, admin_points: 2 }

    expect(scoreGroups([student, admin])[0]!.points).toBe(3)
  })

  it('bez zaznaczonych tematów pokazuje jeden wykres', () => {
    expect(scoreGroups([done('ciagi', 1, 2, false)]).map((group) => group.title)).toEqual([
      'Wynik w tematach',
    ])
  })
})

describe('keyText', () => {
  it('przy zamkniętych rozdziela litery, a otwarte zostawia bez zmian', () => {
    expect(keyText({ answer_format: 'prawda-falsz', key: 'PFP' })).toBe('P, F, P')
    expect(keyText({ answer_format: 'otwarte', key: '$x = 3$' })).toBe('$x = 3$')
  })
})

it('shows the pace as a difference from the plan', () => {
  expect([40, 0, -30, 5000].map(formatPace)).toEqual(['+40%', '0%', '−30%', '>900%'])
})
