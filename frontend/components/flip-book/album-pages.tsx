"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";
import { resolveFileUrl, type ImageResponse } from "@/lib/api";

/* ─────────────────────────────────────────────────────────
 * Album page templates — different layouts for book pages
 * ───────────────────────────────────────────────────────── */

/* ── Cover Page ─────────────────────────────────────────── */

export function CoverPage({
  title,
  imageCount,
  date,
}: {
  title: string;
  imageCount: number;
  date: string;
}) {
  return (
    <div className="album-page-inner cover-page">
      {/* Decorative corner ornaments */}
      <div className="absolute left-4 top-4 h-12 w-12 border-l-2 border-t-2 border-amber-700/30 rounded-tl-sm" />
      <div className="absolute right-4 top-4 h-12 w-12 border-r-2 border-t-2 border-amber-700/30 rounded-tr-sm" />
      <div className="absolute bottom-4 left-4 h-12 w-12 border-b-2 border-l-2 border-amber-700/30 rounded-bl-sm" />
      <div className="absolute bottom-4 right-4 h-12 w-12 border-b-2 border-r-2 border-amber-700/30 rounded-br-sm" />

      <div className="flex h-full flex-col items-center justify-center px-8 text-center">
        <div className="mb-6 text-4xl">📖</div>
        <h1 className="font-display text-2xl font-bold leading-tight text-amber-900 sm:text-3xl">
          {title}
        </h1>
        <div className="mx-auto mt-4 h-px w-24 bg-amber-700/30" />
        <p className="mt-4 font-display text-sm italic text-amber-800/60">
          {imageCount} {imageCount === 1 ? "memory" : "memories"} preserved
        </p>
        <p className="mt-1 text-xs text-amber-800/40">{date}</p>
      </div>
    </div>
  );
}

/* ── Back Cover ─────────────────────────────────────────── */

export function BackCoverPage() {
  return (
    <div className="album-page-inner back-cover-page">
      <div className="flex h-full flex-col items-center justify-center px-8 text-center">
        <p className="font-display text-lg italic text-amber-800/40">
          — fin —
        </p>
        <div className="mx-auto mt-6 h-px w-16 bg-amber-700/20" />
        <p className="mt-4 text-xs text-amber-800/30">
          Created with ✨ Memory Revival Platform
        </p>
      </div>
    </div>
  );
}

/* ── Single Photo Page (full bleed) ─────────────────────── */

