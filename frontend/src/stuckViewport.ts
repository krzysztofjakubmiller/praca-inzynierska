// iPhone po schowaniu klawiatury czasem zostawia całe okno przesunięte w dół: górny pasek jest
// poza ekranem, a strona, która mieści się w oknie, nie daje się do niego przewinąć. Pomaga
// dopiero prawdziwe przewinięcie, więc strona robi się na chwilę wyższa i rusza o piksel.
export function releaseStuckViewport() {
  const viewport = window.visualViewport
  // Przy otwartej klawiaturze i przy powiększeniu palcami przesunięcie okna jest prawidłowe.
  if (!viewport || viewport.offsetTop < 1 || viewport.scale > 1.01 || isTyping()) return
  const page = document.documentElement
  const top = window.scrollY
  page.style.minHeight = `${page.scrollHeight + 2}px`
  window.scrollTo({ top: top + 1, behavior: 'instant' })
  requestAnimationFrame(() => {
    window.scrollTo({ top, behavior: 'instant' })
    page.style.minHeight = ''
  })
}

function isTyping() {
  const field = document.activeElement
  return (
    field instanceof HTMLElement && field.matches('input, textarea, math-field, [contenteditable]')
  )
}

// Klawiatura chowa się z animacją, dlatego sprawdzenie jest z opóźnieniem.
let timer: number | undefined
export function checkViewportSoon() {
  window.clearTimeout(timer)
  timer = window.setTimeout(releaseStuckViewport, 400)
}
