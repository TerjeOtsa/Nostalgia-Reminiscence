"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { type JobStatusResponse, getJobStatus } from "@/lib/api";
import { formatDate, stepLabel } from "@/lib/utils";

/**
 * Jobs listing page - shows all user's processing jobs.
 *
 * In the MVP, this fetches from the API. A future version would add
 * pagination and SSR.
 */
export default function JobsPage() {
  const router = useRouter();
  const [jobs, setJobs] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    async function fetchJobs() {
      try {
        const res = await fetch("/api/v1/jobs?page=1&per_page=50");
        if (res.ok) {
          const data = await res.json();
          setJobs(data.jobs || []);
        }
      } catch (err) {
        console.error("Failed to fetch jobs:", err);
      } finally {
        setLoading(false);
      }
    }

    fetchJobs();
  }, []);

  if (loading) {
    return (
      <div className="flex min-h-[300px] items-center justify-center">
        <div className="h-10 w-10 animate-spin rounded-full border-4 border-brand-200 border-t-brand-600" />
      </div>
    );
  }

  if (jobs.length === 0) {
    return (
      <div className="mx-auto max-w-md text-center animate-fade-in">
        <div className="mb-4 text-5xl">📸</div>
        <h1 className="font-display text-2xl font-bold text-gray-900">
          No jobs yet
        </h1>
        <p className="mt-2 text-gray-600">
          Upload your first photos to get started.
        </p>
        <button onClick={() => router.push("/")} className="btn-primary mt-6">
          Upload Photos
        </button>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl animate-fade-in">
      <div className="mb-8 flex items-center justify-between">
        <h1 className="font-display text-3xl font-bold text-gray-900">
          My Jobs
        </h1>
        <button onClick={() => router.push("/")} className="btn-primary">
          + New Upload
        </button>
      </div>

      <div className="space-y-4">
        {jobs.map((job: any) => (
          <div
            key={job.id}
            onClick={() => {
              if (job.status === "completed" || job.status === "partially_completed") {
                router.push(`/album/${job.id}`);
              } else if (job.status !== "failed") {
                router.push(`/processing/${job.id}`);
              }
            }}
            className="glass-card cursor-pointer p-5 transition-all hover:shadow-lg"
          >
            <div className="flex items-center justify-between">
              <div>
                <h3 className="font-semibold text-gray-900">
                  {job.title || "Untitled Job"}
                </h3>
                <p className="mt-1 text-sm text-gray-500">
                  {job.total_images} photos · {formatDate(job.created_at)}
                </p>
              </div>
              <div className="text-right">
                <StatusBadge status={job.status} />
                <p className="mt-1 text-xs text-gray-400">
                  {stepLabel(job.current_step)}
                </p>
              </div>
            </div>

            {/* Progress bar */}
            {job.status !== "completed" && job.status !== "failed" && (
              <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-gray-200">
                <div
                  className="h-full rounded-full bg-brand-500 transition-all"
                  style={{ width: `${job.progress_percent}%` }}
                />
              </div>
            )}
          </div>
        ))}
      </div>
    </div>
  );
}

function StatusBadge({ status }: { status: string }) {
  const styles: Record<string, string> = {
    completed: "bg-green-100 text-green-700",
    failed: "bg-red-100 text-red-700",
    partially_completed: "bg-yellow-100 text-yellow-700",
  };

  const defaultStyle = "bg-brand-100 text-brand-700";
  const style = styles[status] || defaultStyle;

  return (
    <span className={`inline-block rounded-full px-3 py-1 text-xs font-medium ${style}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}
