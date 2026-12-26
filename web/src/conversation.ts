import type { Answer, Cause, Diagnosis, NewRecord } from './api'

export type Saved = NewRecord & { id: string }

/** Sohbetteki bir mesaj ve cevabı. Cevap gelene kadar ikisi de boştur. */
export interface Turn {
  question: string
  answer?: Answer
  error?: string
  /** Bu cevaptan oluşan kayıt. */
  saved?: Saved
  /** Adım adım teşhiste verilen cevaplar, soruların sırasıyla. */
  results?: Result[]
}

/** yes: neden bu. failed: neden buydu ama çözüm işe yaramadı. skipped: bakılamadı. */
export type Result = 'yes' | 'no' | 'failed' | 'skipped'

export interface Progress {
  /** Şu an sorulan. limit "bu normal mi?" ölçümüdür, done hepsinin bittiğini söyler. */
  current: 'limit' | 'normal' | Cause | 'done'
  ruledOut: Cause[]
  /** Eksik kanıt: bakılamadığı için hâlâ mümkün olan nedenler. */
  unknown: Cause[]
}

/** Sınır varsa cevapların ilki ona aittir, kalanlar nedenlerin sırasıyladır. */
export function progressOf(diagnosis: Diagnosis, results: Result[]): Progress {
  const [limit, answers] = diagnosis.limit
    ? [results[0], results.slice(1)]
    : (['no', results] as const)
  const withResult = (...wanted: Result[]) =>
    diagnosis.causes.filter((_, index) => wanted.includes(answers[index]!))
  const found = answers.indexOf('yes')
  const index = found >= 0 ? found : answers.length
  return {
    current: !limit ? 'limit' : limit === 'yes' ? 'normal' : (diagnosis.causes[index] ?? 'done'),
    ruledOut: withResult('no', 'failed'),
    unknown: withResult('skipped'),
  }
}

/** Devam sorusunun bağlandığı soru. Selamlaşma ve hatalı mesaj saklanmadığı için atlanır. */
export function previousQuestionId(turns: Turn[]): string | undefined {
  return turns.flatMap((turn) => turn.answer?.question_id ?? []).at(-1)
}

// Ustaya sorulacaklara bakıp dönünce sohbet yerinde durur, sekme kapanınca silinir.
const key = (machineId: string) => `sohbet-2:${machineId}`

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
