import { SignIn } from "@clerk/nextjs";

export default function SignInPage() {
  const clerkEnabled = Boolean(
    process.env.NEXT_PUBLIC_CLERK_PUBLISHABLE_KEY && process.env.CLERK_SECRET_KEY
  );

  if (!clerkEnabled) {
    return (
      <div className="mx-auto flex min-h-[70vh] max-w-md items-center justify-center text-center">
        <div>
          <h1 className="font-display text-2xl font-semibold text-gray-900">
            Authentication Not Configured
          </h1>
          <p className="mt-3 text-sm text-gray-600">
            Add your Clerk keys to enable sign-in for this environment.
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="mx-auto flex min-h-[70vh] max-w-md items-center justify-center">
      <SignIn />
    </div>
  );
}
