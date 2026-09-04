"use client";

import Link from "next/link";
import Image from "next/image";
import { Mail, Lock, Eye, EyeOff, Loader2 } from "lucide-react";
import { useState } from "react";
import { GoogleSignIn } from "@/components/GoogleSignIn";
import { useRouter } from "next/navigation";
import { toast } from "sonner";
import { fetchApi, setSessionToken } from "@/lib/api";

export default function SignUp() {
  const [showPassword, setShowPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const router = useRouter();

  const handleSignUp = async (e: React.FormEvent) => {
    e.preventDefault();
    if (password !== confirmPassword) {
      toast.error("Passwords do not match");
      return;
    }
    if (password.length < 6) {
      toast.error("Password must be at least 6 characters long.");
      return;
    }

    setIsLoading(true);
    try {
      const res = await fetchApi("/auth/register", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ email, password }),
      });
      if (res.ok) {
        const data = await res.json();
        if (data?.session_token) setSessionToken(data.session_token);
        toast.success("Account created successfully!");
        router.push("/analyze");
        router.refresh();
      } else {
        const err = await res.json().catch(() => ({}));
        toast.error(err?.detail || "Failed to create account. Please try again.");
      }
    } catch (error) {
      console.error("Sign up error:", error);
      toast.error("Failed to create account. Please try again.");
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <div className="relative min-h-screen flex flex-col items-center justify-center p-4 font-sans selection:bg-(--primary)/30">
      {/* Top Left Logo */}
      <Link
        href="/"
        className="fixed top-4 left-4 p-2.5 rounded-2xl glass-panel hover:bg-white/80 transition-all flex items-center gap-2 shadow-xs group"
      >
        <Image
          src="/logo.png"
          alt="Baseera Logo"
          width={32}
          height={32}
          className="w-6 h-6 object-contain group-hover:scale-105 transition-transform"
        />
        <span className="text-xs font-bold text-(--primary)">Baseera AI</span>
      </Link>

      <div className="w-full max-w-md space-y-6 glass-panel p-8 sm:p-10 rounded-3xl border border-white/80 shadow-2xl">
        <div className="text-center space-y-2">
          <h1 className="text-3xl font-extrabold text-(--primary) tracking-tight">
            Create Your Account
          </h1>
          <p className="text-xs sm:text-sm text-(--primary)/75 font-semibold">
            Get started with Baseera deepfake detection
          </p>
        </div>

        <form onSubmit={handleSignUp} className="space-y-4">
          {/* Email Field */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Email</label>
            <div className="relative group">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-(--primary)/50">
                <Mail size={18} />
              </div>
              <input
                type="email"
                placeholder="Enter your email address"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                className="w-full pl-11 pr-4 py-3.5 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 font-semibold text-sm shadow-xs"
              />
            </div>
          </div>

          {/* Password Field */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">Password</label>
            <div className="relative group">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-(--primary)/50">
                <Lock size={18} />
              </div>
              <input
                type={showPassword ? "text" : "password"}
                placeholder="Create a password"
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full pl-11 pr-11 py-3.5 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 font-semibold text-sm shadow-xs"
              />
              <button
                type="button"
                onClick={() => setShowPassword(!showPassword)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-(--primary)/50 hover:text-(--primary) transition-colors cursor-pointer"
              >
                {showPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
            <p className="text-[11px] text-(--primary)/60 font-semibold ml-1">
              Must be at least 6 characters.
            </p>
          </div>

          {/* Confirm Password Field */}
          <div className="space-y-1.5">
            <label className="text-xs font-bold uppercase tracking-wider text-(--primary)/80 ml-1">
              Confirm Password
            </label>
            <div className="relative group">
              <div className="absolute left-4 top-1/2 -translate-y-1/2 text-(--primary)/50">
                <Lock size={18} />
              </div>
              <input
                type={showConfirmPassword ? "text" : "password"}
                placeholder="Confirm your password"
                required
                value={confirmPassword}
                onChange={(e) => setConfirmPassword(e.target.value)}
                className="w-full pl-11 pr-11 py-3.5 rounded-xl bg-white/70 border border-(--primary)/10 focus:border-(--primary) focus:bg-white outline-none transition-all text-(--primary) placeholder:text-(--primary)/40 font-semibold text-sm shadow-xs"
              />
              <button
                type="button"
                onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                className="absolute right-4 top-1/2 -translate-y-1/2 text-(--primary)/50 hover:text-(--primary) transition-colors cursor-pointer"
              >
                {showConfirmPassword ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          <div className="pt-2 space-y-3">
            <button
              type="submit"
              disabled={isLoading}
              className="cursor-pointer w-full py-3.5 bg-(--primary) text-white font-bold text-sm rounded-xl shadow-lg shadow-(--primary)/20 hover:bg-(--primary)/90 active:scale-[0.98] transition-all disabled:opacity-70 disabled:cursor-not-allowed flex items-center justify-center gap-2"
            >
              {isLoading && <Loader2 className="w-4 h-4 animate-spin" />}
              {isLoading ? "Creating Account..." : "Sign Up"}
            </button>

            <div className="relative py-2">
              <div className="absolute inset-0 flex items-center">
                <span className="w-full border-t border-(--primary)/10"></span>
              </div>
              <div className="relative flex justify-center text-xs uppercase">
                <span className="bg-white/80 text-(--primary)/60 px-3 font-bold rounded-full">Or</span>
              </div>
            </div>

            <GoogleSignIn />
          </div>
        </form>

        <p className="text-center text-xs text-(--primary)/80 font-semibold">
          Already have an account?{" "}
          <Link
            href="/login"
            className="text-(--primary) font-extrabold hover:underline"
          >
            Log in
          </Link>
        </p>
      </div>
    </div>
  );
}
