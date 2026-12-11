import { mount } from '@vue/test-utils'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import ProgressCharts from '../ProgressCharts.vue'
import { demoProgressStats } from '@/stats/demoStats'

beforeEach(() => {
  vi.stubGlobal(
    'ResizeObserver',
    class {
      observe() {}
      unobserve() {}
      disconnect() {}
    },
  )
})

function chartsFor(examId: 'matura-podstawowa' | 'e8') {
  const stats = { ...demoProgressStats('matura-podstawowa'), examId }
  return mount(ProgressCharts, { props: { stats, target: 70, limit: 20 } })
}

describe('ProgressCharts', () => {
  it('na maturze mówi o maturze i pokazuje próg zdania', () => {
    const text = chartsFor('matura-podstawowa').text()

    expect(text).toContain('Arkusze i matura')
    expect(text).toContain('Trasa do matury')
    expect(text).toContain('próg 30%')
  })

  it('na egzaminie ósmoklasisty mówi o egzaminie i nie ma progu zdania', () => {
    const text = chartsFor('e8').text()

    expect(text).toContain('Arkusze i egzamin')
    expect(text).toContain('Trasa do egzaminu')
    expect(text).toContain('Szacunek na dzień egzaminu')
    expect(text).not.toContain('próg')
    expect(text).not.toContain('Matura')
  })
})
