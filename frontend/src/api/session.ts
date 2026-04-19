import request from './index'
import { useAuthStore } from '@/stores/useAuthStore'

export interface SessionParams {
  page?: number
  page_size?: number
  session_type?: string
}

export interface CreateSessionData {
  title: string
  session_type?: string
}

export interface UpdateSessionData {
  title?: string
  session_type?: string
}

export interface ChatPayload {
  session_id: string
  question: string
  use_knowledge?: boolean
  use_memory?: boolean
  knowledge_base_id?: string
}

export interface DeepSearchPayload {
  session_id: string
  query: string
  max_iterations?: number
}

export const getSessions = (params?: SessionParams) => {
  return request.get('/sessions', { params })
}

export const createSession = (data: CreateSessionData) => {
  return request.post('/sessions', data)
}

export const getSession = (id: string) => {
  return request.get(`/sessions/${id}`)
}

export const updateSession = (id: string, data: UpdateSessionData) => {
  return request.put(`/sessions/${id}`, data)
}

export const deleteSession = (id: string) => {
  return request.delete(`/sessions/${id}`)
}

export interface AddMessageData {
  role: 'user' | 'assistant'
  content: string
  thinking?: string
}

export const addMessage = (sessionId: string, data: AddMessageData) => {
  return request.post(`/sessions/${sessionId}/messages`, data)
}

/**
 * Chat streaming endpoint - returns a ReadableStream via fetch.
 * Parses SSE: `data: {...}\n\n`
 */
export const chat = async (payload: ChatPayload): Promise<Response> => {
  const token = useAuthStore.getState().token
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch('/api/chat/completion', {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    const errText = await response.text()
    throw new Error(errText || `HTTP error ${response.status}`)
  }

  return response
}

/**
 * Deep research streaming endpoint - returns a ReadableStream via fetch.
 */
export const deepsearch = async (payload: DeepSearchPayload): Promise<Response> => {
  const token = useAuthStore.getState().token
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  const response = await fetch('/api/research/stream', {
    method: 'POST',
    headers,
    body: JSON.stringify(payload),
  })

  if (!response.ok) {
    const errText = await response.text()
    throw new Error(errText || `HTTP error ${response.status}`)
  }

  return response
}