export function PhotoPage({
  image,
  pageNumber,
}: {
  image: ImageResponse;
  pageNumber: number;
}) {
  const src = resolveFileUrl(image.enhanced_url || image.restored_url || image.original_url);

  return (
    <div className="album-page-inner photo-page">
      {/* Photo with tape/corner effect */}
      <div className="flex h-full flex-col p-5">
        <div className="photo-frame flex-1">
          <img
            src={src}
            alt={image.filename}
            className="h-full w-full object-cover"
            loading="lazy"
          />
        </div>

        {/* Caption area */}
        <div className="mt-3 min-h-[48px] text-center">
          {image.story_caption && (
            <p className="font-display text-xs italic leading-relaxed text-amber-800/70 line-clamp-2">
              &ldquo;{image.story_caption}&rdquo;
            </p>
          )}
        </div>

        {/* Page number */}
        <p className="text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

/* ── Before/After Comparison Page ───────────────────────── */

export function ComparisonPage({
  image,
  pageNumber,
}: {
  image: ImageResponse;
  pageNumber: number;
}) {
  const [showAfter, setShowAfter] = useState(true);
  const beforeSrc = resolveFileUrl(image.original_url);
  const afterSrc = resolveFileUrl(image.enhanced_url || image.restored_url || image.original_url);

  return (
    <div className="album-page-inner comparison-page">
      <div className="flex h-full flex-col p-5">
        <h3 className="mb-2 text-center font-display text-xs font-semibold uppercase tracking-widest text-amber-800/50">
          Restoration
        </h3>

        {/* Toggle */}
        <div className="mb-3 flex justify-center">
          <div className="inline-flex rounded-full bg-amber-100/80 p-0.5">
            <button
              onClick={() => setShowAfter(false)}
              className={cn(
                "rounded-full px-3 py-1 text-[10px] font-medium transition-all",
                !showAfter
                  ? "bg-amber-700 text-white shadow-sm"
                  : "text-amber-700 hover:text-amber-900"
              )}
            >
              Before
            </button>
            <button
              onClick={() => setShowAfter(true)}
              className={cn(
                "rounded-full px-3 py-1 text-[10px] font-medium transition-all",
                showAfter
                  ? "bg-amber-700 text-white shadow-sm"
                  : "text-amber-700 hover:text-amber-900"
              )}
            >
              After
            </button>
          </div>
        </div>

        {/* Image with crossfade */}
        <div className="photo-frame relative flex-1 overflow-hidden">
          <img
            src={beforeSrc}
            alt="Before"
            className={cn(
              "absolute inset-0 h-full w-full object-cover transition-opacity duration-500",
              showAfter ? "opacity-0" : "opacity-100"
            )}
            loading="lazy"
          />
          <img
            src={afterSrc}
            alt="After"
            className={cn(
              "absolute inset-0 h-full w-full object-cover transition-opacity duration-500",
              showAfter ? "opacity-100" : "opacity-0"
            )}
            loading="lazy"
          />

          {/* Label badge */}
          <div className="absolute bottom-2 left-2 rounded-full bg-black/50 px-2 py-0.5 text-[10px] font-medium text-white backdrop-blur-sm">
            {showAfter ? "✨ After" : "📷 Before"}
          </div>
        </div>

        {/* Caption */}
        <div className="mt-3 min-h-[36px] text-center">
          {image.story_caption && (
            <p className="font-display text-xs italic text-amber-800/60 line-clamp-2">
              &ldquo;{image.story_caption}&rdquo;
            </p>
          )}
        </div>

        <p className="text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

/* ── Collage Page (2–4 photos) ──────────────────────────── */

export function CollagePage({
  images,
  pageNumber,
}: {
  images: ImageResponse[];
  pageNumber: number;
}) {
  const count = images.length;
  const gridClass =
    count <= 2
      ? "grid-cols-1 grid-rows-2"
      : "grid-cols-2 grid-rows-2";

  return (
    <div className="album-page-inner collage-page">
      <div className="flex h-full flex-col p-5">
        <div className={cn("photo-frame grid flex-1 gap-1.5 overflow-hidden", gridClass)}>
          {images.map((img) => {
            const src = resolveFileUrl(img.enhanced_url || img.restored_url || img.original_url);
            return (
              <div key={img.id} className="overflow-hidden">
                <img
                  src={src}
                  alt={img.filename}
                  className="h-full w-full object-cover"
                  loading="lazy"
                />
              </div>
            );
          })}
        </div>
        <p className="mt-3 text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

/* ── Story/Text Page ────────────────────────────────────── */

export function StoryPage({
  captions,
  title = "The Story Behind the Photos",
  pageNumber,
}: {
  captions: { filename: string; caption: string }[];
  title?: string;
  pageNumber: number;
}) {
  return (
    <div className="album-page-inner story-page">
      <div className="flex h-full flex-col justify-center px-8 py-6">
        <h3 className="mb-4 text-center font-display text-sm font-semibold text-amber-900/80">
          {title}
        </h3>
        <div className="space-y-3 overflow-y-auto">
          {captions.map((c, i) => (
            <div key={i} className="text-center">
              <p className="font-display text-xs italic leading-relaxed text-amber-800/70">
                &ldquo;{c.caption}&rdquo;
              </p>
              <p className="mt-0.5 text-[10px] text-amber-800/40">— {c.filename}</p>
            </div>
          ))}
        </div>
        <p className="mt-auto pt-4 text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

export function LetterPage({
  title,
  body,
  kicker,
  pageNumber,
}: {
  title: string;
  body: string;
  kicker?: string;
  pageNumber: number;
}) {
  return (
    <div className="album-page-inner story-page">
      <div className="flex h-full flex-col justify-center px-8 py-8 text-center">
        {kicker && (
          <p className="mb-3 text-[10px] font-semibold uppercase tracking-[0.35em] text-amber-700/50">
            {kicker}
          </p>
        )}
        <h3 className="mx-auto max-w-[240px] font-display text-xl font-semibold leading-tight text-amber-900/85">
          {title}
        </h3>
        <div className="mx-auto my-4 h-px w-20 bg-amber-700/20" />
        <p className="mx-auto max-w-[260px] font-display text-sm italic leading-7 text-amber-900/70">
          {body}
        </p>
        <p className="mt-8 text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

export function VideoPage({
  title,
  videoUrl,
  caption,
  pageNumber,
}: {
  title: string;
  videoUrl: string;
  caption?: string;
  pageNumber: number;
}) {
  const src = resolveFileUrl(videoUrl);

  return (
    <div className="album-page-inner photo-page">
      <div className="flex h-full flex-col p-5">
        <h3 className="mb-3 text-center font-display text-xs font-semibold uppercase tracking-widest text-amber-800/55">
          {title}
        </h3>
        <div className="photo-frame flex-1 overflow-hidden bg-[#211711]">
          <video
            src={src}
            controls
            playsInline
            preload="metadata"
            className="h-full w-full object-cover"
          />
        </div>
        <div className="mt-3 min-h-[48px] text-center">
          {caption && (
            <p className="font-display text-xs italic leading-relaxed text-amber-800/65">
              {caption}
            </p>
          )}
        </div>
        <p className="text-center text-[10px] text-amber-800/30">{pageNumber}</p>
      </div>
    </div>
  );
}

/* ── Empty / blank page filler ──────────────────────────── */

export function BlankPage() {
  return (
    <div className="album-page-inner blank-page">
      <div className="flex h-full items-center justify-center">
        <div className="h-px w-16 bg-amber-700/10" />
      </div>
    </div>
  );
}
