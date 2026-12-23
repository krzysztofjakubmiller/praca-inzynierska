import { afterEach, describe, expect, it, vi } from 'vitest'
import { flushPromises, mount } from '@vue/test-utils'
import AiTutor from '../AiTutor.vue'
import type { ChatGrade, ChatMessage } from '@/practice'

vi.mock('@/mathKeyboard', () => ({
  loadMathLive: () => Promise.resolve(),
  keyboardInside: () => Promise.resolve(),
}))
// jsdom nie ma createImageBitmap ani płótna, więc zdjęcie przechodzi bez zmniejszania.
vi.mock('@/photo', () => ({
  readPhoto: () =>
    Promise.resolve({
      picture: { image: 'ZmFrZQ==', image_type: 'image/jpeg' },
      preview: 'blob:zdjecie',
    }),
}))

// Odpowiedź backendu jako strumień zdarzeń SSE, tak jak przychodzi z /question.
function stream(...events: [string, object][]) {
  const text = events.map(([name, data]) => `event: ${name}\ndata: ${JSON.stringify(data)}\n\n`)
  return new Response(text.join(''), {
    status: 200,
    headers: { 'Content-Type': 'text/event-stream' },
  })
}

function serverAnswers(...responses: Response[]) {
  const fetch = vi.fn<typeof globalThis.fetch>()
  for (const response of responses) fetch.mockResolvedValueOnce(response)
  vi.stubGlobal('fetch', fetch)
  return fetch
}

