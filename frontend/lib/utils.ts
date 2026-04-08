import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatDate(dateString: string): string {
  return new Date(dateString).toLocaleDateString("en-US", {
    year: "numeric",
    month: "long",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

const STEP_LABELS: Record<string, string> = {
  queued: "In Queue",
  uploading: "Uploading",
  analysis: "Analyzing Photos",
  analyzing: "Analyzing Photos",
  restoration: "Restoring Images",
  restoring: "Restoring Images",
  enhancement: "Enhancing Quality",
  enhancing: "Enhancing Quality",
  story: "Writing Captions",
  generating_story: "Writing Captions",
  video: "Creating Keepsake Film",
  generating_video: "Creating Keepsake Film",
  qa: "Quality Check",
  qa_check: "Quality Check",
  album: "Binding Album",
  building_album: "Binding Album",
  delivery: "Preparing Delivery",
  delivering: "Preparing Delivery",
  completed: "Complete",
  failed: "Failed",
};

const STEP_ORDER = [
  "queued",
  "analysis",
  "restoration",
  "enhancement",
  "story",
  "video",
  "qa",
  "album",
  "delivery",
  "completed",
];

const STEP_ALIASES: Record<string, string> = {
  analyzing: "analysis",
  restoring: "restoration",
  enhancing: "enhancement",
  generating_story: "story",
  generating_video: "video",
  qa_check: "qa",
  building_album: "album",
  delivering: "delivery",
};

export function normalizeStep(step: string | null): string | null {
  if (!step) return null;
  return STEP_ALIASES[step] || step;
}

export function stepLabel(step: string | null): string {
  const normalized = normalizeStep(step);
  if (!normalized) return "Waiting...";
  return STEP_LABELS[normalized] || normalized;
}

export function stepIndex(step: string | null): number {
  const normalized = normalizeStep(step);
  if (!normalized) return 0;
  const index = STEP_ORDER.indexOf(normalized);
  return index >= 0 ? index : 0;
}

export const TOTAL_STEPS = STEP_ORDER.length;
