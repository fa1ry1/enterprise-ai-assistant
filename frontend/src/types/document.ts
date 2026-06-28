export interface Document {
  id: number;
  user_id: number;
  original_filename: string;
  stored_filename: string;
  file_type: string;
  file_size: number;
  content_chars: number;
  status: string;
  created_at: string | null;
  updated_at: string | null;
}

export interface DocumentListResponse {
  items: Document[];
  total: number;
}

export interface DocumentUploadResponse {
  message: string;
  document: Document;
}
