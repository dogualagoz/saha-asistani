import { expect, test } from 'vitest'
import { citationsOf, manualPageUrl } from './api'

const source = (page: number | null, quote: string) => ({ label: 'Kılavuz', page, quote })

test('aynı sayfadaki alıntılar tek kaynakta toplanır', () => {
  const step = { text: 'Adım', sources: [source(18, 'a'), source(16, 'b'), source(18, 'c')] }

  expect(citationsOf(step)).toEqual([
    { label: 'Kılavuz', page: 18, quotes: ['a', 'c'] },
    { label: 'Kılavuz', page: 16, quotes: ['b'] },
  ])
})

test('genel bilgi kılavuz sayfası gibi açılmaz', () => {
  expect(citationsOf({ text: 'Adım', sources: [source(null, '')] })).toEqual([])
})

test('sayfadaki bütün alıntılar işaretlenmek üzere istenir', () => {
  const url = manualPageUrl({ label: 'Kılavuz', page: 18, quotes: ['800 lbs. & more', 'c'] })

  expect(url).toBe('/api/manual/pages/18?quote=800+lbs.+%26+more&quote=c')
})
