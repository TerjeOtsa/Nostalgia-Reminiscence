import { clerkMiddleware, createRouteMatcher } from "@clerk/nextjs/server";
import { NextResponse } from "next/server";

const clerkEnabled = Boolean(
  process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY && process.env.CLERK_SECRET_KEY
);

const isPublicRoute = createRouteMatcher([
  "/",
  "/sign-in(.*)",
  "/sign-up(.*)",
  "/album/shared(.*)",
  "/api/v1/health",
  "/api/v1/albums/shared(.*)",
]);

const isProtectedRoute = createRouteMatcher([
  "/jobs(.*)",
  "/processing(.*)",
  "/album/(.*)",
  "/api/v1/upload(.*)",
  "/api/v1/jobs(.*)",
  "/api/v1/albums/(.*)",
]);

const enabledMiddleware = clerkMiddleware(async (auth, req) => {
  if (isProtectedRoute(req) && !isPublicRoute(req)) {
    await auth.protect();
  }
});

export default clerkEnabled
  ? enabledMiddleware
  : function middleware() {
      return NextResponse.next();
    };

export const config = {
  matcher: [
    "/((?!_next|[^?]*\\.(?:html?|css|js(?!on)|jpe?g|webp|png|gif|svg|ttf|woff2?|ico|csv|docx?|xlsx?|zip|webmanifest)).*)",
    "/(api|trpc)(.*)",
  ],
};
