import { describe, expect, it } from 'vitest'
import { fastestTask, hardestWin, longestStreak, paceStops } from '@/sheetAnalysis'
import type { SheetResultTask } from '@/sheets'

function done(number: number, points: number, seconds: number, time: string | null) {
  return {
    task_id: number,
    number,
    points,
    max_points: 2,
    seconds,
    plan_seconds: 200,
    solved_at: time && `2026-12-19T${time}:00+00:00`,
    student_points: null,
    admin_points: null,
  } as SheetResultTask
}

const numbers = (tasks: SheetResultTask[]) => paceStops(tasks).map((stop) => stop.task.number)

describe('analiza arkusza', () => {
  it('sumuje punkty i czas w kolejności rozwiązywania, bez odpowiedzi na końcu', () => {
    const tasks = [done(1, 2, 100, '10:30'), done(2, 0, 50, null), done(3, 1, 60, '10:10')]

    expect(numbers(tasks)).toEqual([3, 1, 2])
    expect(paceStops(tasks).map((stop) => [stop.seconds, stop.points])).toEqual([
      [60, 1],
      [160, 3],
      [210, 3],
    ])
  })

  it('zostawia kolejność z arkusza, gdy wszystkie odpowiedzi zapisały się naraz', () => {
    expect(numbers([1, 2, 3].map((number) => done(number, 2, 10, '12:00')))).toEqual([1, 2, 3])
  })

  it('wybiera serię, najszybsze i najbardziej wywalczone zadanie tylko z kompletem punktów', () => {
    const tasks = [
      done(1, 2, 40, '10:01'),
      done(2, 2, 900, '10:20'),
      done(3, 1, 10, '10:21'),
      done(4, 0, 1500, '10:50'),
      done(5, 2, 190, '10:55'),
    ]

    expect(longestStreak(tasks)).toBe(2)
    expect(fastestTask(tasks)?.number).toBe(1)
    expect(hardestWin(tasks)?.number).toBe(2)
  })

  it('nie pokazuje wyróżnień, gdy żadne zadanie nie ma kompletu punktów', () => {
    const tasks = [done(1, 1, 40, '10:01')]

    expect([longestStreak(tasks), fastestTask(tasks), hardestWin(tasks)]).toEqual([0, null, null])
  })
})
