import { create } from 'zustand'
import { persist } from 'zustand/middleware'

export interface UserInfo {
  id: number
  username: string
  email: string
}

interface AuthState {
  token: string | null
  user: UserInfo | null
  isLoggedIn: boolean
  login: (token: string, user: UserInfo) => void
  logout: () => void
  setUser: (user: UserInfo) => void
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set) => ({
      token: null,
      user: null,
      isLoggedIn: false,

      login: (token: string, user: UserInfo) => {
        set({ token, user, isLoggedIn: true })
      },

      logout: () => {
        set({ token: null, user: null, isLoggedIn: false })
      },

      setUser: (user: UserInfo) => {
        set({ user })
      },
    }),
    {
      name: 'dce-auth',
      partialize: (state) => ({
        token: state.token,
        user: state.user,
        isLoggedIn: state.isLoggedIn,
      }),
    }
  )
)
