"use client";

import { useEffect, useMemo, useState } from "react";
import { useParams, useRouter } from "next/navigation";
import {
  getAlbumByJob,
  getJob,
  getJobImages,
  type AlbumResponse,
  type ImageResponse,
  type JobResponse,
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

function getAlbumVideo(album: AlbumResponse | null): string | null {
  if (!album) return null;
  if (album.video_url) return album.video_url;

  const videoPage = album.structure.pages.find((page) => page.type === "video");
  return videoPage?.video_url || null;
}

export default function AlbumPage() {
  const params = useParams();
  const router = useRouter();
  const jobId = params.jobId as string;

  const [job, setJob] = useState<JobResponse | null>(null);
  const [images, setImages] = useState<ImageResponse[]>([]);
  const [album, setAlbum] = useState<AlbumResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [ambientOn, setAmbientOn] = useState(true);
  const [shareCopied, setShareCopied] = useState(false);

  useEffect(() => {
    if (!jobId) return;

    async function load() {
      try {
        const [jobData, imagesData, albumData] = await Promise.all([
          getJob(jobId),
          getJobImages(jobId),
          getAlbumByJob(jobId).catch(() => null),
        ]);

        setJob(jobData);
        setImages(imagesData);
        setAlbum(albumData);
      } catch (err) {
        console.error("Failed to load album:", err);
      } finally {
        setLoading(false);
      }
    }

    load();
  }, [jobId]);

  const bookPages: FlipBookPage[] = useMemo(() => {
    if (!job || images.length === 0) return [];

    const pages: FlipBookPage[] = [];
    let pageNum = 1;

    const displayTitle = album?.title || job.title || "Your Memory Album";
    const displayDescription = album?.description || buildFallbackDescription(images);
    const cinematicVideo = getAlbumVideo(album);
    const captions = images
      .filter((image) => image.story_caption)
      .map((image) => ({
        filename: image.filename,
        caption: image.story_caption!,
      }));

    pages.push({
      key: "cover",
      front: (
        <CoverPage
          title={displayTitle}
          imageCount={images.length}
          date={formatDate(album?.created_at || job.created_at)}
        />
      ),
      back: <BlankPage />,
    });

    pages.push({
      key: "intro",
      front: (
        <LetterPage
          title="A Note to Hold On To"
          kicker="Heirloom Edition"
          body={displayDescription}
          pageNumber={pageNum++}
        />
      ),
      back: cinematicVideo ? (
        <VideoPage
          title="Memories in Motion"
          videoUrl={cinematicVideo}
          caption="Press play to watch this collection unfold as a small keepsake film."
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

    for (let i = 0; i < images.length; i++) {
      const image = images[i];
      const hasRestoration = Boolean(image.restored_url || image.enhanced_url);
      const nextImage = images[i + 1];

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

    if (images.length >= 3) {
      pages.push({
        key: "collage",
        front: <CollagePage images={images.slice(0, 4)} pageNumber={pageNum++} />,
        back: <BlankPage />,
      });
    }

    pages.push({
      key: "back-cover",
      front: <BackCoverPage />,
      back: <BlankPage />,
    });

    return pages;
  }, [album, images, job]);

  if (loading) {
    return (
      <div className="flex min-h-[500px] items-center justify-center">
        <div className="text-center">
          <div className="mx-auto mb-4 h-12 w-12 animate-spin rounded-full border-4 border-amber-200 border-t-amber-700" />
          <p className="font-display text-sm italic text-amber-800/60">
            Opening your album...
          </p>
        </div>
      </div>
    );
  }

  if (!job || images.length === 0) {
    return (
      <div className="mx-auto max-w-md py-20 text-center">
        <div className="mb-4 text-5xl">[Album]</div>
        <h2 className="font-display text-2xl font-bold text-gray-900">
          Album Not Ready
        </h2>
        <p className="mt-2 text-gray-600">
          This album does not have any images yet.
        </p>
        <button onClick={() => router.push("/")} className="btn-primary mt-6">
          Upload Photos
        </button>
      </div>
    );
  }

  const displayTitle = album?.title || job.title || "Your Memory Album";
  const displayDescription = album?.description || buildFallbackDescription(images);

  const handleCopyShareLink = async () => {
    if (!album?.share_token) return;

    const shareUrl = `${window.location.origin}/album/shared/${album.share_token}`;
    await navigator.clipboard.writeText(shareUrl);
    setShareCopied(true);
    window.setTimeout(() => setShareCopied(false), 2000);
  };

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
          Restored Keepsake
        </p>
        <h1 className="mt-3 font-display text-3xl font-bold text-amber-950 sm:text-4xl">
          {displayTitle}
        </h1>
        <p className="mx-auto mt-3 max-w-2xl font-display text-sm italic leading-7 text-amber-900/65">
          {displayDescription}
        </p>
        <p className="mt-3 text-xs text-amber-800/45">
          {images.length} {images.length === 1 ? "memory" : "memories"} preserved on{" "}
          {formatDate(album?.created_at || job.created_at)}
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

        {album?.share_token && (
          <button
            onClick={handleCopyShareLink}
            className="inline-flex items-center gap-1.5 rounded-full bg-amber-900 px-4 py-2 text-xs font-medium text-amber-50 transition-colors hover:bg-amber-950"
          >
            {shareCopied ? "Share link copied" : "Copy share link"}
          </button>
        )}

        <button
          onClick={() => router.push("/jobs")}
          className="inline-flex items-center gap-1.5 rounded-full bg-gray-100 px-4 py-2 text-xs font-medium text-gray-600 transition-colors hover:bg-gray-200"
        >
          Back to jobs
        </button>
      </div>

      {job.status !== "completed" && job.status !== "partially_completed" && (
        <div className="mt-8 text-center">
          <p className="text-xs text-amber-800/40">
            Processing status:{" "}
            <span className="font-medium text-amber-700">{job.status}</span> ·{" "}
            {job.processed_images}/{job.total_images} images
          </p>
        </div>
      )}
    </div>
  );
}
