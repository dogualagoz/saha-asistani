export interface Machine {
  id: string
  name: string
  model: string
  is_sample: boolean
}

export interface Source {
  label: string
  page: number | null
  quote: string
}

export interface Step {
  text: string
  sources: Source[]
}

/** Usta kaydının kılavuzla ilişkisi. */
export type Relation = 'supports' | 'absent' | 'conflicts' | 'unsafe' | 'unchecked'

export const RELATION_LABEL: Record<Relation, string> = {
  supports: 'Kılavuzla uyumlu',
  absent: 'Kılavuzda geçmiyor',
  conflicts: 'Kılavuzla çelişiyor',
  unsafe: 'Güvenlik kuralına aykırı',
  unchecked: 'Kılavuzla henüz karşılaştırılmadı',
}

/** Kılavuzun o konuda ne dediği, uyumlu veya çelişkili kayıtlarda bulunur. */
export interface Review {
  relation: Relation
  manual: Step | null
}

/** Bu makinede daha önce yapılmış iş. */
export interface PastFix extends Step, Review {
  id: string
  count: number
}

export interface Answer {
  /** Soru sormayan mesajda (selam, teşekkür) boştur, saklanmaz. */
  question_id: string | null
  intent: 'fault' | 'job' | 'info' | 'other'
  found: boolean
  /** Bilgi sorusunun cevabı veya sorulan işin adımları. */
  info: Step[]
  /** Sorulan işin bir adımı kılavuzda doğrulanamadığı için yazılmadı. */
  incomplete: boolean
  safety: Step[]
  past_fixes: PastFix[]
  /** Çözüm sayılmayan kayıtlar: güvenliğe aykırı veya henüz karşılaştırılmamış. */
  warnings: PastFix[]
  unsolved_count: number
  checks: Step[]
  nearest: Step[]
}

/** İşe yarayan adım. Boş bırakılırsa yarım kayıttır. */
export type NewRecord = { check_index?: number; past_fix_index?: number; own_step?: string }

/** Cevabı bulunamamış, ustanın çözümünü bekleyen soru. */
export interface OpenQuestion {
  question_id: string
  text: string
  count: number
}

/** Aynı kılavuz sayfasına dayanan alıntılar tek düğmede toplanır. */
export interface Citation {
  label: string
  page: number
  quotes: string[]
}

export class LoginRequired extends Error {}

const OFFLINE = 'Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene.'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new Error(OFFLINE)
  }
  const body = response.status === 204 ? null : await response.json().catch(() => null)
  if (!response.ok) {
    const Reason = response.status === 401 ? LoginRequired : Error
    throw new Reason(typeof body?.detail === 'string' ? body.detail : OFFLINE)
  }
  return body as T
}

export const fetchMachine = (id: string) =>
  request<Machine>(`/api/machines/${encodeURIComponent(id)}`)

export const fetchOpenQuestions = (machineId: string) =>
  request<OpenQuestion[]>(`/api/machines/${encodeURIComponent(machineId)}/open-questions`)

const send = <T>(method: string, path: string, body?: object) =>
  request<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
  })

export const logIn = (password: string) => send<null>('POST', '/api/login', { password })

export const askQuestion = (machineId: string, text: string, previousId?: string) =>
  send<Answer>('POST', `/api/machines/${encodeURIComponent(machineId)}/questions`, {
    text,
    previous_id: previousId,
  })

export const saveRecord = (questionId: string, record: NewRecord) =>
  send<{ id: string }>('POST', `/api/questions/${questionId}/records`, record)

export const reviewRecord = (recordId: string) =>
  send<Review>('POST', `/api/records/${recordId}/review`)

export const saveNote = (recordId: string, text: string) =>
  send<null>('PUT', `/api/records/${recordId}/note`, { text })

export const undoRecord = (recordId: string) => send<null>('DELETE', `/api/records/${recordId}`)

export function manualPageUrl(citation: Citation): string {
  const query = new URLSearchParams(citation.quotes.map((quote) => ['quote', quote]))
  return `/api/manual/pages/${citation.page}?${query}`
}

export function citationsOf(step: Step): Citation[] {
  const byPage = new Map<number, Citation>()
  for (const { label, page, quote } of step.sources) {
    if (page === null) continue
    const citation = byPage.get(page) ?? { label, page, quotes: [] }
    citation.quotes.push(quote)
    byPage.set(page, citation)
  }
  return [...byPage.values()]
}
