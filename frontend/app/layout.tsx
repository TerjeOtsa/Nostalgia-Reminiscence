import type { Metadata } from "next";
import {
  ClerkProvider,
  SignInButton,
  SignUpButton,
  SignedIn,
  SignedOut,
  UserButton,
} from "@clerk/nextjs";
import "./globals.css";

export const metadata: Metadata = {
  title: "Memory Revival Platform",
  description:
    "AI-powered photo restoration and cinematic memory creation. Upload your old photos and get them beautifully restored.",
};

function AppChrome({ children, clerkEnabled }: {
  children: React.ReactNode;
  clerkEnabled: boolean;
}) {
  return (
    <html lang="en">
      <body className="min-h-screen bg-gradient-to-br from-gray-50 via-white to-brand-50">
        <nav className="sticky top-0 z-50 border-b border-gray-200/50 bg-white/80 backdrop-blur-lg">
          <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-4">
            <a href="/" className="flex items-center gap-2">
              <span className="font-display text-xl font-bold gradient-text">
                Memory Revival
              </span>
            </a>
            <div className="flex items-center gap-4">
              <a
                href="/"
                className="text-sm font-medium text-gray-600 transition-colors hover:text-brand-600"
              >
                Upload
              </a>
              <a
                href="/jobs"
                className="text-sm font-medium text-gray-600 transition-colors hover:text-brand-600"
              >
                My Jobs
              </a>
              {clerkEnabled && (
                <>
                  <SignedOut>
                    <SignInButton mode="modal">
                      <button className="rounded-full border border-gray-200 px-4 py-2 text-sm font-medium text-gray-600 transition-colors hover:border-brand-300 hover:text-brand-600">
                        Sign in
                      </button>
                    </SignInButton>
                    <SignUpButton mode="modal">
                      <button className="rounded-full bg-brand-600 px-4 py-2 text-sm font-medium text-white transition-colors hover:bg-brand-700">
                        Create account
                      </button>
                    </SignUpButton>
                  </SignedOut>
                  <SignedIn>
                    <UserButton afterSignOutUrl="/" />
                  </SignedIn>
                </>
              )}
            </div>
          </div>
        </nav>
        <main className="mx-auto max-w-7xl px-6 py-8">{children}</main>
        <footer className="border-t border-gray-200/50 py-8 text-center text-sm text-gray-400">
          &copy; 2026 Memory Revival Platform. Bringing your memories back to life.
        </footer>
      </body>
    </html>
  );
}

export default function RootLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const clerkEnabled = Boolean(
    process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY && process.env.CLERK_SECRET_KEY
  );

  if (!clerkEnabled) {
    return <AppChrome clerkEnabled={false}>{children}</AppChrome>;
  }

  return (
    <ClerkProvider>
      <AppChrome clerkEnabled>{children}</AppChrome>
    </ClerkProvider>
  );
}
