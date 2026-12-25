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
