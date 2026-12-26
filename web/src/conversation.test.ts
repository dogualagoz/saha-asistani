import { expect, test } from 'vitest'
import type { Answer, Cause, Diagnosis } from './api'
import { previousQuestionId, progressOf } from './conversation'

const answered = (id: string | null) => ({
  question: 'Soru',
  answer: { question_id: id } as Answer,
})

test('devam sorusu saklanan son soruya bağlanır', () => {
  const failed = { question: 'Soru', error: 'Cevap alınamadı' }
  const turns = [answered('a'), answered('b'), answered(null), failed, { question: 'Yeni' }]

  expect(previousQuestionId(turns)).toBe('b')
  expect(previousQuestionId([{ question: 'İlk' }])).toBeUndefined()
})

const [valve, seat, seal] = ['valf', 'yatak', 'keçe'].map((cause) => ({ cause }) as Cause)
const diagnosis = { causes: [valve, seat, seal], limit: null } as Diagnosis

test('nedenler sırayla elenir, bakılamayan eksik kanıt olarak kalır', () => {
  expect(progressOf(diagnosis, [])).toMatchObject({ current: valve })
  expect(progressOf(diagnosis, ['no', 'skipped'])).toEqual({
    current: seal,
    ruledOut: [valve],
    unknown: [seat],
  })
  expect(progressOf(diagnosis, ['no', 'skipped', 'no']).current).toBe('done')
})

test('bulunan nedende durulur, çözümü işe yaramazsa sıradakine geçilir', () => {
  expect(progressOf(diagnosis, ['no', 'yes'])).toMatchObject({ current: seat })
  expect(progressOf(diagnosis, ['no', 'failed'])).toMatchObject({ current: seal })
})

test('atlanan nedene sonradan bakılıp neden bulunabilir', () => {
  expect(progressOf(diagnosis, ['yes', 'no', 'no']).current).toBe(valve)
})

test('sınır değeri varsa önce o sorulur', () => {
  const limited = { ...diagnosis, limit: { text: 'Normal' } } as Diagnosis

  expect(progressOf(limited, []).current).toBe('limit')
  expect(progressOf(limited, ['yes']).current).toBe('normal')
  expect(progressOf(limited, ['no', 'no'])).toMatchObject({ current: seat })
  expect(progressOf(limited, ['skipped'])).toMatchObject({ current: valve, unknown: [] })
})
