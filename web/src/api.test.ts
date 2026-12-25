import { expect, test } from 'vitest'
import { citationsOf } from './api'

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
