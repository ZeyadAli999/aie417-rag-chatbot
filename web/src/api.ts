export type Mode = 'rag' | 'baseline'
export type Stage = 'sending' | 'prewarming' | 'queued' | 'routing' | 'retrieving' | 'generating' | 'verifying'
export type Screen = 'chat' | 'library' | 'evaluation' | 'settings'
export interface Conversation {id: string; title: string; updated: number}
export interface SourceMeta {id: string; title: string; topic: string; url: string; license: string; revision: string}
export interface Evidence {id: string; rank: number; similarity: number; text: string; metadata: SourceMeta}
export interface Message {
  id: string; role: 'user' | 'assistant'; content: string; number: number; displayKey?: string;
  metadata: {
    route?: string; mode?: Mode; query?: string; sources?: Evidence[];
    timings?: Record<string, number | boolean | null>;
    citations?: {valid: boolean; cited: string[]} | null;
    check?: {action: string; reason: string | null};
  }
}
export interface Readiness {
  status: 'starting' | 'ready' | 'error'; stage: string; timings: Record<string, number>;
  runtime?: {model: string; release: string; device: string; gpu_layers: number; context: number};
  message?: string;
}

export async function request<T>(url: string, init?: RequestInit): Promise<T> {
  const response = await fetch(url, init)
  if (!response.ok) {
    const data = await response.json().catch(() => ({}))
    throw new Error(typeof data.detail === 'string' ? data.detail : 'The local app could not complete that action.')
  }
  return response.json()
}

export const json = (method: string, body?: unknown): RequestInit => ({
  method, headers: { 'Content-Type': 'application/json' }, body: body === undefined ? undefined : JSON.stringify(body),
})

type TurnEvent =
  | ['accepted', {user: Message; regenerate: boolean}]
  | ['status', {stage: Stage; native_stream?: boolean}]
  | ['final', {message: Message}]
  | ['error' | 'cancelled', {message: string}]

export async function streamTurn(id: string, body: {text: string; mode: Mode; regenerate: boolean},
                                 receive: (event: TurnEvent) => void) {
  const response = await fetch(`/api/conversations/${id}/messages`, json('POST', body))
  if (!response.ok || !response.body) {
    const error = await response.json().catch(() => ({}))
    throw new Error(typeof error.detail === 'string' ? error.detail : 'The local connection was interrupted.')
  }
  const reader = response.body.getReader()
  const decoder = new TextDecoder()
  let buffer = ''
  let terminal = false
  try {
    while (true) {
      const {done, value} = await reader.read()
      buffer += decoder.decode(value, {stream: !done})
      let delimiter: number
      while ((delimiter = buffer.indexOf('\n\n')) !== -1) {
        const frame = buffer.slice(0, delimiter)
        buffer = buffer.slice(delimiter + 2)
        const name = frame.match(/^event: (\w+)$/m)?.[1]
        const payload = frame.match(/^data: (.+)$/m)?.[1]
        if (name && payload) {
          receive([name, JSON.parse(payload)] as TurnEvent)
          if (['final', 'error', 'cancelled'].includes(name)) terminal = true
        }
      }
      if (done) break
    }
    if (!terminal) throw new Error('The connection ended before the reply finished.')
  } finally { reader.releaseLock() }
}
