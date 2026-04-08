"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { useDropzone } from "react-dropzone";
import { useRouter } from "next/navigation";
import { uploadPhotos } from "@/lib/api";

const ACCEPTED_TYPES = {
  "image/jpeg": [".jpg", ".jpeg"],
  "image/png": [".png"],
  "image/tiff": [".tiff", ".tif"],
  "image/bmp": [".bmp"],
  "image/webp": [".webp"],
};

const MAX_FILES = 50;
const MAX_FILE_SIZE = 50 * 1024 * 1024; // 50MB

/**
 * Drag & drop upload zone with progress tracking.
 */
export function UploadZone() {
  const router = useRouter();
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);

  const previews = useMemo(
    () =>
      files.map((file) => ({
        key: `${file.name}-${file.size}-${file.lastModified}`,
        file,
        url: URL.createObjectURL(file),
      })),
    [files]
  );

  useEffect(() => {
    return () => {
      previews.forEach((preview) => URL.revokeObjectURL(preview.url));
    };
  }, [previews]);

  const onDrop = useCallback(
    (acceptedFiles: File[]) => {
      setError(null);
      const total = [...files, ...acceptedFiles];
      if (total.length > MAX_FILES) {
        setError(`Maximum ${MAX_FILES} files allowed`);
        return;
      }
      setFiles(total);
    },
    [files]
  );

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: ACCEPTED_TYPES,
    maxSize: MAX_FILE_SIZE,
    maxFiles: MAX_FILES,
    onDropRejected: (rejections) => {
      const msg = rejections[0]?.errors[0]?.message || "Invalid file";
      setError(msg);
    },
  });

  const removeFile = (index: number) => {
    setFiles((prev) => prev.filter((_, i) => i !== index));
  };

  const handleUpload = async () => {
    if (files.length === 0) return;

    setUploading(true);
    setProgress(0);
    setError(null);
    let progressInterval: ReturnType<typeof setInterval> | null = null;

    try {
      // Simulate progress during upload
      progressInterval = setInterval(() => {
        setProgress((prev) => Math.min(prev + 10, 90));
      }, 300);

      const job = await uploadPhotos(files);

      if (progressInterval) {
        clearInterval(progressInterval);
      }
      setProgress(100);

      // Navigate to processing page
      setTimeout(() => {
        router.push(`/processing/${job.id}`);
      }, 500);
    } catch (err) {
      if (progressInterval) {
        clearInterval(progressInterval);
      }
      setError(err instanceof Error ? err.message : "Upload failed");
      setUploading(false);
      setProgress(0);
    }
  };

  return (
    <div className="glass-card overflow-hidden">
      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={`
          cursor-pointer border-2 border-dashed p-12 text-center transition-all duration-200
          ${isDragActive
            ? "border-brand-500 bg-brand-50"
            : "border-gray-300 hover:border-brand-400 hover:bg-gray-50"
          }
          ${files.length > 0 ? "rounded-t-2xl" : "rounded-2xl"}
        `}
      >
        <input {...getInputProps()} />
        <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-brand-100">
          <svg
            className="h-8 w-8 text-brand-600"
            fill="none"
            viewBox="0 0 24 24"
            strokeWidth={1.5}
            stroke="currentColor"
          >
            <path
              strokeLinecap="round"
              strokeLinejoin="round"
              d="M3 16.5v2.25A2.25 2.25 0 0 0 5.25 21h13.5A2.25 2.25 0 0 0 21 18.75V16.5m-13.5-9L12 3m0 0 4.5 4.5M12 3v13.5"
            />
          </svg>
        </div>
        <p className="text-lg font-semibold text-gray-700">
          {isDragActive ? "Drop your photos here" : "Drag & drop your photos"}
        </p>
        <p className="mt-2 text-sm text-gray-500">
          or click to browse · JPG, PNG, TIFF, BMP, WebP · max {MAX_FILES} files · {MAX_FILE_SIZE / 1024 / 1024}MB each
        </p>
      </div>

      {/* File list */}
      {files.length > 0 && (
        <div className="border-t border-gray-200 p-6">
          <div className="mb-4 flex items-center justify-between">
            <span className="text-sm font-medium text-gray-700">
              {files.length} photo{files.length !== 1 ? "s" : ""} selected
            </span>
            <button
              onClick={() => setFiles([])}
              className="text-sm text-red-500 hover:text-red-700"
              disabled={uploading}
            >
              Remove all
            </button>
          </div>

          <div className="mb-4 grid grid-cols-4 gap-3 sm:grid-cols-6 md:grid-cols-8">
            {previews.map((preview, idx) => (
              <div key={preview.key} className="group relative">
                <div className="aspect-square overflow-hidden rounded-lg bg-gray-100">
                  <img
                    src={preview.url}
                    alt={preview.file.name}
                    className="h-full w-full object-cover"
                  />
                </div>
                {!uploading && (
                  <button
                    onClick={(e) => {
                      e.stopPropagation();
                      removeFile(idx);
                    }}
                    className="absolute -right-1 -top-1 hidden h-5 w-5 items-center justify-center rounded-full bg-red-500 text-xs text-white group-hover:flex"
                  >
                    ×
                  </button>
                )}
                <p className="mt-1 truncate text-xs text-gray-500">
                  {preview.file.name}
                </p>
              </div>
            ))}
          </div>

          {/* Progress bar */}
          {uploading && (
            <div className="mb-4">
              <div className="h-2 overflow-hidden rounded-full bg-gray-200">
                <div
                  className="h-full rounded-full bg-brand-600 transition-all duration-300"
                  style={{ width: `${progress}%` }}
                />
              </div>
              <p className="mt-2 text-center text-sm text-gray-600">
                {progress < 100
                  ? `Uploading... ${progress}%`
                  : "Upload complete! Redirecting..."}
              </p>
            </div>
          )}

          {/* Error */}
          {error && (
            <div className="mb-4 rounded-lg bg-red-50 p-3 text-sm text-red-700">
              {error}
            </div>
          )}

          {/* Upload button */}
          <button
            onClick={handleUpload}
            disabled={uploading || files.length === 0}
            className="btn-primary w-full"
          >
            {uploading ? (
              <span className="flex items-center gap-2">
                <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24">
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                    fill="none"
                  />
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4z"
                  />
                </svg>
                Processing...
              </span>
            ) : (
              `Restore ${files.length} Photo${files.length !== 1 ? "s" : ""}`
            )}
          </button>
        </div>
      )}
    </div>
  );
}
