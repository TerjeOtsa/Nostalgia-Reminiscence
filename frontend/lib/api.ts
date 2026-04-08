/**
 * API client for the Memory Revival backend.
 *
 * Provides typed functions for all API endpoints.
 */

const RAW_API_BASE = process.env.NEXT_PUBLIC_API_URL || "/api/v1";
const NETWORK_ERROR_MESSAGE =
  "Could not reach the backend. Check that the API is running and that NEXT_PUBLIC_API_URL is correct.";

function getApiBase(): string {
  const normalized = RAW_API_BASE.replace(/\/+$/, "");

  if (typeof window === "undefined") {
    return normalized;
  }

  try {
    const apiUrl = new URL(normalized, window.location.origin);
    const isAbsolute = /^[a-zA-Z][a-zA-Z\d+.-]*:/.test(RAW_API_BASE);
    const isLocalDevBackend =
      isAbsolute &&
      ["localhost", "127.0.0.1"].includes(apiUrl.hostname) &&
      apiUrl.pathname.startsWith("/api/");

    if (isLocalDevBackend && apiUrl.origin !== window.location.origin) {
      return apiUrl.pathname.replace(/\/+$/, "");
    }
  } catch {
    return normalized;
  }

  return normalized;
}

export type JobStatus =
  | "pending"
  | "uploading"
  | "analyzing"
  | "restoring"
  | "enhancing"
  | "generating_story"
  | "generating_video"
  | "qa_check"
  | "building_album"
  | "delivering"
  | "completed"
  | "failed"
  | "partially_completed";

export interface JobResponse {
  id: string;
  user_id: string;
  status: JobStatus;
  title: string | null;
  total_images: number;
  processed_images: number;
  current_step: string | null;
  error_message: string | null;
  progress_percent: number;
  created_at: string;
  updated_at: string;
  completed_at: string | null;
}

export interface JobStatusResponse {
  id: string;
  status: JobStatus;
  current_step: string | null;
  total_images: number;
  processed_images: number;
  progress_percent: number;
  error_message: string | null;
}

export interface ImageResponse {
  id: string;
  job_id: string;
  filename: string;
  original_url: string;
  restored_url: string | null;
  enhanced_url: string | null;
  thumbnail_url: string | null;
  video_url: string | null;
  status: string;
  width: number | null;
  height: number | null;
  quality_score: number | null;
  analysis: Record<string, unknown> | null;
  story_caption: string | null;
  sort_order: number;
  created_at: string;
}

export interface AlbumResponse {
  id: string;
  job_id: string;
  title: string;
  description: string | null;
  share_token: string;
  structure: AlbumStructure;
  is_published: boolean;
  video_url: string | null;
  download_url: string | null;
  images: ImageResponse[];
  created_at: string;
}

export interface PublicAlbumResponse {
  title: string;
  description: string | null;
  structure: AlbumStructure;
  video_url: string | null;
  images: ImageResponse[];
  created_at: string;
}

export interface AlbumStructure {
  version: string;
  pages: AlbumPage[];
  theme: string;
  music: string | null;
  total_images: number;
}

export interface AlbumPage {
  type: "cover" | "video" | "gallery" | "before_after";
  title?: string;
  description?: string;
  image?: string | null;
  video_url?: string;
  layout?: string;
  images?: AlbumPageImage[];
  comparisons?: AlbumComparison[];
}

export interface AlbumPageImage {
  id: string;
  original_url: string;
  restored_url: string | null;
  enhanced_url: string | null;
  thumbnail_url: string | null;
  caption: string;
}

export interface AlbumComparison {
  before: string;
  after: string;
  caption: string;
}

async function apiFetch<T>(
  path: string,
  options: RequestInit = {}
): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${getApiBase()}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
      ...options,
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(NETWORK_ERROR_MESSAGE);
    }
    throw error;
  }

  if (!res.ok) {
    const error = await parseApiError(res);
    throw new Error(error.detail || `API error: ${res.status}`);
  }

  return res.json();
}

