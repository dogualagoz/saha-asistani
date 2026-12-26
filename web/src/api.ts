export interface Machine {
  id: string
  name: string
  model: string
  is_sample: boolean
  /** Sohbet açılınca önerilen sorular. */
  examples: string[]
}

export interface Source {
  label: string
  page: number | null
  quote: string
  /** Belgenin kimliği. Genel bilgide ve usta anlatımında boştur. */
  document: string | null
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

/** Arızanın bir nedeni. question "evet" ise neden budur, text çözümdür. */
export interface Cause extends Step, Review {
  cause: string
  question: string
  work: 'look' | 'open'
}

/** Onaylı haritadan gelen, sırayla sorulacak nedenler. Sırayı sunucu belirler. */
export interface Diagnosis {
  symptom: string
  /** Belirti bu sınırın içindeyse arıza değildir. */
  limit: Step | null
  causes: Cause[]
}

/** Arıza haritasındaki bir belirti. document boşsa usta anlatmıştır. */
export interface Fault {
  id: string
  document: string | null
  symptom: string
  approved: boolean
  limit: Step | null
  safety: Step[]
  causes: Cause[]
}

export interface Document {
  id: string
  title: string
  page_count: number
  status: 'new' | 'reading' | 'ready' | 'failed'
}

export interface FaultSummary {
  text: string
  count: number
  average_minutes: number | null
  total_minutes: number | null
  timed: number
  last_fix: string | null
}

export interface Summary {
  days: number
  faults: FaultSummary[]
  open_questions: number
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
  /** Hangi arıza olduğu anlaşılmadı, teknisyen birini seçer. */
  choices: string[]
  diagnosis: Diagnosis | null
}

/** İşe yarayan adım. Boş bırakılırsa yarım kayıttır. */
export type NewRecord = {
  cause_index?: number
  check_index?: number
  past_fix_index?: number
  own_step?: string
}

/** Cevabı bulunamamış, ustanın çözümünü bekleyen soru. */
export interface OpenQuestion {
  question_id: string
  text: string
  count: number
}

/** Aynı kılavuz sayfasına dayanan alıntılar tek düğmede toplanır. */
export interface Citation {
  document: string
  label: string
  page: number
  quotes: string[]
}

/** 90 → "1 sa 30 dk" */
export function duration(minutes: number): string {
  const rounded = Math.round(minutes)
  const hours = Math.floor(rounded / 60)
  const rest = rounded % 60
  return [hours && `${hours} sa`, (rest || !hours) && `${rest} dk`].filter(Boolean).join(' ')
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

const machineUrl = (id: string, path = '') => `/api/machines/${encodeURIComponent(id)}${path}`

export const fetchMachine = (id: string) => request<Machine>(machineUrl(id))
export const fetchOpenQuestions = (machineId: string) =>
  request<OpenQuestion[]>(machineUrl(machineId, '/open-questions'))
export const fetchDocuments = (machineId: string) =>
  request<Document[]>(machineUrl(machineId, '/documents'))
export const fetchFaults = (machineId: string) => request<Fault[]>(machineUrl(machineId, '/faults'))
export const fetchSummary = (machineId: string) =>
  request<Summary>(machineUrl(machineId, '/summary'))

export const uploadDocument = (machineId: string, title: string, file: File) =>
  request<Document>(machineUrl(machineId, `/documents?${new URLSearchParams({ title })}`), {
    method: 'POST',
    headers: { 'Content-Type': 'application/pdf' },
    body: file,
  })

const send = <T>(method: string, path: string, body?: object) =>
  request<T>(path, {
    method,
    headers: { 'Content-Type': 'application/json' },
    body: body && JSON.stringify(body),
  })

export const logIn = (password: string) => send<null>('POST', '/api/login', { password })

export const askQuestion = (machineId: string, text: string, previousId?: string) =>
  send<Answer>('POST', machineUrl(machineId, '/questions'), {
    text,
    previous_id: previousId,
  })

export const saveRecord = (questionId: string, record: NewRecord) =>
  send<{ id: string }>('POST', `/api/questions/${questionId}/records`, record)

export const reviewRecord = (recordId: string) =>
  send<Review>('POST', `/api/records/${recordId}/review`)

export const saveNote = (recordId: string, text: string) =>
  send<null>('PUT', `/api/records/${recordId}/note`, { text })

export const saveMinutes = (recordId: string, minutes: number | null) =>
  send<null>('PUT', `/api/records/${recordId}/minutes`, { minutes })

export const readMap = (documentId: string) =>
  send<Document>('POST', `/api/documents/${documentId}/map`)

export const deleteDocument = (documentId: string) =>
  send<null>('DELETE', `/api/documents/${documentId}`)

export const tellStory = (machineId: string, text: string) =>
  send<Fault[]>('POST', machineUrl(machineId, '/stories'), { text })

/** fixes: ustanın anlatırken söylemediği çözümler, nedenin sırasına göre. */
export const approveFault = (faultId: string, fixes: Record<number, string> = {}) =>
  send<Fault>('PUT', `/api/faults/${faultId}/approval`, { fixes })

export const deleteFault = (faultId: string) => send<null>('DELETE', `/api/faults/${faultId}`)

export const undoRecord = (recordId: string) => send<null>('DELETE', `/api/records/${recordId}`)

export function manualPageUrl(citation: Citation): string {
  const query = new URLSearchParams(citation.quotes.map((quote) => ['quote', quote]))
  return `/api/documents/${citation.document}/pages/${citation.page}?${query}`
}

export function citationsOf(step: Step): Citation[] {
  const byPage = new Map<string, Citation>()
  for (const { document, label, page, quote } of step.sources) {
    if (page === null || document === null) continue
    const key = `${document}/${page}`
    const citation = byPage.get(key) ?? { document, label, page, quotes: [] }
    citation.quotes.push(quote)
    byPage.set(key, citation)
  }
  return [...byPage.values()]
}
