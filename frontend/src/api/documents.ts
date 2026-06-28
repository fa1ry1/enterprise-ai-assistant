import client from './client';
import type {
  Document,
  DocumentListResponse,
  DocumentUploadResponse,
} from '@/types/document';

export async function uploadDocument(file: File): Promise<DocumentUploadResponse> {
  const formData = new FormData();
  formData.append('file', file);
  const response = await client.post<DocumentUploadResponse>('/documents/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' },
  });
  return response.data;
}

export async function listDocuments(): Promise<DocumentListResponse> {
  const response = await client.get<DocumentListResponse>('/documents');
  return response.data;
}

export async function getDocument(id: number): Promise<Document> {
  const response = await client.get<Document>(`/documents/${id}`);
  return response.data;
}

export async function deleteDocument(id: number): Promise<void> {
  await client.delete(`/documents/${id}`);
}
