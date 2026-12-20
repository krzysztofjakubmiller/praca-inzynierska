import { describe, expect, it } from 'vitest'
import {
  clockArcs,
  hardestWin,
  longestStreak,
  longestTasks,
  lostPoints,
  quickTasks,
} from '@/sheetAnalysis'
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

const numbers = (tasks: SheetResultTask[]) => clockArcs(tasks, 1000).map((arc) => arc.task.number)

describe('analiza arkusza', () => {
  it('układa zadania na tarczy w kolejności rozwiązywania, bez odpowiedzi na końcu', () => {
    const tasks = [done(1, 2, 100, '10:30'), done(2, 0, 50, null), done(3, 1, 60, '10:10')]

    expect(numbers(tasks)).toEqual([3, 1, 2])
    expect(clockArcs(tasks, 1000).map((arc) => [arc.from, arc.to])).toEqual([
      [0, 0.06],
      [0.06, 0.16],
      [0.16, 0.21],
    ])
  })

  it('mieści na tarczy także arkusz dłuższy niż egzamin', () => {
    const arcs = clockArcs([done(1, 2, 150, '10:10'), done(2, 2, 50, '10:20')], 100)

    expect(arcs.map((arc) => arc.to)).toEqual([0.75, 1])
  })

  it('zostawia kolejność z arkusza, gdy wszystkie odpowiedzi zapisały się naraz', () => {
    expect(numbers([1, 2, 3].map((number) => done(number, 2, 10, '12:00')))).toEqual([1, 2, 3])
  })

  it('zbiera stracone punkty w tematach, od największej straty, z ręczną oceną', () => {
    const task = (number: number, topic: string, points: number, own: number | null = null) => ({
      ...done(number, points, 10, '12:00'),
      topic,
      topic_name: topic,
      student_points: own,
    })
    const tasks = [
      task(1, 'Pola', 1),
      task(2, 'Bryły', 0),
      task(3, 'Bryły', 1),
      task(4, 'Kąty', 0, 2),
    ]

    expect(lostPoints(tasks)).toEqual([
      { name: 'Bryły', lost: 3 },
      { name: 'Pola', lost: 1 },
    ])
  })

  it('do wyróżnień bierze tylko komplet punktów, a do najdłuższych każde zadanie', () => {
    const tasks = [
      done(1, 2, 40, '10:01'),
      done(2, 2, 900, '10:20'),
      done(3, 1, 10, '10:21'),
      done(4, 0, 1500, '10:50'),
      done(5, 2, 190, '10:55'),
    ]

    expect(longestStreak(tasks)).toBe(2)
    expect(quickTasks(tasks).map((task) => task.number)).toEqual([1, 5])
    expect(longestTasks(tasks).map((task) => task.number)).toEqual([4, 2, 5])
    expect(hardestWin(tasks)?.number).toBe(2)
  })

  it('nie pokazuje wyróżnień, gdy żadne zadanie nie ma kompletu punktów', () => {
    const tasks = [done(1, 1, 40, '10:01')]

    expect([longestStreak(tasks), hardestWin(tasks)]).toEqual([0, null])
    expect(quickTasks(tasks)).toEqual([])
  })
})
