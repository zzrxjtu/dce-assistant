import axiosInstance from './index'

export interface KnowledgeBase {
  id: string
  name: string
  description: string
  created_at: string
}

export interface Document {
  id: string
  kb_id: string
  filename: string
  status: 'processing' | 'completed' | 'failed'
  chunk_count: number
  created_at: string
}

export const knowledgeApi = {
  listBases: () => axiosInstance.get<KnowledgeBase[]>('/knowledge/bases'),
  createBase: (data: { name: string; description: string }) =>
    axiosInstance.post<KnowledgeBase>('/knowledge/bases', data),
  deleteBase: (id: string) => axiosInstance.delete(`/knowledge/bases/${id}`),
  listDocuments: (kbId: string) =>
    axiosInstance.get<Document[]>(`/knowledge/bases/${kbId}/documents`),
  uploadDocument: (kbId: string, file: File) => {
    const form = new FormData()
    form.append('file', file)
    return axiosInstance.post<Document>(`/knowledge/bases/${kbId}/documents`, form, {
      headers: { 'Content-Type': 'multipart/form-data' },
    })
  },
  deleteDocument: (docId: string) => axiosInstance.delete(`/knowledge/documents/${docId}`),
}
