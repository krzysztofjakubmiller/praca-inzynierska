import { expect, it, vi } from 'vitest'
import { readFileSync } from 'node:fs'

it('opens every canonical sitemap URL without an account and restores the home title', async () => {
  const parser = new DOMParser()
  const html = readFileSync('index.html', 'utf8')
  const sitemap = readFileSync('public/sitemap.xml', 'utf8')
  const head = parser.parseFromString(html, 'text/html').head
  document.title = head.querySelector('title')!.textContent
  document.head.append(head.querySelector('link[rel="canonical"]')!)
  vi.spyOn(window, 'scrollTo').mockImplementation(() => {})
  const { default: router } = await import('@/router')
  const urls = parser.parseFromString(sitemap, 'application/xml').querySelectorAll('loc')
  expect(urls.length).toBe(6)
  for (const loc of urls) {
    const url = new URL(loc.textContent)
    await router.push(url.pathname)
    expect(router.currentRoute.value.path).toBe(url.pathname)
    expect(router.currentRoute.value.name).not.toBe('not-found')
    expect(document.querySelector<HTMLLinkElement>('link[rel="canonical"]')?.href).toBe(url.href)
  }
  await router.push('/')
  expect(document.title).toContain('egzamin ósmoklasisty')
}, 30000)
