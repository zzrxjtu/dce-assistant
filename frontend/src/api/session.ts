import request from './index'
import { useAuthStore } from '@/stores/useAuthStore'

export interface SessionParams {
  limit?: number
  offset?: number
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
  session_id?: string
  question: string
  search_knowledge?: boolean
  search_web?: boolean
  kb_ids?: string[]
  attachment_ids?: string[]
}

export interface DeepSearchPayload {
  session_id: string
  query: string
  max_iterations?: number
}

export const getSessions = (params?: SessionParams) => {
  return request.get('/sessions/', { params })
}

export const createSession = (data: CreateSessionData) => {
  return request.post('/sessions/', data)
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
 * Upload a file attachment to a session.
 * Returns AttachmentResponse with { id, session_id, filename, status, ... }
 */
export const uploadAttachment = (sessionId: string, file: File) => {
  const form = new FormData()
  form.append('file', file)
  return request.post(`/sessions/${sessionId}/attachments`, form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

/**
 * Chat streaming endpoint - returns a ReadableStream via fetch.
 * Parses SSE: `data: {...}\n\n`
 * Uses /completion/authed when token is present and attachment_ids are provided.
 */
export const chat = async (payload: ChatPayload): Promise<Response> => {
  const token = useAuthStore.getState().token
  const headers: Record<string, string> = {
    'Content-Type': 'application/json',
  }
  if (token) {
    headers['Authorization'] = `Bearer ${token}`
  }

  // Use authed endpoint whenever we have a token
  const endpoint = token
    ? '/api/chat/completion/authed'
    : '/api/chat/completion'

  const response = await fetch(endpoint, {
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
