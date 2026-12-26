import { expect, test } from 'vitest'
import { citationsOf, duration, manualPageUrl } from './api'

const source = (page: number | null, quote: string, document: string | null = 'd1') => ({
  label: 'Kılavuz',
  page,
  quote,
  document,
})

test('aynı sayfadaki alıntılar tek kaynakta toplanır', () => {
  const step = { text: 'Adım', sources: [source(18, 'a'), source(16, 'b'), source(18, 'c')] }

  expect(citationsOf(step)).toEqual([
    { document: 'd1', label: 'Kılavuz', page: 18, quotes: ['a', 'c'] },
    { document: 'd1', label: 'Kılavuz', page: 16, quotes: ['b'] },
  ])
})

test('iki belgenin aynı numaralı sayfaları karışmaz', () => {
  const sources = [source(5, 'a'), source(5, 'b', 'd2')]

  expect(citationsOf({ text: 'Adım', sources }).map((c) => c.quotes)).toEqual([['a'], ['b']])
})

test('genel bilgi kılavuz sayfası gibi açılmaz', () => {
  expect(citationsOf({ text: 'Adım', sources: [source(null, '', null)] })).toEqual([])
})

test('sayfadaki bütün alıntılar işaretlenmek üzere istenir', () => {
  const url = manualPageUrl({
    document: 'd1',
    label: 'Kılavuz',
    page: 18,
    quotes: ['800 lbs. & more', 'c'],
  })

  expect(url).toBe('/api/documents/d1/pages/18?quote=800+lbs.+%26+more&quote=c')
})

test('süre okunur biçimde yazılır', () => {
  expect([0.4, 45, 60, 89.6].map(duration)).toEqual(['0 dk', '45 dk', '1 sa', '1 sa 30 dk'])
})
