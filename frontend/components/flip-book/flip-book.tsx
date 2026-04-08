"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { cn } from "@/lib/utils";

/* ─────────────────────────────────────────────────────────
 * FlipBook — a CSS-perspective 3D page-flip component
 * ───────────────────────────────────────────────────────── */

export interface FlipBookPage {
  /** Unique key */
  key: string;
  /** Front of the page (right side when open) */
  front: ReactNode;
  /** Back of the page (left side when flipped) */
  back: ReactNode;
}

interface Props {
  pages: FlipBookPage[];
  className?: string;
  /** Called when the current spread changes */
  onPageChange?: (pageIndex: number) => void;
}

export function FlipBook({ pages, className, onPageChange }: Props) {
  // "current" is the index of the rightmost visible front page
  // 0 = cover showing, pages.length = last page flipped (back cover)
  const [current, setCurrent] = useState(0);
  const [flipping, setFlipping] = useState(false);
  const [direction, setDirection] = useState<"next" | "prev" | null>(null);
  const bookRef = useRef<HTMLDivElement>(null);

  const totalPages = pages.length;

  const canGoNext = current < totalPages;
  const canGoPrev = current > 0;

  /* flip to next (right → left) */
  const goNext = useCallback(() => {
    if (!canGoNext || flipping) return;
    setDirection("next");
    setFlipping(true);
  }, [canGoNext, flipping]);

  /* flip to prev (left → right) */
  const goPrev = useCallback(() => {
    if (!canGoPrev || flipping) return;
    setDirection("prev");
    setFlipping(true);
  }, [canGoPrev, flipping]);

  /* keyboard navigation */
  useEffect(() => {
    const handler = (e: KeyboardEvent) => {
      if (e.key === "ArrowRight" || e.key === " ") {
        e.preventDefault();
        goNext();
      } else if (e.key === "ArrowLeft") {
        e.preventDefault();
        goPrev();
      }
    };
    window.addEventListener("keydown", handler);
    return () => window.removeEventListener("keydown", handler);
  }, [goNext, goPrev]);

  /* when animation ends, commit the page change */
  const handleTransitionEnd = useCallback(() => {
    if (!flipping || !direction) return;
    const next = direction === "next" ? current + 1 : current - 1;
    setCurrent(next);
    setFlipping(false);
    setDirection(null);
    onPageChange?.(next);
  }, [flipping, direction, current, onPageChange]);

  /* swipe / drag support */
  const touchStart = useRef<number | null>(null);
  const handleTouchStart = (e: React.TouchEvent) => {
    touchStart.current = e.touches[0].clientX;
  };
  const handleTouchEnd = (e: React.TouchEvent) => {
    if (touchStart.current === null) return;
    const diff = touchStart.current - e.changedTouches[0].clientX;
    if (Math.abs(diff) > 50) {
      diff > 0 ? goNext() : goPrev();
    }
    touchStart.current = null;
  };

  /* Build the stacked page layers */
  const pageElements = useMemo(() => {
    return pages.map((page, idx) => {
      // Is this the page currently being animated?
      const isAnimatingNext = flipping && direction === "next" && idx === current;
      const isAnimatingPrev =
        flipping && direction === "prev" && idx === current - 1;

      // Is this page already flipped (to the left)?
      const isFlipped = idx < current;

      let flipClass = "";
      if (isAnimatingNext) flipClass = "flip-to-left";
      else if (isAnimatingPrev) flipClass = "flip-to-right";
      else if (isFlipped) flipClass = "flipped";

      return (
        <div
          key={page.key}
          className={cn("book-page", flipClass)}
          style={{ zIndex: isAnimatingNext || isAnimatingPrev ? 100 : totalPages - idx }}
          onTransitionEnd={
            isAnimatingNext || isAnimatingPrev ? handleTransitionEnd : undefined
          }
        >
          {/* Front face (right side) */}
          <div className="book-page-front">{page.front}</div>
          {/* Back face (left side, seen when flipped) */}
          <div className="book-page-back">{page.back}</div>
        </div>
      );
    });
  }, [pages, current, flipping, direction, totalPages, handleTransitionEnd]);

  /* page indicator text */
  const spreadLabel = (() => {
    if (current === 0) return "Cover";
    if (current >= totalPages) return "Back Cover";
    return `Page ${current} of ${totalPages - 1}`;
  })();

  return (
    <div className={cn("flex flex-col items-center gap-6", className)}>
      {/* The book */}
      <div
        ref={bookRef}
        className="book-container"
        onTouchStart={handleTouchStart}
        onTouchEnd={handleTouchEnd}
      >
        <div className="book-wrapper">
          {/* Static back cover (always visible as background) */}
          <div className="book-back-cover" />
          {pageElements}
        </div>
      </div>

      {/* Controls */}
      <div className="flex items-center gap-4">
        <button
          onClick={goPrev}
          disabled={!canGoPrev || flipping}
          className={cn(
            "flex h-10 w-10 items-center justify-center rounded-full transition-all",
            canGoPrev && !flipping
              ? "bg-white/90 text-gray-700 shadow-md hover:bg-white hover:shadow-lg active:scale-95"
              : "bg-gray-100 text-gray-300 cursor-not-allowed"
          )}
          aria-label="Previous page"
        >
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="M15.75 19.5 8.25 12l7.5-7.5" />
          </svg>
        </button>

        <span className="min-w-[120px] text-center font-display text-sm text-gray-500">
          {spreadLabel}
        </span>

        <button
          onClick={goNext}
          disabled={!canGoNext || flipping}
          className={cn(
            "flex h-10 w-10 items-center justify-center rounded-full transition-all",
            canGoNext && !flipping
              ? "bg-white/90 text-gray-700 shadow-md hover:bg-white hover:shadow-lg active:scale-95"
              : "bg-gray-100 text-gray-300 cursor-not-allowed"
          )}
          aria-label="Next page"
        >
          <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" strokeWidth={2} stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" d="m8.25 4.5 7.5 7.5-7.5 7.5" />
          </svg>
        </button>
      </div>

      {/* Miniature page dots */}
      <div className="flex gap-1.5">
        {pages.map((_, idx) => (
          <div
            key={idx}
            className={cn(
              "h-1.5 rounded-full transition-all duration-300",
              idx < current
                ? "w-1.5 bg-brand-400"
                : idx === current
                ? "w-4 bg-brand-600"
                : "w-1.5 bg-gray-300"
            )}
          />
        ))}
      </div>
    </div>
  );
}
