"use client";

import { useEffect, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import { getJobStatus, type JobStatusResponse } from "@/lib/api";
import { normalizeStep, stepIndex, stepLabel } from "@/lib/utils";

const POLL_INTERVAL_MS = 2000;

const PIPELINE_STEPS = [
  { key: "analysis", label: "Analyzing", icon: "Lens" },
  { key: "restoration", label: "Restoring", icon: "Repair" },
  { key: "enhancement", label: "Enhancing", icon: "Glow" },
  { key: "story", label: "Story", icon: "Words" },
  { key: "video", label: "Film", icon: "Motion" },
  { key: "qa", label: "Review", icon: "QA" },
  { key: "album", label: "Album", icon: "Book" },
  { key: "delivery", label: "Delivery", icon: "Ready" },
];

export default function ProcessingPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;

  const [status, setStatus] = useState<JobStatusResponse | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (!jobId) return;

    const poll = async () => {
      try {
        const data = await getJobStatus(jobId);
        setStatus(data);

        if (data.status === "completed" || data.status === "partially_completed") {
          setTimeout(() => router.push(`/album/${jobId}`), 1500);
          return;
        }

        if (data.status === "failed") {
          setError(data.error_message || "Processing failed");
          return;
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch status");
      }
    };

    poll();
    const interval = setInterval(poll, POLL_INTERVAL_MS);
    return () => clearInterval(interval);
  }, [jobId, router]);

  const currentStep = normalizeStep(status?.current_step ?? null);
  const currentStepIdx = status ? stepIndex(status.current_step) : 0;
  const progressPercent = status?.progress_percent ?? 0;

  return (
    <div className="mx-auto max-w-3xl animate-fade-in">
      <div className="mb-8 text-center">
        <h1 className="font-display text-3xl font-bold text-gray-900">
          {status?.status === "completed"
            ? "Your memories are ready"
            : "Restoring your memories"}
        </h1>
        <p className="mt-2 text-gray-600">
          {status?.status === "completed"
            ? "Redirecting to your album..."
            : `Processing ${status?.total_images ?? 0} photos`}
        </p>
      </div>

      <div className="glass-card mb-8 p-6">
        <div className="mb-2 flex justify-between text-sm">
          <span className="font-medium text-gray-700">
            {stepLabel(status?.current_step ?? null)}
          </span>
          <span className="text-gray-500">{Math.round(progressPercent)}%</span>
        </div>
        <div className="h-3 overflow-hidden rounded-full bg-gray-200">
          <div
            className="h-full rounded-full bg-gradient-to-r from-brand-500 to-amber-500 transition-all duration-700 ease-out"
            style={{ width: `${progressPercent}%` }}
          />
        </div>
        {status && (
          <p className="mt-2 text-center text-xs text-gray-400">
            {status.processed_images} / {status.total_images} images processed
          </p>
        )}
      </div>

      <div className="glass-card p-6">
        <h2 className="mb-6 text-sm font-semibold uppercase tracking-wider text-gray-500">
          Album Journey
        </h2>
        <div className="space-y-4">
          {PIPELINE_STEPS.map((step, idx) => {
            const isActive = currentStep === step.key;
            const isCompleted = currentStepIdx > idx + 1;

            return (
              <div
                key={step.key}
                className={`flex items-center gap-4 rounded-lg p-3 transition-all duration-300 ${
                  isActive
                    ? "bg-brand-50 ring-1 ring-brand-200"
                    : isCompleted
                    ? "bg-green-50"
                    : ""
                }`}
              >
                <div
                  className={`flex h-10 w-10 items-center justify-center rounded-full text-[11px] font-semibold ${
                    isActive
                      ? "animate-pulse-slow bg-brand-100 text-brand-700"
                      : isCompleted
                      ? "bg-green-100 text-green-700"
                      : "bg-gray-100 text-gray-400"
                  }`}
                >
                  {isCompleted ? "Done" : step.icon}
                </div>
                <div>
                  <p
                    className={`font-medium ${
                      isActive
                        ? "text-brand-700"
                        : isCompleted
                        ? "text-green-700"
                        : "text-gray-400"
                    }`}
                  >
                    {step.label}
                  </p>
                  {isActive && (
                    <p className="text-xs text-brand-500">In progress...</p>
                  )}
                  {isCompleted && (
                    <p className="text-xs text-green-500">Complete</p>
                  )}
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {error && (
        <div className="mt-6 rounded-xl bg-red-50 p-6 text-center">
          <p className="font-semibold text-red-700">Processing Error</p>
          <p className="mt-1 text-sm text-red-600">{error}</p>
          <button onClick={() => router.push("/")} className="btn-secondary mt-4">
            Try Again
          </button>
        </div>
      )}
    </div>
  );
}
