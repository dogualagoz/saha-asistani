import { expect, test } from 'vitest'
import type { Answer } from './api'
import { previousQuestionId } from './conversation'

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
