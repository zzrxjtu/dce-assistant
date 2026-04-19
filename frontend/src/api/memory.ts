import axiosInstance from './index'

export interface Memory {
  id: string
  title: string
  content: string
  tags: string[]
  created_at: string
}

export const memoryApi = {
  list: () => axiosInstance.get<Memory[]>('/memory/'),
  create: (data: { title: string; content: string; tags?: string[] }) =>
    axiosInstance.post<Memory>('/memory/', data),
  search: (query: string, topK = 5) =>
    axiosInstance.post('/memory/search', { query, top_k: topK }),
  delete: (id: string) => axiosInstance.delete(`/memory/${id}`),
}
