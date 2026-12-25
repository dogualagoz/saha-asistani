import { expect, test } from 'vitest'
import { isLocalOnly, machineUrl, qrPath } from './qr'

test('karekod boşluklu çizilir, aynalanmaz', () => {
  const { size, path } = qrPath('https://saha.example/m/pres-3')
  const dark = new Set(path.match(/M\d+ \d+/g))
  const last = size - 5
  const at = (x: number, y: number) => dark.has(`M${x} ${y}`)

  // Üç köşede bulma karesi vardır, sağ altta yoktur.
  expect([at(4, 4), at(last, 4), at(4, last)]).toEqual([true, true, true])
  // Standartta her zaman koyu olan tek kare, sol alt karenin sağ üstündedir.
  expect(at(12, last - 7)).toBe(true)
  expect([...dark].every((move) => /^M(\d+) (\d+)$/.exec(move)!.slice(1).every((n) => +n >= 4 && +n <= last))).toBe(true)
})

test('etiket adresi makinenin sayfasını açar', () => {
  expect(machineUrl('https://saha.example', 'pres-3')).toBe('https://saha.example/m/pres-3')
  expect(isLocalOnly('http://localhost:5173/m/pres-3')).toBe(true)
  expect(isLocalOnly('http://192.168.1.20:5173/m/pres-3')).toBe(false)
})
