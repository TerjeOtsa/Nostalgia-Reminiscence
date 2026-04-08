import { auth } from "@clerk/nextjs/server";
import { NextRequest, NextResponse } from "next/server";

const BACKEND_BASE = (
  process.env.INTERNAL_BACKEND_URL || "http://localhost:8000"
).replace(/\/+$/, "");

const API_BASE = `${BACKEND_BASE}/api/v1`;
const clerkEnabled = Boolean(
  process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY && process.env.CLERK_SECRET_KEY
);

const PUBLIC_PATHS = ["/health"];
const PUBLIC_PREFIXES = ["/albums/shared/"];

export const runtime = "nodejs";

function isPublicPath(path: string): boolean {
  return (
    PUBLIC_PATHS.includes(path) ||
    PUBLIC_PREFIXES.some((prefix) => path.startsWith(prefix))
  );
}

async function proxyRequest(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  const path = `/${(context.params.path || []).join("/")}`;
  const targetUrl = `${API_BASE}${path}${request.nextUrl.search}`;
  const headers = new Headers(request.headers);

  headers.delete("host");
  headers.delete("content-length");

  if (clerkEnabled && !isPublicPath(path)) {
    const session = await auth();
    if (!session.isAuthenticated) {
      return NextResponse.json(
        { detail: "Authentication required" },
        { status: 401 }
      );
    }

    const token = await session.getToken();
    if (!token) {
      return NextResponse.json(
        { detail: "Missing Clerk session token" },
        { status: 401 }
      );
    }

    headers.set("authorization", `Bearer ${token}`);
  }

  const init: RequestInit = {
    method: request.method,
    headers,
    redirect: "manual",
  };

  if (!["GET", "HEAD"].includes(request.method)) {
    init.body = Buffer.from(await request.arrayBuffer());
  }

  const upstream = await fetch(targetUrl, init);
  return new NextResponse(upstream.body, {
    status: upstream.status,
    headers: new Headers(upstream.headers),
  });
}

export async function GET(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  return proxyRequest(request, context);
}

export async function POST(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  return proxyRequest(request, context);
}

export async function PUT(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  return proxyRequest(request, context);
}

export async function PATCH(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  return proxyRequest(request, context);
}

export async function DELETE(
  request: NextRequest,
  context: { params: { path: string[] } }
) {
  return proxyRequest(request, context);
}