async function parseApiError(res: Response): Promise<{ detail?: string }> {
  const contentType = res.headers.get("content-type") || "";

  if (contentType.includes("application/json")) {
    return res.json().catch(() => ({ detail: res.statusText }));
  }

  const detail = await res.text().catch(() => res.statusText);
  return { detail: detail || res.statusText };
}

export async function uploadPhotos(
  files: File[],
  title?: string
): Promise<JobResponse> {
  const formData = new FormData();
  files.forEach((file) => formData.append("files", file));
  if (title) formData.append("title", title);

  let res: Response;
  try {
    res = await fetch(`${getApiBase()}/upload`, {
      method: "POST",
      body: formData,
    });
  } catch (error) {
    if (error instanceof TypeError) {
      throw new Error(NETWORK_ERROR_MESSAGE);
    }
    throw error;
  }

  if (!res.ok) {
    const error = await parseApiError(res);
    throw new Error(error.detail || "Upload failed");
  }

  return res.json();
}

export async function getJobStatus(jobId: string): Promise<JobStatusResponse> {
  return apiFetch(`/jobs/status/${jobId}`);
}

export async function getJob(jobId: string): Promise<JobResponse> {
  return apiFetch(`/jobs/${jobId}`);
}

export async function getJobImages(jobId: string): Promise<ImageResponse[]> {
  return apiFetch(`/jobs/${jobId}/images`);
}

export async function getAlbum(albumId: string): Promise<AlbumResponse> {
  return apiFetch(`/albums/${albumId}`);
}

export async function getAlbumByJob(jobId: string): Promise<AlbumResponse> {
  return apiFetch(`/albums/job/${jobId}`);
}

export async function getSharedAlbum(
  shareToken: string
): Promise<PublicAlbumResponse> {
  return apiFetch(`/albums/shared/${shareToken}`);
}

export async function getAlbumDownload(
  albumId: string
): Promise<{ download_url: string }> {
  return apiFetch(`/albums/download/${albumId}`);
}

/**
 * Resolve a backend file path to a full URL the browser can load.
 *
 * Handles every format the DB might contain:
 *   `/files/uploads/...`           — new correct format
 *   `/files/processed/...`         — new correct format
 *   `uploads\uploads\job\file`     — old Windows double-uploads
 *   `processed\file`               — old Windows processed path
 *   `uploads/uploads/job/file`     — old double-uploads (forward slash)
 *   `processed/file`               — old processed path
 *   `C:\...\backend\uploads\...`   — absolute Windows path
 *   `http(s)://...`                — already absolute
 */
export function resolveFileUrl(path: string | null | undefined): string {
  if (!path) return "";

  if (
    path.startsWith("http://") ||
    path.startsWith("https://") ||
    path.startsWith("data:")
  ) {
    return path;
  }

  // Normalise backslashes → forward slashes
  let p = path.replace(/\\/g, "/");

  // Strip absolute Windows prefix up through /backend/
  const backendIdx = p.indexOf("/backend/");
  if (backendIdx !== -1) {
    p = p.slice(backendIdx + "/backend/".length);
  }

  // Strip leading slashes for uniform handling
  p = p.replace(/^\/+/, "");

  // Strip "files/" prefix if already there, we'll re-add it
  if (p.startsWith("files/")) {
    p = p.slice("files/".length);
  }

  // Collapse "uploads/uploads/" → "uploads/" (old double-uploads bug)
  while (p.startsWith("uploads/uploads/")) {
    p = p.slice("uploads/".length);
  }

  // Now p should start with "uploads/" or "processed/" or something else
  // Ensure the /files/ prefix
  if (p.startsWith("uploads/") || p.startsWith("processed/")) {
    p = "/files/" + p;
  } else {
    p = "/files/" + p;
  }

  return p.startsWith("/") ? p : `/${p}`;
}
