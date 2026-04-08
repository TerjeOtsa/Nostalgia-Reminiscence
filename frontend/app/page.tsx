"use client";

import { UploadZone } from "@/components/upload-zone";

/**
 * Home page - Upload photos to create a memory album.
 */
export default function HomePage() {
  return (
    <div className="flex flex-col items-center">
      {/* Hero */}
      <div className="mb-12 text-center animate-fade-in">
        <h1 className="font-display text-5xl font-bold tracking-tight text-gray-900 sm:text-6xl">
          Revive Your{" "}
          <span className="gradient-text">Precious Memories</span>
        </h1>
        <p className="mt-6 max-w-2xl text-lg leading-relaxed text-gray-600">
          Upload your old, faded, or damaged photos. Our AI will restore them
          to their original beauty, create cinematic videos, and deliver a
          stunning digital album.
        </p>
      </div>

      {/* Upload Section */}
      <div className="w-full max-w-3xl animate-slide-up">
        <UploadZone />
      </div>

      {/* Features */}
      <div className="mt-20 grid w-full max-w-5xl grid-cols-1 gap-8 sm:grid-cols-3">
        <FeatureCard
          icon="🔧"
          title="AI Restoration"
          description="Removes scratches, noise, and damage. Enhances faces while preserving identity."
        />
        <FeatureCard
          icon="🎬"
          title="Cinematic Video"
          description="Transforms your photos into a beautiful video with subtle motion and transitions."
        />
        <FeatureCard
          icon="📖"
          title="Digital Album"
          description="Receive a polished album with before/after comparisons, shareable via a private link."
        />
      </div>
    </div>
  );
}

function FeatureCard({
  icon,
  title,
  description,
}: {
  icon: string;
  title: string;
  description: string;
}) {
  return (
    <div className="glass-card p-6 text-center transition-transform hover:scale-[1.02]">
      <div className="mb-3 text-sm font-semibold uppercase tracking-[0.25em] text-amber-700/70">
        {title.split(" ")[0]}
      </div>
      <h3 className="mb-2 font-semibold text-gray-900">{title}</h3>
      <p className="text-sm leading-relaxed text-gray-600">{description}</p>
    </div>
  );
}
