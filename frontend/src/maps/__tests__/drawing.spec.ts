import { describe, it, expect } from 'vitest'

import { BASIC_MAP, E8_MAP, EXTENDED_MAP, TOPIC_MAPS } from '@/maps'
import { BASIC_DEMO_PROGRESS } from '@/maps/basic/demoProgress'
import { E8_DEMO_PROGRESS } from '@/maps/e8/demoProgress'
import { EXTENDED_DEMO_PROGRESS } from '@/maps/extended/demoProgress'
import { drawMap, type MapDrawing } from '@/maps/drawing'
import { measureLabel as measure } from './textWidth'

function overlapping(drawing: MapDrawing): string[] {
  return drawing.labels.filter((label) => label.overlaps).map((label) => label.id)
}

// Skręty ostrzejsze niż 45 stopni, jako „linia@punkt”.
function sharpTurns(drawing: MapDrawing): string[] {
  return drawing.lines.flatMap((line) =>
    line.points.slice(1, -1).flatMap((point, index) => {
      const before = line.points[index]!
      const after = line.points[index + 2]!
      const turn = Math.abs(
        Math.atan2(after.y - point.y, after.x - point.x) -
          Math.atan2(point.y - before.y, point.x - before.x),
      )
      const degrees = (Math.min(turn, 2 * Math.PI - turn) * 180) / Math.PI
      return degrees > 45.5 ? [`${line.id}@${index + 1}`] : []
    }),
  )
}

describe.each(TOPIC_MAPS)('drawing the map of $examId', (map) => {
  it('stands upright on a 390 px phone with every label inside the screen', () => {
    const drawing = drawMap(map, { width: 358, height: 680, measure })
    expect(drawing.orientation).toBe('portrait')
    expect(overlapping(drawing)).toEqual([])
    // Kilka pikseli od krawędzi, żeby napisów nie zasłaniał pasek przewijania.
    for (const { box } of drawing.labels) {
      expect(box.x).toBeGreaterThanOrEqual(4)
      expect(box.x + box.width).toBeLessThanOrEqual(358 - 4)
    }
  })

  // Kółko i „Kontynuuj” zabierają miejsce sąsiadom, więc każda stacja jest tu po kolei ostatnia.
  it.each([0, 1])(
    'keeps every name clear wherever the student stopped, with %i tasks waiting',
    { timeout: 30000 },
    (due) => {
      const ids = Object.keys(map.graph.stations)
      const recent = { attempts: 0, correct: 0 }
      const topics = Object.fromEntries(ids.map((id) => [id, { total: 10, done: 4, due, recent }]))
      const problems = ids.flatMap((lastStation) => {
        const progress = { topics, lastStation }
        const drawing = drawMap(map, { width: 358, height: 680, measure, progress })
        return overlapping(drawing).map((id) => `${id} przy ostatniej ${lastStation}`)
      })
      expect(problems).toEqual([])
    },
  )

  it('shortens the longest names only when the screen is too narrow for them', () => {
    const names = (width: number) => {
      const drawing = drawMap(map, { width, height: 640, measure })
      expect(overlapping(drawing)).toEqual([])
      return drawing.labels.flatMap((label) => label.lines)
    }
    expect(names(328)).toContain('Prawdopodobieństwo')
    // Telefon szeroki na 320 px.
    expect(names(288)).toContain('Prawdop.')
  })

  it('never turns a line sharper than 45 degrees, upright or sideways', () => {
    expect(sharpTurns(drawMap(map, { width: 358, height: 680, measure }))).toEqual([])
    expect(sharpTurns(drawMap(map, { width: 1100, height: 760, measure }))).toEqual([])
  })

  it('stands upright on a tablet held upright', () => {
    expect(drawMap(map, { width: 736, height: 900, measure }).orientation).toBe('portrait')
  })

  it('stays readable on a phone held sideways', () => {
    const drawing = drawMap(map, { width: 857, height: 267, measure })
    // Mapa E8 ma cztery rzędy, więc w poziomie napisy byłyby za małe i zostaje pion z przewijaniem.
    expect(drawing.orientation).toBe(map.examId === 'e8' ? 'portrait' : 'landscape')
    expect(overlapping(drawing)).toEqual([])
    expect(drawing.fit).toBeGreaterThanOrEqual(0.8)
  })

  it('fills a desktop screen sideways at full size', () => {
    const drawing = drawMap(map, { width: 1100, height: 760, measure })
    expect(drawing.orientation).toBe('landscape')
    expect(overlapping(drawing)).toEqual([])
    expect(drawing.fit).toBeGreaterThan(0.95)

    const ratio = drawing.viewBox.width / drawing.viewBox.height
    console.info(`${map.examId}: mapa pozioma ${ratio.toFixed(2)}:1`)
  })
})

