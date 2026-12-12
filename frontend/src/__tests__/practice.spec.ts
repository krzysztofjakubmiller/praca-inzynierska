import { afterEach, describe, expect, it, vi } from 'vitest'
import {
  checkSolution,
  nextInTopic,
  setTaskOrder,
  taskOrder,
  nextReview,
  randomTask,
  rateSolution,
  Rejected,
  isShortContent,
  splitInstructions,
  taskNumber,
  taskSource,
  type PracticeTask,
} from '@/practice'

const TASK: PracticeTask = {
  id: 7,
  exam: 'matura-podstawowa',
  topic: 'logarytmy',
  topic_name: 'Logarytmy',
  topic_number: 3,
  number_in_topic: 1,
  source: 'Maj',
  year: 2024,
  formula: 2023,
  number: 5,
  subnumber: null,
  max_points: 1,
  content: 'Liczba $\\log_2 8$ jest równa',
  answer_format: 'wielokrotny-wybor',
  choices: { A: '$1$', B: '$2$', C: '$3$', D: '$4$' },
  connector: null,
  figures: null,
}

function answer(status: number, body?: unknown) {
  const text = body === undefined ? null : JSON.stringify(body)
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response(text, { status })))
}

afterEach(() => {
  vi.unstubAllGlobals()
  localStorage.clear()
})

describe('practice api', () => {
  it('asks for the next task of a topic with the session cookie and the access password', async () => {
    localStorage.setItem('haslo-dostepu', 'sekret')
    answer(200, { task: TASK, left: 3 })

    await expect(
      nextInTopic('matura-podstawowa', 'logarytmy', [], [], 'losowo', null),
    ).resolves.toEqual({ task: TASK, left: 3 })
    expect(fetch).toHaveBeenCalledWith(
      '/api/practice/topic/matura-podstawowa/logarytmy/next?order=losowo',
      {
        method: 'GET',
        body: undefined,
        credentials: 'include',
        headers: { Authorization: 'Bearer sekret', 'Content-Type': 'application/json' },
      },
    )
  })

  it('sends the chosen answer with the mode', async () => {
    answer(200, { id: 3, points: 1, max_points: 1, answer: 'C' })

    await checkSolution(7, 'cwiczenie', { answer: 'C' })

    const [url, init] = vi.mocked(fetch).mock.calls[0]!
    expect(url).toBe('/api/practice/tasks/7/solution')
    expect(JSON.parse(init!.body as string)).toEqual({ mode: 'cwiczenie', answer: 'C' })
  })

  it('lists the recently skipped tasks and the chosen filters', async () => {
    answer(200, { task: null, left: 0 })

    await nextInTopic(
      'matura-podstawowa',
      'stereometria',
      [4, 9],
      ['walec', 'stozek'],
      'losowo',
      null,
    )

    expect(vi.mocked(fetch).mock.calls[0]![0]).toBe(
      '/api/practice/topic/matura-podstawowa/stereometria/next' +
        '?skipped=4&skipped=9&filters=walec&filters=stozek&order=losowo',
    )
  })

  it('asks for the task after the finished one when going in order', async () => {
    answer(200, { task: null, left: 0 })

    await nextInTopic('matura-podstawowa', 'logarytmy', [], [], 'po-kolei', 12)

    expect(vi.mocked(fetch).mock.calls[0]![0]).toBe(
      '/api/practice/topic/matura-podstawowa/logarytmy/next?order=po-kolei&after=12',
    )
  })

  it('remembers the task order in the browser', () => {
    setTaskOrder('losowo')

    expect(taskOrder.value).toBe('losowo')
    expect(localStorage.getItem('kolejnosc-zadan')).toBe('losowo')
  })

  it('returns when the rated task comes back', async () => {
    answer(200, { due: '2026-10-27T12:00:00+00:00', after_exam: false })

    await expect(rateSolution(3, 'sredni')).resolves.toEqual({
      due: '2026-10-27T12:00:00+00:00',
      after_exam: false,
    })
  })

  it('asks for reviews and random tasks with their filters', async () => {
    answer(200, { task: null, cards: 0, left_today: 0, limit: 20 })
    await nextReview('matura-podstawowa', true, [4], 'potegi')
    expect(vi.mocked(fetch).mock.calls[0]![0]).toBe(
      '/api/practice/reviews/matura-podstawowa/next?more=true&topic=potegi&skipped=4',
    )
    answer(200, { task: null, cards: 0 })
    await randomTask('matura-podstawowa', ['potegi', 'logarytmy'], [])

    expect(vi.mocked(fetch).mock.calls[0]![0]).toBe(
      '/api/practice/random/matura-podstawowa?topics=potegi&topics=logarytmy',
    )
  })

  it('passes the server messages and status on', async () => {
    answer(401, { detail: ['Nie zalogowano.'] })

    const error = await rateSolution(3, 'sredni').catch((caught) => caught)

    expect(error).toBeInstanceOf(Rejected)
    expect(error.status).toBe(401)
    expect(error.problems).toEqual(['Nie zalogowano.'])
  })

  it('throws a plain error when the server fails', async () => {
    answer(500)

    await expect(rateSolution(3, 'sredni')).rejects.toThrow('backend odpowiedział kodem 500')
  })
})

