export interface Tile {
  x: number
  y: number
  width: number
  height: number
}

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0)

// Proporcja boków najbardziej wydłużonego pola w pasku o danej długości. 1 to kwadrat.
function worstRatio(areas: number[], length: number) {
  const thickness = sum(areas) / length
  return Math.max(
    ...areas.map((area) => {
      const side = area / thickness
      return Math.max(side / thickness, thickness / side)
    }),
  )
}

// Prostokąt podzielony na pola proporcjonalne do wartości (algorytm squarified treemap).
// Pasek pól układa się wzdłuż krótszego boku wolnego miejsca. Kolejne pole trafia do paska,
// dopóki nie wydłuża pozostałych. Wartości muszą być dodatnie, od największej.
export function treemap(values: number[], width: number, height: number): Tile[] {
  const areas = values.map((value) => (value / sum(values)) * width * height)
  const tiles: Tile[] = []
  let x = 0
  let y = 0
  let start = 0
  while (start < areas.length) {
    const freeWidth = width - x
    const freeHeight = height - y
    const length = Math.min(freeWidth, freeHeight)
    let end = start + 1
    while (
      end < areas.length &&
      worstRatio(areas.slice(start, end + 1), length) <= worstRatio(areas.slice(start, end), length)
    ) {
      end++
    }
    const strip = areas.slice(start, end)
    const thickness = sum(strip) / length
    const horizontal = freeWidth < freeHeight
    let offset = 0
    for (const area of strip) {
      const side = area / thickness
      tiles.push(
        horizontal
          ? { x: x + offset, y, width: side, height: thickness }
          : { x, y: y + offset, width: thickness, height: side },
      )
      offset += side
    }
    if (horizontal) y += thickness
    else x += thickness
    start = end
  }
  return tiles
}
