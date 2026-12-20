import { mount } from '@vue/test-utils'
import { describe, expect, it } from 'vitest'
import SheetAnalysis from '@/components/sheet/SheetAnalysis.vue'
import type { SheetResult, SheetResultTask } from '@/sheets'

function task(number: number, topic: string, points: number, max: number): SheetResultTask {
  return {
    task_id: number,
    number,
    subnumber: null,
    topic,
    topic_name: topic,
    studied: false,
    points,
    max_points: max,
    student_points: null,
    admin_points: null,
    seconds: number * 60,
    plan_seconds: 120,
    solved_at: `2026-12-20T10:0${number}:00+00:00`,
  } as SheetResultTask
}

function analysis(tasks: SheetResultTask[]) {
  const result = {
    exam: 'e8',
    title: 'Maj + grudzień 2026',
    minutes: 125,
    used_seconds: 600,
    finished_at: '2026-12-20T10:10:00+00:00',
    max_points: tasks.reduce((sum, item) => sum + item.max_points, 0),
    tasks,
  } as SheetResult
  return mount(SheetAnalysis, { props: { result } })
}

describe('analiza po oddaniu arkusza', () => {
  it('zapala tyle pięter, ile jest punktów', () => {
    const page = analysis([task(1, 'Pola', 2, 3), task(2, 'Bryły', 0, 2)])

    expect(page.findAll('.city__floor')).toHaveLength(5)
    expect(page.findAll('.city__floor--lit')).toHaveLength(2)
  })

  it('dolicza punkty zaznaczonego tematu', async () => {
    const page = analysis([task(1, 'Pola', 2, 3), task(2, 'Bryły', 0, 2)])

    await page.get('input[value="Bryły"]').setValue(true)

    expect(page.get('.recover__score').text()).toBe('4 z 5 pkt, 80%')
  })

  it('układa kod biletu od ostatniego zadania', () => {
    const page = analysis([task(1, 'Pola', 1, 1), task(2, 'Pola', 1, 2), task(3, 'Bryły', 0, 1)])

    expect(page.findAll('.ticket__bar').map((bar) => bar.classes()[1])).toEqual([
      'ticket__bar--none',
      'ticket__bar--partial',
      'ticket__bar--full',
    ])
  })

  it('przy komplecie punktów nie pokazuje tematów do nadrobienia', () => {
    const page = analysis([task(1, 'Pola', 3, 3)])

    expect(page.find('.recover').exists()).toBe(false)
  })

  it('opisuje na wydruku wynik, mocne strony i tematy do nadrobienia', () => {
    const text = analysis([task(1, 'Pola', 3, 3), task(2, 'Bryły', 0, 2)])
      .get('.summary')
      .text()
      .replace(/\s+/g, ' ')

    expect(text).toContain('3 z 5 punktów, czyli 60%')
    expect(text).toContain('1 zadanie z 2 na komplet punktów. Bez żadnej straty: Pola.')
    expect(text).toContain('Bryły (2 pkt)')
    expect(text).toContain('byłoby 5 z 5 punktów, czyli 100%')
  })
})
