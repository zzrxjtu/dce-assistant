import axiosInstance from './index'

export interface Memory {
  id: string
  summary: string
  key_insights: string[]
  token_count: number
  created_at: string
}

export const memoryApi = {
  list: () => axiosInstance.get<Memory[]>('/memory/'),
  create: (data: { summary: string; key_insights?: string[] }) =>
    axiosInstance.post<Memory>('/memory/', data),
  search: (query: string, topK = 5) =>
    axiosInstance.post('/memory/search', { query, top_k: topK }),
  delete: (id: string) => axiosInstance.delete(`/memory/${id}`),
}
