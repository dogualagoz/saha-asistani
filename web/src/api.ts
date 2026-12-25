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

export interface Answer {
  found: boolean
  safety: Step[]
  checks: Step[]
  nearest: Step[]
}

/** Aynı kılavuz sayfasına dayanan alıntılar tek düğmede toplanır. */
export interface Citation {
  label: string
  page: number
  quotes: string[]
}

const OFFLINE = 'Sunucuya ulaşılamadı. İnternetini kontrol edip tekrar dene.'

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let response: Response
  try {
    response = await fetch(path, init)
  } catch {
    throw new Error(OFFLINE)
  }
  const body = await response.json().catch(() => null)
  if (!response.ok) {
    throw new Error(typeof body?.detail === 'string' ? body.detail : OFFLINE)
  }
  return body as T
}

export const fetchMachine = (id: string) =>
  request<Machine>(`/api/machines/${encodeURIComponent(id)}`)

export const askQuestion = (machineId: string, text: string) =>
  request<Answer>(`/api/machines/${encodeURIComponent(machineId)}/questions`, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text }),
  })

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
