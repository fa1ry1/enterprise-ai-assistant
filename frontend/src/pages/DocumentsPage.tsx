import { useState, useEffect, useRef, useCallback, type ChangeEvent, type DragEvent } from 'react';
import * as docApi from '@/api/documents';
import type { Document as DocType } from '@/types/document';
import Layout from '@/components/Layout';
import { DocumentCardSkeleton } from '@/components/Skeleton';
import {
  Upload,
  FileText,
  Trash2,
  Loader2,
  Plus,
  CheckCircle2,
  AlertCircle,
  X,
  FolderOpen,
} from 'lucide-react';

const ACCEPTED_TYPES = '.pdf,.docx,.txt';
const ACCEPTED_EXTS = ['pdf', 'docx', 'txt'];
const MAX_SIZE_MB = 50;

function formatFileSize(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

function formatDate(dateStr: string | null): string {
  if (!dateStr) return '—';
  const d = new Date(dateStr);
  return d.toLocaleDateString('en-US', {
    year: 'numeric',
    month: 'short',
    day: 'numeric',
    hour: '2-digit',
    minute: '2-digit',
  });
}

interface FileMeta {
  label: string;
  color: string;
}

function getFileMeta(fileType: string): FileMeta {
  switch (fileType) {
    case 'pdf':
      return { label: 'PDF', color: 'bg-red-500' };
    case 'docx':
      return { label: 'DOCX', color: 'bg-blue-500' };
    case 'txt':
      return { label: 'TXT', color: 'bg-emerald-500' };
    default:
      return { label: 'FILE', color: 'bg-muted-foreground' };
  }
}

export default function DocumentsPage() {
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [documents, setDocuments] = useState<DocType[]>([]);
  const [loading, setLoading] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  const [deletingId, setDeletingId] = useState<number | null>(null);
  const [isDragging, setIsDragging] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<DocType | null>(null);

  const loadDocuments = useCallback(async () => {
    try {
      setLoading(true);
      const data = await docApi.listDocuments();
      setDocuments(data.items);
    } catch {
      setError('Failed to load documents.');
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadDocuments();
  }, [loadDocuments]);

  const handleFileUpload = async (file: File) => {
    setError('');
    setSuccessMsg('');

    // Client-side validation
    const ext = file.name.split('.').pop()?.toLowerCase();
    if (!ext || !ACCEPTED_EXTS.includes(ext)) {
      setError('Unsupported file type. Please upload PDF, DOCX, or TXT files.');
      return;
    }

    if (file.size > MAX_SIZE_MB * 1024 * 1024) {
      setError(`File too large. Maximum size is ${MAX_SIZE_MB} MB.`);
      return;
    }

    setUploading(true);
    try {
      const result = await docApi.uploadDocument(file);
      setSuccessMsg(`"${result.document.original_filename}" uploaded successfully.`);
      await loadDocuments();
    } catch {
      setError('Upload failed. Please try again.');
    } finally {
      setUploading(false);
    }
  };

  const handleFileSelect = (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) handleFileUpload(file);
    e.target.value = '';
  };

  const handleDragOver = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    if (!uploading) setIsDragging(true);
  };

  const handleDragLeave = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
  };

  const handleDrop = (e: DragEvent<HTMLDivElement>) => {
    e.preventDefault();
    setIsDragging(false);
    if (uploading) return;
    const file = e.dataTransfer.files?.[0];
    if (file) handleFileUpload(file);
  };

  const openFilePicker = () => {
    if (!uploading) fileInputRef.current?.click();
  };

  const confirmDelete = async () => {
    if (!deleteTarget) return;
    setError('');
    setSuccessMsg('');
    setDeletingId(deleteTarget.id);
    try {
      await docApi.deleteDocument(deleteTarget.id);
      setDocuments((prev) => prev.filter((d) => d.id !== deleteTarget.id));
      setSuccessMsg(`"${deleteTarget.original_filename}" deleted.`);
      setDeleteTarget(null);
    } catch {
      setError('Delete failed. Please try again.');
    } finally {
      setDeletingId(null);
    }
  };

  return (
    <Layout>
      <div className="h-full overflow-y-auto">
        <div className="max-w-7xl mx-auto p-6 lg:p-8 animate-fade-in">
          {/* Header */}
          <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-6">
            <div>
              <h1 className="text-2xl font-bold text-foreground">Document Management</h1>
              <p className="text-sm text-muted-foreground mt-1">
                Upload and manage your documents. Supported: PDF, DOCX, TXT (max {MAX_SIZE_MB} MB).
              </p>
            </div>
            <button
              onClick={openFilePicker}
              disabled={uploading}
              className="inline-flex items-center justify-center gap-2 px-4 py-2.5 bg-primary text-primary-foreground hover:bg-primary/90 rounded-lg text-sm font-medium transition-smooth disabled:opacity-60 disabled:cursor-not-allowed"
            >
              <Plus className="w-4 h-4" />
              Upload Document
            </button>
          </div>

          {/* Messages */}
          {error && (
            <div className="mb-4 p-3 rounded-lg bg-destructive/10 border border-destructive/20 text-destructive text-sm flex items-start gap-2">
              <AlertCircle className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{error}</span>
            </div>
          )}
          {successMsg && (
            <div className="mb-4 p-3 rounded-lg bg-emerald-500/10 border border-emerald-500/20 text-emerald-600 dark:text-emerald-400 text-sm flex items-start gap-2">
              <CheckCircle2 className="w-4 h-4 flex-shrink-0 mt-0.5" />
              <span>{successMsg}</span>
            </div>
          )}

          {/* Upload area */}
          <div
            onDragOver={handleDragOver}
            onDragLeave={handleDragLeave}
            onDrop={handleDrop}
            onClick={openFilePicker}
            className={`relative mb-8 rounded-xl border-2 border-dashed p-8 sm:p-10 text-center cursor-pointer transition-smooth ${
              isDragging
                ? 'border-primary bg-primary/5'
                : 'border-border hover:border-primary/50 hover:bg-secondary/50'
            }`}
          >
            <input
              ref={fileInputRef}
              type="file"
              accept={ACCEPTED_TYPES}
              onChange={handleFileSelect}
              className="hidden"
              disabled={uploading}
            />
            {uploading ? (
              <div className="flex flex-col items-center gap-3">
                <div className="w-12 h-12 rounded-full gradient-bg flex items-center justify-center text-white">
                  <Loader2 className="w-6 h-6 animate-spin" />
                </div>
                <p className="text-sm font-medium text-foreground">Uploading...</p>
                <p className="text-xs text-muted-foreground">Processing your document</p>
              </div>
            ) : (
              <div className="flex flex-col items-center gap-3">
                <div
                  className={`w-14 h-14 rounded-full flex items-center justify-center text-white transition-smooth ${
                    isDragging ? 'gradient-bg scale-110' : 'gradient-bg'
                  }`}
                >
                  <Upload className="w-6 h-6" />
                </div>
                <div>
                  <p className="text-sm font-medium text-foreground">
                    {isDragging ? 'Drop your file here' : 'Drag & drop a document, or click to browse'}
                  </p>
                  <p className="text-xs text-muted-foreground mt-1">
                    PDF, DOCX, TXT up to {MAX_SIZE_MB} MB
                  </p>
                </div>
              </div>
            )}
          </div>

          {/* Document list header */}
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-lg font-semibold text-foreground">
              Your Documents
              {!loading && (
                <span className="ml-2 text-sm text-muted-foreground font-normal">
                  ({documents.length})
                </span>
              )}
            </h2>
          </div>

          {/* Document grid */}
          {loading ? (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {[...Array(6)].map((_, i) => (
                <DocumentCardSkeleton key={i} />
              ))}
            </div>
          ) : documents.length === 0 ? (
            <div className="bg-card border border-border rounded-xl card-shadow p-12 text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-2xl bg-secondary flex items-center justify-center">
                <FolderOpen className="w-8 h-8 text-muted-foreground" />
              </div>
              <p className="text-base font-medium text-foreground">No documents yet</p>
              <p className="text-sm text-muted-foreground mt-1 max-w-sm mx-auto">
                Upload your first document to get started with AI-powered search and chat.
              </p>
              <button
                onClick={openFilePicker}
                className="mt-6 inline-flex items-center gap-2 px-4 py-2.5 bg-primary text-primary-foreground hover:bg-primary/90 rounded-lg text-sm font-medium transition-smooth"
              >
                <Plus className="w-4 h-4" />
                Upload your first document
              </button>
            </div>
          ) : (
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
              {documents.map((doc) => {
                const meta = getFileMeta(doc.file_type);
                return (
                  <div
                    key={doc.id}
                    className="bg-card border border-border rounded-xl card-shadow p-5 hover:card-shadow-lg hover:border-primary/30 transition-smooth flex flex-col gap-4 group"
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div className="flex items-center gap-3 min-w-0">
                        <div
                          className={`w-11 h-11 rounded-lg ${meta.color} flex items-center justify-center text-white flex-shrink-0`}
                        >
                          <FileText className="w-5 h-5" />
                        </div>
                        <div className="min-w-0">
                          <p className="text-sm font-medium text-foreground truncate" title={doc.original_filename}>
                            {doc.original_filename}
                          </p>
                          <span className="inline-block mt-1 px-1.5 py-0.5 rounded text-[10px] font-bold tracking-wide bg-secondary text-secondary-foreground">
                            {meta.label}
                          </span>
                        </div>
                      </div>
                      <button
                        onClick={() => setDeleteTarget(doc)}
                        className="p-2 rounded-lg text-muted-foreground hover:text-destructive hover:bg-destructive/10 transition-smooth flex-shrink-0"
                        title="Delete document"
                        aria-label={`Delete ${doc.original_filename}`}
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </div>

                    <div className="flex items-center justify-between text-xs text-muted-foreground pt-3 border-t border-border">
                      <span>{formatFileSize(doc.file_size)}</span>
                      <span>{formatDate(doc.created_at)}</span>
                    </div>

                    <div className="flex items-center justify-between">
                      {doc.content_chars > 0 ? (
                        <span className="text-xs text-muted-foreground">
                          {doc.content_chars.toLocaleString()} chars
                        </span>
                      ) : (
                        <span />
                      )}
                      {doc.status === 'processed' ? (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-emerald-500/10 text-emerald-600 dark:text-emerald-400 font-medium">
                          <CheckCircle2 className="w-3 h-3" />
                          Processed
                        </span>
                      ) : (
                        <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-xs bg-amber-500/10 text-amber-600 dark:text-amber-400 font-medium">
                          <Loader2 className="w-3 h-3" />
                          {doc.status}
                        </span>
                      )}
                    </div>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {/* Delete confirmation modal */}
      {deleteTarget && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4">
          <div
            className="absolute inset-0 bg-black/50 backdrop-blur-sm"
            onClick={() => deletingId === null && setDeleteTarget(null)}
          />
          <div className="relative bg-card border border-border rounded-xl card-shadow-lg p-6 w-full max-w-sm animate-fade-in">
            <div className="flex items-start gap-4">
              <div className="w-10 h-10 rounded-full bg-destructive/10 flex items-center justify-center flex-shrink-0">
                <Trash2 className="w-5 h-5 text-destructive" />
              </div>
              <div className="flex-1">
                <h3 className="text-base font-semibold text-foreground">Delete document?</h3>
                <p className="text-sm text-muted-foreground mt-1">
                  &ldquo;{deleteTarget.original_filename}&rdquo; will be permanently removed.
                  This action cannot be undone.
                </p>
              </div>
              <button
                onClick={() => setDeleteTarget(null)}
                className="p-1 rounded-lg text-muted-foreground hover:text-foreground hover:bg-secondary transition-smooth"
                aria-label="Close"
              >
                <X className="w-4 h-4" />
              </button>
            </div>
            <div className="flex justify-end gap-3 mt-6">
              <button
                onClick={() => setDeleteTarget(null)}
                disabled={deletingId !== null}
                className="px-4 py-2 rounded-lg text-sm font-medium text-foreground bg-secondary hover:bg-secondary/80 transition-smooth disabled:opacity-50"
              >
                Cancel
              </button>
              <button
                onClick={confirmDelete}
                disabled={deletingId !== null}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg text-sm font-medium bg-destructive text-destructive-foreground hover:bg-destructive/90 transition-smooth disabled:opacity-60 disabled:cursor-not-allowed"
              >
                {deletingId === deleteTarget.id ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Deleting...
                  </>
                ) : (
                  <>
                    <Trash2 className="w-4 h-4" />
                    Delete
                  </>
                )}
              </button>
            </div>
          </div>
        </div>
      )}
    </Layout>
  );
}
