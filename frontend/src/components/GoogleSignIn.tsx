"use client";

import Image from "next/image";
import { useRouter } from "next/navigation";
import { toast } from "sonner";

export function GoogleSignIn() {
  const router = useRouter();

  const handleSignIn = async () => {
    try {
      const res = await fetch(
        `${process.env.NEXT_PUBLIC_API_BASE_URL}/auth/google/url?redirect=${encodeURIComponent("/analyze")}`
      );
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err?.detail || "Failed to start Google sign-in.");
      }
      const data = await res.json();
      if (!data?.url) {
        throw new Error("Google sign-in is not configured.");
      }
      // Redirect to Google; the backend handles the code exchange and callback.
      window.location.href = data.url;
    } catch (error: unknown) {
      console.error("Error signing in with Google:", error);
      const message =
        error instanceof Error ? error.message : "Failed to start Google sign-in.";
      toast.error(message);
      router.refresh();
    }
  };

  return (
    <button
      type="button"
      onClick={handleSignIn}
      className="cursor-pointer flex items-center justify-center w-full gap-3 py-4 rounded-sm bg-(--secondary) hover:bg-(--secondary)/80 border border-(--primary)/20 text-(--primary) text-sm md:text-base font-bold shadow-sm transition-all"
    >
      <Image
        src="https://www.gstatic.com/firebasejs/ui/2.0.0/images/auth/google.svg"
        alt="Google"
        width={24}
        height={24}
      />
      Continue with Google
    </button>
  );
}
