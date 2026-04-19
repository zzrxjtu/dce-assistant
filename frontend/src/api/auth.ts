import request from './index'
import type { UserInfo } from '@/stores/useAuthStore'

export interface RegisterData {
  username: string
  email: string
  password: string
}

export interface LoginData {
  username: string
  password: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: UserInfo
}

export const register = (data: RegisterData): Promise<AuthResponse> => {
  return request.post('/auth/register', data)
}

export const login = (data: LoginData): Promise<AuthResponse> => {
  // OAuth2 password flow typically expects form data
  const formData = new FormData()
  formData.append('username', data.username)
  formData.append('password', data.password)
  return request.post('/auth/login', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
}

export const getMe = (): Promise<UserInfo> => {
  return request.get('/auth/me')
}
