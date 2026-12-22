import { beforeEach, describe, expect, it, vi } from 'vitest'
import { mount } from '@vue/test-utils'
import { nextTick } from 'vue'
import TaskFigure from '../TaskFigure.vue'
import type { Figure } from '@/figures'

function draw(figure: Figure) {
  return mount(TaskFigure, { props: { figure } })
}

// jsdom nie ma ResizeObserver; zapamiętany callback pozwala udawać rozmiar rysunku na ekranie.
let reportSize: (width: number, height?: number) => void = () => {}

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      constructor(
        callback: (entries: { contentRect: { width: number; height: number } }[]) => void,
      ) {
        reportSize = (width, height = width) => callback([{ contentRect: { width, height } }])
      }
      observe() {}
      disconnect() {}
    },
  )
})

describe('TaskFigure', () => {
  it('draws ticks three beyond the outermost numbers and only the given labels', () => {
    const wrapper = draw({ type: 'os-liczbowa', labels: [-9, 0, 1] })

    expect(wrapper.findAll('.number-line__tick')).toHaveLength(17)
    expect(wrapper.findAll('.number-line__label').map((label) => label.text())).toEqual([
      '−9',
      '0',
      '1',
      'x',
    ])
  })

  it('draws a ray up to the edge with one closed end', () => {
    const wrapper = draw({
      type: 'os-liczbowa',
      intervals: [{ from: null, to: 3, to_closed: true }],
    })

    expect(wrapper.find('.number-line__band').attributes('x')).toBe('0')
    const ends = wrapper.findAll('.number-line__end')
    expect(ends).toHaveLength(1)
    expect(ends[0]!.classes()).toContain('number-line__end--closed')
  })

  it('draws open ends as empty circles', () => {
    const wrapper = draw({
      type: 'os-liczbowa',
      intervals: [{ from: -2, to: 1 }],
    })

    const ends = wrapper.findAll('.number-line__end')
    expect(ends).toHaveLength(2)
    expect(ends.some((end) => end.classes().includes('number-line__end--closed'))).toBe(false)
  })

  it('uses the shared range of the task when given', () => {
    const wrapper = mount(TaskFigure, {
      props: { figure: { type: 'os-liczbowa', labels: [0] }, range: { min: -12, max: 6 } },
    })

    expect(wrapper.findAll('.number-line__tick')).toHaveLength(19)
  })

  it('labels every number of a coordinate plane with a grid, zero only once', () => {
    const wrapper = draw({ type: 'uklad-wspolrzednych', x: [-2, 3], y: [-1, 2] })

    expect(wrapper.findAll('.coordinate-plane__grid path')).toHaveLength(6 + 4)
    expect(wrapper.findAll('.coordinate-plane__number').map((label) => label.text())).toEqual([
      '−2',
      '−1',
      '0',
      '1',
      '2',
      '3',
      '−1',
      '1',
      '2',
    ])
  })

  it('draws a schematic coordinate plane with only the given labels and a graph', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [-2, 2],
      y: [-2, 2],
      grid: false,
      x_labels: [1],
      graphs: [
        {
          kind: 'kwadratowa',
          through: [
            [-1, 0],
            [0, -1],
            [1, 0],
          ],
        },
      ],
      texts: [{ text: '$y=f(x)$', at: [1, 1] }],
    })

    expect(wrapper.find('.coordinate-plane__grid').exists()).toBe(false)
    expect(wrapper.findAll('.coordinate-plane__number').map((label) => label.text())).toEqual(['1'])
    expect(wrapper.findAll('.coordinate-plane__graph')).toHaveLength(1)
    expect(wrapper.find('.figure-label').exists()).toBe(true)
  })

  it('enlarges a small coordinate plane, more without a grid', () => {
    const width = (grid: boolean) =>
      Number(
        draw({ type: 'uklad-wspolrzednych', x: [-2, 2], y: [-2, 2], grid })
          .find('svg')
          .attributes('viewBox')!
          .split(' ')[2],
      )

    expect(width(true)).toBe(28 + 320 + 19 + 28)
    expect(width(false)).toBe(28 + 400 + 19 + 28)
  })

  it('draws one grid cell per axis step', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [0, 25],
      y: [0, 200],
      x_step: 5,
      y_step: 50,
      graphs: [
        {
          kind: 'liniowa',
          from: 0,
          to: 20,
          through: [
            [0, 0],
            [20, 200],
          ],
        },
      ],
    })

    expect(wrapper.findAll('.coordinate-plane__grid path')).toHaveLength(6 + 5)
    expect(wrapper.findAll('.coordinate-plane__number').map((label) => label.text())).toEqual([
      '0',
      '5',
      '10',
      '15',
      '20',
      '25',
      '50',
      '100',
      '150',
      '200',
    ])
    const [left, bottom, top] = [28, 28 + 4 * 64, 28]
    expect(wrapper.find('.coordinate-plane__graph').attributes('d')).toBe(
      `M${left}.0 ${bottom}.0 L${left + 4 * 64}.0 ${top}.0`,
    )
  })

  it('keeps axis numbers readable when a coordinate plane is shown smaller than drawn', async () => {
    const wrapper = draw({ type: 'uklad-wspolrzednych', x: [-6, 6], y: [-2, 2] })
    const svg = wrapper.find('svg')
    const drawnWidth = 28 + 12 * 32 + 19 + 28

    reportSize(drawnWidth)
    await nextTick()
    expect(svg.attributes('viewBox')).toBe(`0 0 ${drawnWidth} ${28 + 4 * 32 + 28}`)

    reportSize(drawnWidth / 2)
    await nextTick()
    const [left, , viewWidth] = svg.attributes('viewBox')!.split(' ').map(Number)
    const scale = 1 - left! / 28
    expect(scale).toBeGreaterThan(1)
    expect((15 * scale * (drawnWidth / 2)) / viewWidth!).toBeCloseTo(12)
  })

  it('leaves out an axis number crossed by an arm of an angle', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [-4, 4],
      y: [-3, 4],
      angles: [{ vertex: [0, 0], from: [1, 0], to: [-1, 3], radius: 1 }],
      graphs: [
        {
          kind: 'liniowa',
          through: [
            [0, 0],
            [-1, 3],
          ],
          from: -1.3,
          to: 0,
        },
      ],
    })
    const numbers = wrapper.findAll('.coordinate-plane__number').map((item) => item.text())
    expect(numbers.filter((text) => text === '1')).toHaveLength(1)
    expect(numbers.filter((text) => text === '2')).toHaveLength(2)
  })

  it('keeps the number of a zero next to a parabola going through it', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [-3, 5],
      y: [-5, 10],
      graphs: [
        {
          kind: 'kwadratowa',
          through: [
            [-2, 0],
            [1, 9],
            [4, 0],
          ],
        },
      ],
    })
    const numbers = wrapper.findAll('.coordinate-plane__number').map((item) => item.text())
    expect(numbers.filter((text) => text === '−2')).toHaveLength(2)
  })

  it('draws a formula graph through its counted points, with circles, segments and axis names', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [0, 4],
      y: [0, 4],
      x_name: 't',
      y_name: 'm',
      graphs: [
        {
          kind: 'wzor',
          formula: '2^{-x}',
          points: [
            [0, 1],
            [1, 0.5],
            [2, 0.25],
          ],
          from: 0,
          to: 2,
          to_closed: true,
        },
      ],
      circles: [{ center: [2, 2], radius: 1 }],
      segments: [{ from: [0, 3], to: [4, 3], dashed: true }],
    })

    expect(wrapper.find('.coordinate-plane__graph').attributes('d')).toBe(
      'M28.0 268.0 L108.0 308.0 L188.0 328.0',
    )
    expect(wrapper.find('.coordinate-plane__end').attributes()).toMatchObject({
      cx: '188',
      cy: '328',
    })
    expect(wrapper.find('circle.coordinate-plane__line').attributes('r')).toBe('80')
    expect(wrapper.findAll('.coordinate-plane__line--dashed')).toHaveLength(1)
    expect(wrapper.findAll('.coordinate-plane__variable').map((name) => name.text())).toEqual([
      't',
      'm',
    ])
  })

  it('marks the ends of graph pieces with full or empty circles', () => {
    const wrapper = draw({
      type: 'uklad-wspolrzednych',
      x: [-6, 5],
      y: [-4, 5],
      graphs: [
        {
          kind: 'liniowa',
          through: [
            [-6, 2],
            [-3, 2],
          ],
          from: -6,
          to: -3,
          from_closed: true,
          to_closed: false,
        },
        {
          kind: 'liniowa',
          through: [
            [1, 5],
            [2, 5],
          ],
          from: 1,
          to: 2,
          from_closed: false,
        },
      ],
    })

    const ends = wrapper.findAll('.coordinate-plane__end')
    expect(ends.map((end) => end.classes().includes('coordinate-plane__end--closed'))).toEqual([
      true,
      false,
      false,
    ])
  })

  it('names the points of a plane figure and dashes the chosen segments', () => {
    const wrapper = draw({
      type: 'figura',
      points: { A: [0, 0], B: [4, 0], C: [4, 3] },
      names: ['A', 'C'],
      polygons: [{ points: ['A', 'B', 'C'], fill: true }],
      segments: [{ from: 'A', to: 'C', dashed: true, label: '$5$' }],
    })

    expect(wrapper.find('.plane-figure__fill').exists()).toBe(true)
    expect(wrapper.findAll('.plane-figure__line--dashed')).toHaveLength(1)
    expect(wrapper.findAll('.figure-label').map((label) => label.text())).toEqual(['5', 'A', 'C'])
  })

  it('colors a background without outline and puts an arrow on a segment', () => {
    const wrapper = draw({
      type: 'figura',
      points: { A: [0, 0], B: [4, 0], C: [4, 3] },
      polygons: [{ points: ['A', 'B', 'C'], fill: 'niebieski', outline: false }],
      segments: [
        { from: 'A', to: 'C', arrow: true },
        { from: 'A', to: 'B' },
      ],
    })

    const background = wrapper.find('.plane-figure__fill--niebieski')
    expect(background.classes()).toContain('plane-figure__line--none')
    const segments = wrapper.findAll('path.plane-figure__line').slice(1)
    expect(segments.map((segment) => segment.attributes('marker-end') !== undefined)).toEqual([
      true,
      false,
    ])
  })

  it('marks angles of a plane figure with arcs and a right angle with a dot', () => {
    const wrapper = draw({
      type: 'figura',
      points: { A: [0, 0], B: [4, 0], C: [0, 3] },
      polygons: [{ points: ['A', 'B', 'C'] }],
      angles: [
        { vertex: 'A', from: 'B', to: 'C', right: true },
        { vertex: 'B', from: 'C', to: 'A', label: '$\\beta$' },
      ],
    })

    expect(wrapper.findAll('.plane-figure__angle')).toHaveLength(2)
    expect(wrapper.findAll('.plane-figure__dot')).toHaveLength(1)
    expect(wrapper.find('.figure-label').exists()).toBe(true)
  })

  it('draws circles with a dashed back half, dots and shaded double arcs', () => {
    const wrapper = draw({
      type: 'figura',
      points: { S: [0, 0], A: [3, 0], B: [0, 3] },
      circles: [{ center: 'S', radius: 3, radius_y: 1, back_dashed: true, fill: true }],
      dots: ['S'],
      angles: [{ vertex: 'S', from: 'A', to: 'B', fill: true, arcs: 2 }],
    })

    const halves = wrapper.findAll('path.plane-figure__line')
    expect(halves.map((half) => half.classes().includes('plane-figure__line--dashed'))).toEqual([
      true,
      false,
    ])
    expect(wrapper.find('ellipse.plane-figure__fill').exists()).toBe(true)
    expect(wrapper.findAll('.plane-figure__dot')).toHaveLength(1)
    expect(wrapper.findAll('.plane-figure__angle')).toHaveLength(2)
  })

  it('draws one bar per category in every panel of a bar chart', () => {
    const wrapper = draw({
      type: 'diagram-slupkowy',
      categories: ['1', '2', '3'],
      charts: [
        { title: 'klasa IV A', values: [1, 6, 3] },
        { title: 'klasa IV B', values: [2, 4, 5] },
      ],
      show_values: true,
    })

    expect(wrapper.findAll('svg.bar-chart__panel')).toHaveLength(2)
    expect(wrapper.findAll('.bar-chart__bar')).toHaveLength(6)
    expect(wrapper.text()).toContain('klasa IV B')
  })

  it('draws grouped bars side by side in one chart with a legend', () => {
    const wrapper = draw({
      type: 'diagram-slupkowy',
      categories: ['poniedziałek', 'wtorek'],
      charts: [
        { title: 'dostawa', values: [60, 100] },
        { title: 'sprzedaż', values: [45, 85] },
      ],
      grouped: true,
    })

    expect(wrapper.findAll('svg.bar-chart__panel')).toHaveLength(1)
    const lefts = wrapper
      .findAll('.bar-chart__panel .bar-chart__bar')
      .map((bar) => Number(bar.attributes('x')))
    expect(lefts).toHaveLength(4)
    expect(new Set(lefts).size).toBe(4)
    expect(wrapper.findAll('.bar-chart__legend li').map((item) => item.text())).toEqual([
      'dostawa',
      'sprzedaż',
    ])
  })

  it('draws a pie slice for every value with its legend', () => {
    const wrapper = draw({
      type: 'diagram-kolowy',
      slices: [
        { value: 42, label: '42%', legend: 'jeden gol' },
        { value: 58, label: '58%', legend: 'dwa gole' },
      ],
    })

    expect(wrapper.findAll('.pie-chart__slice')).toHaveLength(2)
    expect(wrapper.findAll('.pie-chart__legend li').map((item) => item.text())).toEqual([
      'jeden gol',
      'dwa gole',
    ])
  })

  it('draws a table with a header cell spanning several columns', () => {
    const wrapper = draw({
      type: 'tabela',
      rows: [
        [{ text: 'Kartkówki', colspan: 3 }, 'Projekty'],
        ['$4$', '$4$', '$3$', '$2$'],
      ],
      header_rows: 1,
    })

    const header = wrapper.findAll('th')
    expect(header.map((cell) => cell.attributes('colspan'))).toEqual(['3', '1'])
    expect(wrapper.findAll('td')).toHaveLength(4)
    expect(wrapper.find('td .katex').exists()).toBe(true)
  })

  it('draws a cuboid with the three edges at D dashed', () => {
    const wrapper = draw({
      type: 'bryla',
      solid: 'prostopadloscian',
      a: 2,
      b: 2,
      h: 3,
      names: ['A', 'B', 'C', 'D', 'E', 'F', 'G', 'H'],
    })

    expect(wrapper.findAll('path.plane-figure__line')).toHaveLength(12)
    expect(wrapper.findAll('.plane-figure__line--dashed')).toHaveLength(3)
    expect(wrapper.findAll('.figure-label')).toHaveLength(8)
  })

  it('hides the back edges of a pyramid and draws its marks', () => {
    const wrapper = draw({
      type: 'bryla',
      solid: 'ostroslup',
      n: 4,
      a: 6,
      h: 4,
      names: ['A', 'B', 'C', 'D', 'S'],
      points: { O: { midpoint: ['A', 'C'] }, M: { midpoint: ['B', 'C'] } },
      segments: [{ from: 'S', to: 'M' }],
      polygons: [{ points: ['S', 'O', 'M'], fill: true }],
      angles: [{ vertex: 'O', from: 'M', to: 'S', right: true }],
    })

    // 8 krawędzi i odcinek SM; zasłonięte są dwie tylne krawędzie podstawy i krawędź SD.
    expect(wrapper.findAll('path.plane-figure__line')).toHaveLength(10)
    expect(wrapper.findAll('.plane-figure__line--dashed')).toHaveLength(3)
    expect(wrapper.find('.plane-figure__fill').exists()).toBe(true)
    expect(wrapper.findAll('.plane-figure__dot')).toHaveLength(1)
  })

  it('draws a cylinder with the back half of its lower base dashed', () => {
    const wrapper = draw({ type: 'bryla', solid: 'walec', r: 2, h: 3 })

    expect(wrapper.findAll('path.plane-figure__line')).toHaveLength(6)
    expect(wrapper.findAll('.plane-figure__line--dashed')).toHaveLength(1)
  })

  it('draws letters under ticks and a dot between ticks on a number line without x', () => {
    const wrapper = draw({
      type: 'os-liczbowa',
      marks: [
        { at: -2, label: '$k$' },
        { at: 1, label: '$n$' },
      ],
      points: [{ at: 6.4, label: '$\\sqrt{41}$' }],
      x_name: '',
    })

    expect(wrapper.findAll('.number-line__dot')).toHaveLength(1)
    expect(wrapper.findAll('.number-line__math .figure-label')).toHaveLength(3)
    expect(wrapper.findAll('.number-line__label').map((label) => label.text())).toEqual([])
    // Od -2 - 3 do ceil(6.4) + 3.
    expect(wrapper.findAll('.number-line__tick')).toHaveLength(16)
  })

  it('draws ticks every step and point names above the axis', () => {
    const wrapper = draw({
      type: 'os-liczbowa',
      labels: [56, 83],
      step: 9,
      points: [{ at: 47, name: '$A$' }],
      x_name: '',
    })

    // Od 47 trzy kreski w lewo do 83 i trzy w prawo: od 20 do 110 co 9.
    expect(wrapper.findAll('.number-line__tick')).toHaveLength(11)
    expect(wrapper.findAll('.number-line__math .figure-label')).toHaveLength(1)
  })

  it('draws a horizontal bar chart from y_min', () => {
    const wrapper = draw({
      type: 'diagram-slupkowy',
      categories: ['1', '2'],
      charts: [{ values: [200, 205] }],
      y_min: 196,
      y_max: 209,
      y_step: 1,
      horizontal: true,
    })

    const bars = wrapper.findAll('.bar-chart__bar')
    expect(bars).toHaveLength(2)
    expect(Number(bars[1]!.attributes('width'))).toBeGreaterThan(
      Number(bars[0]!.attributes('width')),
    )
    expect(wrapper.findAll('.bar-chart__grid path')).toHaveLength(14)
    expect(wrapper.find('.bar-chart__grid--main').exists()).toBe(false)
  })

  it('draws unnumbered grid lines between the numbered ones', () => {
    const wrapper = draw({
      type: 'diagram-slupkowy',
      categories: ['tytan', 'lit'],
      charts: [{ values: [220, 20] }],
      y_max: 250,
      y_step: 50,
      y_minor_step: 10,
    })

    expect(wrapper.findAll('.bar-chart__grid path')).toHaveLength(26)
    expect(wrapper.findAll('.bar-chart__grid--main path')).toHaveLength(6)
    expect(wrapper.findAll('.bar-chart__text--number')).toHaveLength(6)
  })

  it('draws only the grid of a coordinate plane without axes', () => {
    const wrapper = draw({ type: 'uklad-wspolrzednych', x: [0, 3], y: [0, 2], axes: false })

    expect(wrapper.findAll('.coordinate-plane__grid path')).toHaveLength(4 + 3)
    expect(wrapper.find('.coordinate-plane__axis').exists()).toBe(false)
    expect(wrapper.find('.coordinate-plane__number').exists()).toBe(false)
  })

  it('draws figures side by side with captions', () => {
    const wrapper = draw({
      type: 'obok',
      figures: [
        { type: 'os-liczbowa', labels: [0] },
        { type: 'os-liczbowa', labels: [1] },
      ],
      captions: ['Rysunek 1.', 'Rysunek 2.'],
    })

    expect(wrapper.findAll('.number-line')).toHaveLength(2)
    expect(wrapper.findAll('figcaption').map((caption) => caption.text())).toEqual([
      'Rysunek 1.',
      'Rysunek 2.',
    ])
  })

  it('marks a figure without a group as missing', () => {
    expect(draw({ type: 'nieznany' }).text()).toBe('Rysunek (jeszcze niedostępny)')
  })

  it('puts the label of a narrow slice outside the circle', () => {
    const wrapper = draw({
      type: 'diagram-kolowy',
      slices: [
        { value: 97, label: '97%' },
        { value: 3, label: '3%' },
      ],
    })
    const [wide, narrow] = wrapper.findAll('.pie-chart__label').map((label) => label.attributes())
    const size = Number(wrapper.find('.pie-chart__circle').attributes('viewBox')!.split(' ')[2])
    const fromCenter = (label: typeof wide) =>
      Math.hypot(Number(label!.x) - size / 2, Number(label!.y) - 5 - size / 2)
    expect(fromCenter(wide)).toBeLessThan(100)
    expect(fromCenter(narrow)).toBeGreaterThan(100)
  })

  it('draws every number line in the same size', () => {
    const boxes = [
      { labels: [0, 1] },
      { labels: [-9, 20] },
    ].map((line) => draw({ type: 'os-liczbowa', ...line }).find('svg').attributes('viewBox'))
    expect(boxes[0]).toBe(boxes[1])
  })

  it('draws a grid with whole lines between two corners', () => {
    const wrapper = draw({
      type: 'figura',
      points: { A: [0, 0], B: [4, 0], C: [4, 3] },
      grid: { from: [-0.5, -0.5], to: [4.5, 3.5] },
      polygons: [{ points: ['A', 'B', 'C'] }],
    })
    // Pionowe w 0-4 i poziome w 0-3.
    expect(wrapper.find('.plane-figure__grid').attributes('d')!.match(/M/g)).toHaveLength(9)
  })
})