async function askQuestion(wrapper: ReturnType<typeof mount>, text: string) {
  await wrapper.find('textarea').setValue(text)
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

const props = {
  taskId: 7,
  checked: false,
  about: 'Logarytmy · Maj 2024, zad. 5',
  board: () => Promise.resolve(null),
  grading: null,
}

const GRADE = {
  id: 3,
  points: 2,
  max_points: 3,
  answer: '$x = 3$',
  explanation: 'Brakuje sprawdzenia dziedziny.',
  reading: 'x = 3',
  request_id: 9,
}

async function sendPhoto(wrapper: ReturnType<typeof mount>) {
  const input = wrapper.find('input[type="file"]')
  Object.defineProperty(input.element, 'files', { value: [new File(['x'], 'kartka.jpg')] })
  await input.trigger('change')
  await flushPromises()
  await wrapper.find('form').trigger('submit')
  await flushPromises()
}

afterEach(() => vi.unstubAllGlobals())

describe('AiTutor', () => {
  it('asks about a theory exercise at its own address', async () => {
    const fetch = serverAnswers(stream(['delta', { text: 'Policz deltę.' }], ['done', { request_id: 1 }]))
    const key = 'matura-podstawowa/funkcja-kwadratowa/nierownosci-kwadratowe/1'
    const wrapper = mount(AiTutor, { props: { ...props, taskId: key } })

    await askQuestion(wrapper, 'Od czego zacząć?')

    expect(fetch.mock.calls[0]![0]).toBe(`/api/theory/exercises/${key}/question`)
    expect(wrapper.text()).toContain('Policz deltę.')
  })

  it('glues the streamed pieces and sends the whole conversation', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Zapisz 4 ' }], ['delta', { text: 'jako potęgę.' }], [
        'done',
        { request_id: 1 },
      ]),
      stream(['delta', { text: 'Tak, teraz odejmij.' }], ['done', { request_id: 2 }]),
    )
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')
    await askQuestion(wrapper, 'To 2 do kwadratu?')

    expect(JSON.parse(fetch.mock.calls[1]![1]!.body as string)).toEqual({
      messages: [
        { role: 'user', content: 'Od czego zacząć?' },
        { role: 'assistant', content: 'Zapisz 4 jako potęgę.' },
        { role: 'user', content: 'To 2 do kwadratu?' },
      ],
      checked: false,
      strong: false,
    })
    expect(wrapper.text()).toContain('Tak, teraz odejmij.')
    expect(wrapper.text()).not.toContain('Odczyt się nie zgadza?')
    expect(wrapper.text()).not.toContain('To już wszystko?')
  })

  it('keeps a broken answer out of the history and lets the student retry', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Zatrzymajmy' }], ['error', { message: 'Konduktor przerwał.' }]),
      stream(['delta', { text: 'Pomyśl o potęgach dwójki.' }], ['done', { request_id: 3 }]),
    )
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')
    expect(wrapper.text()).toContain('Konduktor przerwał.')
    await wrapper.findAll('button').find((found) => found.text() === 'Spróbuj ponownie')!.trigger('click')
    await flushPromises()

    expect(JSON.parse(fetch.mock.calls[1]![1]!.body as string).messages).toEqual([
      { role: 'user', content: 'Od czego zacząć?' },
    ])
    expect(wrapper.text()).toContain('Pomyśl o potęgach dwójki.')
    expect(wrapper.text()).not.toContain('Zatrzymajmy')
  })

  it('treats a stream that ends without "done" as broken', async () => {
    serverAnswers(stream(['delta', { text: 'Zatrzymajmy' }]))
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')

    expect(wrapper.text()).toContain('Połączenie się urwało')
  })

  it('asks about the help once, with a small link instead of buttons under every answer', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Zapisz 4 jako potęgę.' }], ['done', { request_id: 1 }]),
      stream(['delta', { text: 'Teraz odejmij.' }], ['done', { request_id: 2 }]),
      new Response('null', { status: 200 }),
    )
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')
    await askQuestion(wrapper, 'A potem?')
    expect(wrapper.text()).not.toContain('Pomogło')
    await wrapper.findAll('button').find((found) => found.text() === 'Jak poszło Konduktorowi?')!.trigger('click')
    await wrapper.findAll('button').find((found) => found.text() === 'Tak')!.trigger('click')
    await flushPromises()

    expect(fetch.mock.calls[2]![0]).toContain('/ai-requests/2/feedback')
    expect(wrapper.text()).toContain('Dzięki za ocenę.')
  })

  it('says the daily limit is over without offering a retry', async () => {
    serverAnswers(new Response(JSON.stringify({ detail: ['Limit.'] }), { status: 429 }))
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')

    expect(wrapper.text()).toContain('limit pytań do AI się skończył')
    expect(wrapper.text()).not.toContain('Spróbuj ponownie')
  })

  it('says AI is down and offers a retry', async () => {
    serverAnswers(new Response(JSON.stringify({ detail: ['Niedostępne.'] }), { status: 503 }))
    const wrapper = mount(AiTutor, { props })

    await askQuestion(wrapper, 'Od czego zacząć?')

    expect(wrapper.text()).toContain('Usługi AI chwilowo nie działają')
    expect(wrapper.text()).toContain('Spróbuj ponownie')
  })

  it('reminds about the difficulty rating after the answer was checked', async () => {
    serverAnswers(stream(['delta', { text: 'Bo to 5/3.' }], ['done', { request_id: 1 }]))
    const wrapper = mount(AiTutor, { props: { ...props, checked: true } })

    expect(wrapper.text()).not.toContain('To już wszystko?')
    await askQuestion(wrapper, 'Czemu nie −1?')

    expect(wrapper.text()).toContain('To już wszystko?')
  })

  it('grades a photo after a wrong open answer and keeps the best attempt on the same solution', async () => {
    const fetch = serverAnswers(new Response(JSON.stringify(GRADE), { status: 200 }))
    const grading = { solutionId: 3, mode: 'cwiczenie' as const, answers: ['5'] }
    const wrapper = mount(AiTutor, { props: { ...props, checked: true, grading } })

    await sendPhoto(wrapper)

    expect(fetch).toHaveBeenCalledTimes(1)
    expect(fetch.mock.calls[0]![0]).toContain('/tasks/7/grade')
    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string)).toEqual({
      mode: 'cwiczenie',
      answers: ['5'],
      solution_id: 3,
      strong: false,
      image: 'ZmFrZQ==',
      image_type: 'image/jpeg',
    })
    expect(wrapper.emitted('graded')).toEqual([[GRADE]])
    expect(wrapper.text()).toContain('Ocena: 2 z 3 pkt. Brakuje sprawdzenia dziedziny.')
  })

  it('takes a solution written in the chat and grades it after the missing answers', async () => {
    serverAnswers()
    const gradeChat = vi
      .fn<(messages: ChatMessage[]) => Promise<ChatGrade>>()
      .mockResolvedValueOnce({ question: 'Ile wynosi pole?' })
      .mockResolvedValueOnce({ ...GRADE, points: 3, explanation: 'Dobrze.' })
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const board = vi.fn<() => Promise<null>>().mockResolvedValue(null)
    const wrapper = mount(AiTutor, { props: { ...props, board, gradeChat } })
    const button = (name: string) => wrapper.findAll('button').find((found) => found.text() === name)

    await button('Napiszę rozwiązanie do oceny')!.trigger('click')
    expect(wrapper.text()).toContain('więc masz jedną próbę')
    expect(wrapper.find('input[type="file"]').exists()).toBe(false)
    expect(button('Nie wiem')).toBeUndefined()

    await askQuestion(wrapper, 'Boki mają 7 i 3.')
    expect(wrapper.text()).toContain('Ile wynosi pole?')
    expect(button('Nie wiem')).toBeDefined()
    await askQuestion(wrapper, '21')

    expect(gradeChat.mock.calls[1]![0]).toEqual([
      { role: 'user', content: 'Boki mają 7 i 3.' },
      { role: 'assistant', content: 'Ile wynosi pole?' },
      { role: 'user', content: '21' },
    ])
    expect(board).not.toHaveBeenCalled()
    expect(wrapper.text()).toContain('Ocena: 3 z 3 pkt. Dobrze.')
    expect(button('Jeszcze nie oddaję odpowiedzi')).toBeUndefined()
  })

  it('goes back to hints when the student does not want to hand in yet', async () => {
    const fetch = serverAnswers(stream(['delta', { text: 'Zacznij od boku.' }], ['done', { request_id: 1 }]))
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const gradeChat = vi.fn<(messages: ChatMessage[]) => Promise<ChatGrade>>()
    const wrapper = mount(AiTutor, { props: { ...props, gradeChat } })
    const button = (name: string) => wrapper.findAll('button').find((found) => found.text() === name)

    await button('Napiszę rozwiązanie do oceny')!.trigger('click')
    await button('Jeszcze nie oddaję odpowiedzi')!.trigger('click')
    await askQuestion(wrapper, 'Jak zacząć?')

    expect(gradeChat).not.toHaveBeenCalled()
    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string).messages).toEqual([
      { role: 'user', content: 'Jak zacząć?' },
    ])
  })

  it('opens the ordinary chat with photos after an unfinished hand-in', async () => {
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const gradeChat = vi.fn<(messages: ChatMessage[]) => Promise<ChatGrade>>()
    const wrapper = mount(AiTutor, { props: { ...props, gradeChat } })
    const tutor = wrapper.vm as unknown as { open: () => void; startAnswer: () => void }

    tutor.startAnswer()
    await flushPromises()
    expect(wrapper.find('input[type="file"]').exists()).toBe(false)
    expect(wrapper.text()).toContain('Napisz własnymi słowami')

    tutor.open()
    await flushPromises()
    expect(wrapper.findAll('input[type="file"]')).toHaveLength(2)
    expect(wrapper.text()).not.toContain('Napisz własnymi słowami')
  })

  it('asks for the solution once and without the greeting when nothing was said before', async () => {
    serverAnswers()
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const gradeChat = vi.fn<(messages: ChatMessage[]) => Promise<ChatGrade>>()
    const wrapper = mount(AiTutor, { props: { ...props, gradeChat } })
    const button = (name: string) => wrapper.findAll('button').find((found) => found.text() === name)
    const messages = () => wrapper.findAll('.ai-tutor__message').map((message) => message.text())

    expect(messages()[0]).toContain('Napisz, czego nie rozumiesz')
    for (let i = 0; i < 2; i++) {
      await button('Napiszę rozwiązanie do oceny')!.trigger('click')
      expect(messages()).toEqual([expect.stringContaining('Napisz własnymi słowami')])
      await button('Jeszcze nie oddaję odpowiedzi')!.trigger('click')
      expect(messages()).toEqual([expect.stringContaining('Napisz, czego nie rozumiesz')])
    }
  })

  it('keeps the earlier conversation when the student starts handing in the solution', async () => {
    serverAnswers(stream(['delta', { text: 'Zacznij od boku.' }], ['done', { request_id: 1 }]))
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const gradeChat = vi.fn<(messages: ChatMessage[]) => Promise<ChatGrade>>()
    const wrapper = mount(AiTutor, { props: { ...props, gradeChat } })
    const button = (name: string) => wrapper.findAll('button').find((found) => found.text() === name)

    await askQuestion(wrapper, 'Jak zacząć?')
    expect(button('Co dalej?')).toBeDefined()
    await button('Napiszę rozwiązanie do oceny')!.trigger('click')

    const messages = wrapper.findAll('.ai-tutor__message').map((message) => message.text())
    expect(messages).toEqual([
      expect.stringContaining('Napisz, czego nie rozumiesz'),
      'Jak zacząć?',
      'Zacznij od boku.',
      expect.stringContaining('Napisz własnymi słowami'),
    ])
  })

  it('does not offer the next step when the task already has points', async () => {
    serverAnswers(stream(['delta', { text: 'Wszystko się zgadza.' }], ['done', { request_id: 1 }]))
    const wrapper = mount(AiTutor, { props: { ...props, checked: true } })

    await askQuestion(wrapper, 'Czy mam dobrze?')

    const names = wrapper.findAll('.ai-tutor__chip').map((chip) => chip.text())
    expect(names).toEqual(['Prościej', 'Pokaż podobny przykład'])
  })

  it('grades a photo of a variant with the numbers the student saw', async () => {
    const fetch = serverAnswers(new Response(JSON.stringify(GRADE), { status: 200 }))
    const grading = { solutionId: null, mode: 'cwiczenie' as const, answers: [] }
    const variant = { a: 4, b: 3 }
    const wrapper = mount(AiTutor, { props: { ...props, checked: true, grading, variant } })

    await sendPhoto(wrapper)

    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string)).toMatchObject({ variant })
  })

  it('sends a changed board with the question, without grading when nothing is graded', async () => {
    const fetch = serverAnswers(stream(['delta', { text: 'Widzę błąd w drugiej linii.' }], ['done', { request_id: 1 }]))
    const board = () => Promise.resolve({ image: 'dGFibGljYQ==', image_type: 'image/png' as const })
    const wrapper = mount(AiTutor, { props: { ...props, board } })

    await askQuestion(wrapper, 'Co mam źle?')

    expect(fetch.mock.calls[0]![0]).toContain('/tasks/7/question')
    expect(JSON.parse(fetch.mock.calls[0]![1]!.body as string)).toMatchObject({
      image: 'dGFibGljYQ==',
      image_type: 'image/png',
    })
    expect(wrapper.text()).toContain('Dołączona tablica')
  })

  it('sends only the end of a long conversation, because the server takes 20 messages', async () => {
    const fetch = serverAnswers(
      ...Array.from({ length: 12 }, (_, i) =>
        stream(['delta', { text: `Odpowiedź ${i}` }], ['done', { request_id: i }]),
      ),
    )
    const wrapper = mount(AiTutor, { props })

    for (let i = 0; i < 12; i++) await askQuestion(wrapper, `Pytanie ${i}`)

    const { messages } = JSON.parse(fetch.mock.calls[11]![1]!.body as string)
    expect(messages).toHaveLength(19)
    expect(messages[0]).toEqual({ role: 'user', content: 'Pytanie 2' })
    expect(messages[18]).toEqual({ role: 'user', content: 'Pytanie 11' })
  })

  it('keeps a note about an earlier board in the history, so the tutor knows it saw one', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Widzę 2137.' }], ['done', { request_id: 1 }]),
      stream(['delta', { text: 'To liczba z tablicy.' }], ['done', { request_id: 2 }]),
    )
    const picture = { image: 'dGFibGljYQ==', image_type: 'image/png' as const }
    const board = vi
      .fn<() => Promise<typeof picture | null>>()
      .mockResolvedValueOnce(picture)
      .mockResolvedValue(null)
    const wrapper = mount(AiTutor, { props: { ...props, board } })

    await askQuestion(wrapper, 'Co jest na tablicy?')
    await askQuestion(wrapper, 'Co znaczy ta liczba?')

    const second = JSON.parse(fetch.mock.calls[1]![1]!.body as string)
    expect(second.image).toBeUndefined()
    expect(second.messages[0].content).toBe('(Dołączony obraz tablicy.)\nCo jest na tablicy?')
  })

  it('asks the stronger model again when the board was misread, and keeps it for the rest', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Widzę r = 12.' }], ['done', { request_id: 1 }]),
      stream(['delta', { text: 'Widzę r = √12.' }], ['done', { request_id: 2 }]),
      stream(['delta', { text: 'Teraz policz pole.' }], ['done', { request_id: 3 }]),
    )
    const picture = { image: 'dGFibGljYQ==', image_type: 'image/png' as const }
    const board = vi
      .fn<() => Promise<typeof picture | null>>()
      .mockResolvedValueOnce(picture)
      .mockResolvedValue(null)
    const wrapper = mount(AiTutor, { props: { ...props, board } })

    await askQuestion(wrapper, 'Co mam na tablicy?')
    await wrapper.findAll('button').find((found) => found.text() === 'Przeczytaj jeszcze raz, dokładniej')!.trigger('click')
    await flushPromises()

    const again = JSON.parse(fetch.mock.calls[1]![1]!.body as string)
    expect(again).toMatchObject({ strong: true, image: 'dGFibGljYQ==' })
    expect(again.messages).toEqual([
      { role: 'user', content: '(Dołączony obraz tablicy.)\nCo mam na tablicy?' },
    ])
    expect(wrapper.text()).toContain('Widzę r = √12.')
    expect(wrapper.text()).not.toContain('Widzę r = 12.')
    expect(wrapper.text()).not.toContain('Odczyt się nie zgadza?')

    await askQuestion(wrapper, 'A dalej?')
    expect(JSON.parse(fetch.mock.calls[2]![1]!.body as string).strong).toBe(true)
  })

  it('grades the misread photo again with the stronger model', async () => {
    const fetch = serverAnswers(
      new Response(JSON.stringify(GRADE), { status: 200 }),
      stream(['delta', { text: 'Widzę x = 8.' }], ['done', { request_id: 1 }]),
      new Response(JSON.stringify({ ...GRADE, points: 3, explanation: 'Dobrze.' }), { status: 200 }),
      stream(['delta', { text: 'Widzę x = 3.' }], ['done', { request_id: 2 }]),
    )
    const grading = { solutionId: 3, mode: 'cwiczenie' as const, answers: ['5'] }
    const wrapper = mount(AiTutor, { props: { ...props, checked: true, grading } })

    await wrapper.find('textarea').setValue('Gdzie błąd?')
    await sendPhoto(wrapper)
    await wrapper.findAll('button').find((found) => found.text() === 'Przeczytaj jeszcze raz, dokładniej')!.trigger('click')
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(4)
    expect(JSON.parse(fetch.mock.calls[2]![1]!.body as string)).toMatchObject({
      strong: true,
      solution_id: 3,
      image: 'ZmFrZQ==',
    })
    expect(fetch.mock.calls[3]![0]).toContain('/tasks/7/question')
    expect(wrapper.text()).toContain('Ocena: 3 z 3 pkt. Dobrze.')
    expect(wrapper.text()).not.toContain('Brakuje sprawdzenia dziedziny.')
    expect(wrapper.text()).toContain('Widzę x = 3.')
    expect(wrapper.text()).not.toContain('Widzę x = 8.')
  })

  it('sends a photo picked next to the task without any typing', async () => {
    const fetch = serverAnswers(stream(['chunk', { text: 'Dobrze.' }], ['done', { request_id: 1 }]))
    HTMLDialogElement.prototype.showModal = vi.fn<() => void>()
    const wrapper = mount(AiTutor, { props })

    wrapper.vm.sendPhoto({
      picture: { image: 'ZmFrZQ==', image_type: 'image/jpeg' },
      preview: 'blob:zdjecie',
    })
    await flushPromises()

    const body = JSON.parse(fetch.mock.calls[0]![1]!.body as string)
    expect(body.image).toBe('ZmFrZQ==')
    expect(body.messages.at(-1).content).toContain('Sprawdź moje rozwiązanie na zdjęciu.')
    expect(wrapper.find('.ai-tutor__photo').attributes('src')).toBe('blob:zdjecie')
  })

  it('sends a ready message with one tap and offers the next ones after the answer', async () => {
    const fetch = serverAnswers(
      stream(['delta', { text: 'Szukamy x.' }], ['done', { request_id: 1 }]),
      stream(['delta', { text: 'Szukamy liczby.' }], ['done', { request_id: 2 }]),
    )
    const wrapper = mount(AiTutor, { props: { ...props, card: true, notes: true } })
    const ready = () => wrapper.findAll('.ai-tutor__chip').map((chip) => chip.text())
    expect(ready()).toEqual([
      'Nie wiem, jak zacząć',
      'Nie umiem tego tematu',
      'Pokaż wzór w kartach',
    ])

    await wrapper.find('.ai-tutor__chip').trigger('click')
    await flushPromises()
    expect(ready()).toEqual([
      'Prościej',
      'Pokaż wzór w kartach',
      'Pokaż podobny przykład',
      'Co dalej?',
    ])

    await wrapper.find('.ai-tutor__chip').trigger('click')
    await flushPromises()
    expect(JSON.parse(fetch.mock.calls[1]![1]!.body as string).messages).toEqual([
      { role: 'user', content: 'Nie wiem, jak zacząć' },
      { role: 'assistant', content: 'Szukamy x.' },
      { role: 'user', content: 'Prościej' },
    ])
  })

  it('sends a ready message once and keeps the typed draft', async () => {
    const fetch = serverAnswers(stream(['delta', { text: 'Szukamy x.' }], ['done', { request_id: 1 }]))
    const wrapper = mount(AiTutor, { props })
    await wrapper.find('textarea').setValue('Czy to jest')

    const chip = wrapper.find('.ai-tutor__chip')
    await Promise.all([chip.trigger('click'), chip.trigger('click')])
    await flushPromises()

    expect(fetch).toHaveBeenCalledTimes(1)
    expect((wrapper.find('textarea').element as HTMLTextAreaElement).value).toBe('Czy to jest')
  })

  it('does not offer the formula card or the note where there is none', () => {
    const wrapper = mount(AiTutor, { props: { ...props, checked: true } })

    expect(wrapper.findAll('.ai-tutor__chip').map((chip) => chip.text())).toEqual([
      'Wytłumacz od początku',
    ])
  })
})
