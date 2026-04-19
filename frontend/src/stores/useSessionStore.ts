import { create } from 'zustand'
import {
  getSessions,
  createSession as apiCreateSession,
  getSession as apiGetSession,
  deleteSession as apiDeleteSession,
  updateSession as apiUpdateSession,
} from '@/api/session'

export interface ChatSession {
  id: string
  title: string
  session_type: string
  created_at: string
  updated_at: string
  message_count?: number
}

export interface ChatMessage {
  id: string
  role: 'user' | 'assistant' | 'system'
  content: string
  thinking?: string
  created_at: string
  meta?: Record<string, unknown>
}

interface SessionState {
  sessions: ChatSession[]
  currentSession: ChatSession | null
  messages: ChatMessage[]
  loading: boolean
  fetchSessions: () => Promise<void>
  createSession: (title?: string, type?: string) => Promise<ChatSession>
  loadSession: (id: string) => Promise<void>
  deleteSession: (id: string) => Promise<void>
  renameSession: (id: string, title: string) => Promise<void>
  addMessageLocally: (message: ChatMessage) => void
  clearMessages: () => void
  updateLastMessage: (content: string, thinking?: string) => void
  setLoading: (loading: boolean) => void
}

export const useSessionStore = create<SessionState>((set, get) => ({
  sessions: [],
  currentSession: null,
  messages: [],
  loading: false,

  fetchSessions: async () => {
    try {
      set({ loading: true })
      const data = await getSessions({ limit: 100 })
      set({ sessions: Array.isArray(data) ? data : [] })
    } catch (err) {
      console.error('Failed to fetch sessions:', err)
    } finally {
      set({ loading: false })
    }
  },

  createSession: async (title = '新对话', type = 'chat') => {
    const session = await apiCreateSession({ title, session_type: type })
    set((state) => ({ sessions: [session, ...state.sessions] }))
    return session
  },

  loadSession: async (id: string) => {
    try {
      set({ loading: true })
      const data = await apiGetSession(id)
      const session = { ...data }
      const messages = data.messages ?? []
      delete (session as any).messages
      set({
        currentSession: session,
        messages,
      })
    } catch (err) {
      console.error('Failed to load session:', err)
    } finally {
      set({ loading: false })
    }
  },

  deleteSession: async (id: string) => {
    await apiDeleteSession(id)
    set((state) => ({
      sessions: state.sessions.filter((s) => s.id !== id),
      currentSession:
        state.currentSession?.id === id ? null : state.currentSession,
    }))
  },

  renameSession: async (id: string, title: string) => {
    await apiUpdateSession(id, { title })
    set((state) => ({
      sessions: state.sessions.map((s) =>
        s.id === id ? { ...s, title } : s
      ),
      currentSession:
        state.currentSession?.id === id
          ? { ...state.currentSession, title }
          : state.currentSession,
    }))
  },

  addMessageLocally: (message: ChatMessage) => {
    set((state) => {
      if (state.messages.some((m) => m.id === message.id)) return state
      return { messages: [...state.messages, message] }
    })
  },

  clearMessages: () => {
    set({ messages: [], currentSession: null })
  },

  updateLastMessage: (content: string, thinking?: string) => {
    set((state) => {
      const msgs = [...state.messages]
      if (msgs.length === 0) return {}
      const last = msgs[msgs.length - 1]
      if (last.role !== 'assistant') return {}
      const updated = { ...last, content }
      if (thinking !== undefined) updated.thinking = thinking
      msgs[msgs.length - 1] = updated
      return { messages: msgs }
    })
  },

  setLoading: (loading: boolean) => set({ loading }),
}))