describe.each([
  ['basic', BASIC_MAP, BASIC_DEMO_PROGRESS],
  ['extended', EXTENDED_MAP, EXTENDED_DEMO_PROGRESS],
  ['e8', E8_MAP, E8_DEMO_PROGRESS],
] as const)('drawing the demo student on the %s map', (_, map, progress) => {
  it.each([
    [358, 680],
    [857, 267],
    [1100, 760],
  ])('fits passengers next to the names at %i × %i', (width, height) => {
    const drawing = drawMap(map, { width, height, progress, measure })
    expect(overlapping(drawing)).toEqual([])
    const waiting = drawing.stations.filter((station) => station.passengers > 0)
    expect(waiting.length).toBeGreaterThan(0)
    for (const station of waiting) {
      const label = drawing.labels.find((item) => item.id === station.id)
      expect(label?.badgeTop).toBeDefined()
    }
  })

  it('rings the last station and tells the student to continue there', () => {
    const drawing = drawMap(map, { width: 358, height: 680, progress, measure })
    const ringed = drawing.stations.filter((station) => station.ring)
    expect(ringed.map((station) => station.id)).toEqual([progress.lastStation])
    expect(ringed[0]!.ring).toBeGreaterThan(ringed[0]!.radius * 1.36 + drawing.strokeWidth)
    const label = drawing.labels.find((item) => item.id === progress.lastStation)
    expect(label?.note).toBe('Kontynuuj')
  })
})

describe.each([
  ['basic', BASIC_MAP, BASIC_DEMO_PROGRESS, 0],
  ['extended', EXTENDED_MAP, EXTENDED_DEMO_PROGRESS, 0],
  // Wąska mapa E8 nie mieści na telefonie czterech rysunków.
  ['e8', E8_MAP, E8_DEMO_PROGRESS, 4],
] as const)('sketches on the %s map', (_, map, progress, missingOnPhone) => {
  const plain = { ...map, sketches: undefined }
  const inside = (drawing: MapDrawing) =>
    drawing.sketches.every(
      (sketch) =>
        sketch.x >= drawing.viewBox.x &&
        sketch.y >= drawing.viewBox.y &&
        sketch.x + sketch.width <= drawing.viewBox.x + drawing.viewBox.width &&
        sketch.y + sketch.height <= drawing.viewBox.y + drawing.viewBox.height,
    )

  it.each([
    [1088, 812],
    [1366, 650],
    [1800, 950],
    [857, 267],
  ])('never force the sideways map to scale down at %i x %i px', (width, height) => {
    const options = { width, height, measure, orientation: 'landscape' as const }
    const drawing = drawMap(map, options)
    expect(drawing.fit).toBeGreaterThanOrEqual(drawMap(plain, options).fit)
    expect(drawing.viewBox.width * drawing.fit).toBeLessThanOrEqual(width + 0.01)
    expect(drawing.viewBox.height * drawing.fit).toBeLessThanOrEqual(height + 0.01)
    expect(inside(drawing)).toBe(true)
  })

  it.each([
    [1088, 812],
    [1600, 900],
    [1900, 1000],
  ])('all fit on a %i x %i px monitor', (width, height) => {
    const drawing = drawMap(map, { width, height, measure })
    expect(drawing.orientation).toBe('landscape')
    expect(drawing.sketches).toHaveLength(map.sketches!.length)
  })

  it.each([
    [320, 640],
    [360, 740],
    [412, 860],
    [1088, 812],
  ])('never cover a label or station with progress shown at %i x %i px', (width, height) => {
    const drawing = drawMap(map, { width, height, measure, progress })
    const covered = drawing.sketches.filter((sketch) =>
      drawing.labels.some(
        ({ box }) =>
          sketch.x < box.x + box.width &&
          box.x < sketch.x + sketch.width &&
          sketch.y < box.y + box.height &&
          box.y < sketch.y + sketch.height,
      ),
    )
    expect(covered.map((sketch) => sketch.station)).toEqual([])
  })

  it('all fit on a typical phone', () => {
    const drawing = drawMap(map, { width: 358, height: 680, measure })
    expect(drawing.sketches).toHaveLength(map.sketches!.length - missingOnPhone)
  })

  it('stay within the width of a narrow phone', () => {
    const drawing = drawMap(map, { width: 320, height: 640, measure })
    expect(drawing.orientation).toBe('portrait')
    expect(inside(drawing)).toBe(true)
  })
})
