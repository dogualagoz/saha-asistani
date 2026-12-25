import type { Answer, NewRecord } from './api'

export type Saved = NewRecord & { id: string }

/** Sohbetteki bir mesaj ve cevabı. Cevap gelene kadar ikisi de boştur. */
export interface Turn {
  question: string
  answer?: Answer
  error?: string
  /** Bu cevaptan oluşan kayıt. */
  saved?: Saved
}

/** Devam sorusunun bağlandığı soru. Selamlaşma ve hatalı mesaj saklanmadığı için atlanır. */
export function previousQuestionId(turns: Turn[]): string | undefined {
  return turns.flatMap((turn) => turn.answer?.question_id ?? []).at(-1)
}

// Ustaya sorulacaklara bakıp dönünce sohbet yerinde durur, sekme kapanınca silinir.
const key = (machineId: string) => `sohbet-1:${machineId}`

export function loadTurns(machineId: string): Turn[] {
  try {
    return JSON.parse(sessionStorage.getItem(key(machineId)) ?? '[]')
  } catch {
    return []
  }
}

export function storeTurns(machineId: string, turns: Turn[]) {
  const finished = turns.filter((turn) => turn.answer || turn.error)
  try {
    sessionStorage.setItem(key(machineId), JSON.stringify(finished))
  } catch {
    // Saklanamazsa sohbet yine çalışır, yalnızca sayfa yenilenince kaybolur.
  }
}