describe('taskSource', () => {
  it('names the session, year and number', () => {
    expect(taskSource(TASK)).toBe('Maj 2024, zad. 5')
    expect(taskSource({ ...TASK, source: 'Próbny', number: 9, subnumber: 1 })).toBe(
      'Próbny 2024, zad. 9.1',
    )
  })

  it('marks only tasks from the 2015 formula', () => {
    expect(taskSource({ ...TASK, formula: 2015 })).toBe('Maj 2024, formuła 2015, zad. 5')
  })
})

describe('taskNumber', () => {
  it('joins the topic number and the position in the topic', () => {
    expect(taskNumber(3, 12)).toBe('3.12')
  })
})

describe('splitInstructions', () => {
  it('separates the CKE instruction from the description and the question', () => {
    const content =
      'Dana jest prosta $y=2x$.\nDokończ zdanie. Wybierz właściwą odpowiedź spośród podanych.\nLiczba $a$ jest równa'
    expect(splitInstructions(content)).toEqual([
      { text: 'Dana jest prosta $y=2x$.', instruction: false },
      {
        text: 'Dokończ zdanie. Wybierz właściwą odpowiedź spośród podanych.',
        instruction: true,
      },
      { text: 'Liczba $a$ jest równa', instruction: false },
    ])
  })

  it('leaves content without an instruction as one piece', () => {
    expect(splitInstructions('Oblicz $2+2$.')).toEqual([
      { text: 'Oblicz $2+2$.', instruction: false },
    ])
  })

  it('finds an instruction at the end', () => {
    expect(splitInstructions('Wykaż, że $a>0$.\nZapisz obliczenia.')).toEqual([
      { text: 'Wykaż, że $a>0$.', instruction: false },
      { text: 'Zapisz obliczenia.', instruction: true },
    ])
  })
})

describe('isShortContent', () => {
  it('counts only visible characters, without LaTeX commands and the CKE instruction', () => {
    const content =
      'Dokończ zdanie. Wybierz właściwą odpowiedź spośród podanych.\nLiczba $\\frac{5^{12}+5^{13}}{5^{12}}$ jest równa'
    expect(isShortContent(content)).toBe(true)
  })

  it('treats a task description as long', () => {
    const content =
      'Ciąg $(a_n)$ jest określony wzorem $a_n = 2n + 1$ dla każdej liczby naturalnej $n \\geq 1$. Oblicz sumę dwudziestu początkowych wyrazów tego ciągu.'
    expect(isShortContent(content)).toBe(false)
  })
})
