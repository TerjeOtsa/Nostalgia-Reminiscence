"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  getSharedAlbum,
  type ImageResponse,
  type PublicAlbumResponse,
} from "@/lib/api";
import { formatDate } from "@/lib/utils";
import { FlipBook, type FlipBookPage } from "@/components/flip-book";
import {
  BackCoverPage,
  BlankPage,
  CollagePage,
  ComparisonPage,
  CoverPage,
  LetterPage,
  PhotoPage,
  StoryPage,
  VideoPage,
} from "@/components/flip-book/album-pages";

function buildFallbackDescription(images: ImageResponse[]): string {
  const firstCaption = images.find((image) => image.story_caption)?.story_caption;
  if (firstCaption) {
    return `A keepsake collection of restored memories, lovingly gathered to be shared again. ${firstCaption}`;
  }
  return "A keepsake collection of restored memories, lovingly gathered to be shared again.";
}

function getAlbumVideo(album: PublicAlbumResponse | null): string | null {
  if (!album) return null;
  if (album.video_url) return album.video_url;

  const videoPage = album.structure.pages.find((page) => page.type === "video");
  return videoPage?.video_url || null;
}

export default function SharedAlbumPage() {
  const params = useParams();
  const router = useRouter();
  const shareToken = params.shareToken as string;

  const [album, setAlbum] = useState<PublicAlbumResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [ambientOn, setAmbientOn] = useState(true);

  useEffect(() => {
    if (!shareToken) return;

    async function load() {
      try {
        const albumData = await getSharedAlbum(shareToken);
        setAlbum(albumData);
      } catch (err) {
        console.error("Failed to load shared album:", err);
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [shareToken]);

  const bookPages: FlipBookPage[] = useMemo(() => {
    if (!album || album.images.length === 0) return [];

    const pages: FlipBookPage[] = [];
    let pageNum = 1;

    const cinematicVideo = getAlbumVideo(album);
    const displayDescription = album.description || buildFallbackDescription(album.images);
    const captions = album.images
      .filter((image) => image.story_caption)
      .map((image) => ({
        filename: image.filename,
        caption: image.story_caption!,
      }));

    pages.push({
      key: "cover",
      front: (
        <CoverPage
          title={album.title}
          imageCount={album.images.length}
          date={formatDate(album.created_at)}
        />
      ),
      back: <BlankPage />,
    });

    pages.push({
      key: "intro",
      front: (
        <LetterPage
          title="Shared with Love"
          kicker="Private Album"
          body={displayDescription}
          pageNumber={pageNum++}
        />
      ),
      back: cinematicVideo ? (
        <VideoPage
          title="Memories in Motion"
          videoUrl={cinematicVideo}
          caption="A keepsake film woven from the photographs in this album."
          pageNumber={pageNum++}
        />
      ) : captions.length > 0 ? (
        <StoryPage
          title="Voices from the Album"
          captions={captions.slice(0, 4)}
          pageNumber={pageNum++}
        />
      ) : (
        <BlankPage />
      ),
    });

    if (captions.length > 0 && cinematicVideo) {
      pages.push({
        key: "story",
        front: (
          <StoryPage
            title="Voices from the Album"
            captions={captions.slice(0, 4)}
            pageNumber={pageNum++}
          />
        ),
        back:
          captions.length > 4 ? (
            <StoryPage
              title="More to Remember"
              captions={captions.slice(4, 8)}
              pageNumber={pageNum++}
            />
          ) : (
            <BlankPage />
          ),
      });
    } else if (captions.length > 4) {
      pages.push({
        key: "story-more",
        front: (
          <StoryPage
            title="More to Remember"
            captions={captions.slice(4, 8)}
            pageNumber={pageNum++}
          />
        ),
        back: <BlankPage />,
      });
    }

    for (let i = 0; i < album.images.length; i++) {
      const image = album.images[i];
      const hasRestoration = Boolean(image.restored_url || image.enhanced_url);
      const nextImage = album.images[i + 1];

      pages.push({
        key: `photo-${image.id}`,
        front: <PhotoPage image={image} pageNumber={pageNum++} />,
        back: hasRestoration ? (
          <ComparisonPage image={image} pageNumber={pageNum++} />
        ) : nextImage ? (
          <PhotoPage image={nextImage} pageNumber={pageNum++} />
        ) : (
          <BlankPage />
        ),
      });

      if (!hasRestoration && nextImage) {
        i++;
      }
    }

    if (album.images.length >= 3) {
      pages.push({
        key: "collage",
        front: <CollagePage images={album.images.slice(0, 4)} pageNumber={pageNum++} />,
        back: <BlankPage />,
      });
    }

    pages.push({
      key: "back-cover",
      front: <BackCoverPage />,
      back: <BlankPage />,
    });

    return pages;
  }, [album]);

  if (loading) {
    return (
      <div className="flex min-h-[500px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 animate-spin rounded-full border-4 border-amber-200 border-t-amber-700" />
          <p className="font-display text-sm italic text-amber-800/60">
            Opening this shared album...
          </p>
        </div>
      </div>
    );
  }

  if (!album || album.images.length === 0) {
    return (
      <div className="mx-auto max-w-md py-20 text-center">
        <h2 className="font-display text-2xl font-bold text-gray-900">
          Album Not Available
        </h2>
        <p className="mt-2 text-gray-600">
          This shared album could not be opened.
        </p>
        <button onClick={() => router.push("/")} className="btn-primary mt-6">
          Back Home
        </button>
      </div>
    );
  }

  const displayDescription = album.description || buildFallbackDescription(album.images);

  return (
    <div className="relative min-h-[80vh]">
      {ambientOn && (
        <div className="pointer-events-none fixed inset-0 -z-10 overflow-hidden">
          <div className="absolute left-1/2 top-1/2 h-[680px] w-[680px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-amber-100/40 blur-3xl" />
          <div className="absolute left-1/4 top-1/3 h-[320px] w-[320px] rounded-full bg-orange-50/40 blur-3xl" />
          <div className="absolute right-1/4 bottom-1/3 h-[420px] w-[420px] rounded-full bg-amber-50/50 blur-3xl" />
          <div className="absolute inset-0 bg-[radial-gradient(circle_at_top,rgba(255,255,255,0.25),transparent_45%),linear-gradient(180deg,rgba(120,72,32,0.04),transparent_45%,rgba(55,31,18,0.08))]" />
        </div>
      )}

      <div className="mx-auto mb-8 max-w-3xl text-center animate-fade-in">
        <p className="text-[11px] font-semibold uppercase tracking-[0.35em] text-amber-700/55">
          Shared Keepsake
        </p>
        <h1 className="mt-3 font-display text-3xl font-bold text-amber-950 sm:text-4xl">
          {album.title}
        </h1>
        <p className="mx-auto mt-3 max-w-2xl font-display text-sm italic leading-7 text-amber-900/65">
          {displayDescription}
        </p>
        <p className="mt-3 text-xs text-amber-800/45">
          {album.images.length} {album.images.length === 1 ? "memory" : "memories"} preserved on{" "}
          {formatDate(album.created_at)}
        </p>
      </div>

      <div className="flex justify-center animate-slide-up">
        <FlipBook pages={bookPages} />
      </div>

      <p className="mt-6 text-center text-xs text-amber-800/30 animate-fade-in">
        Use arrow keys, swipe, or the page buttons to move through the album.
      </p>

      <div className="mt-8 flex items-center justify-center gap-3 animate-fade-in">
        <button
          onClick={() => setAmbientOn((value) => !value)}
          className="inline-flex items-center gap-1.5 rounded-full bg-amber-50 px-4 py-2 text-xs font-medium text-amber-700 transition-colors hover:bg-amber-100"
        >
          {ambientOn ? "Cozy mode on" : "Cozy mode off"}
        </button>

        <button
          onClick={() => router.push("/")}
          className="inline-flex items-center gap-1.5 rounded-full bg-gray-100 px-4 py-2 text-xs font-medium text-gray-600 transition-colors hover:bg-gray-200"
        >
          Back home
        </button>
      </div>
    </div>
  );
}
