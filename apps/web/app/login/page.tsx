"use client";

import React, { useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";
import { ArrowLeft, Lock } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";

const subscribe = () => () => {};

export default function LoginPage() {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const router = useRouter();
  const ready = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  const handleSubmit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    setError("");
    setPending(true);
    try {
      await authRequest("login", { email, password });
      router.replace("/account");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-in failed.");
      setPending(false);
    }
  };

  return (
    <>
      <Navbar />
      <main className="flex min-h-screen items-center justify-center bg-[#080A0F] px-6 pt-24 pb-16">
        <div className="glass-panel w-full max-w-md rounded-3xl p-8">
          <Link
            href="/"
            className="inline-flex items-center gap-1.5 text-xs text-[#F5F5F7]/60 hover:text-[#36D6E7]"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to VIGILON
          </Link>

          <h1 className="mt-5 text-2xl font-semibold text-[#F5F5F7]">
            Sign in to VIGILON
          </h1>
          <p className="mt-1.5 text-sm text-[#F5F5F7]/60">
            Access your resident, authority, or administrator workspace.
          </p>

          {error && (
            <p role="alert" className="mt-5 text-sm text-red-300">
              {error}
            </p>
          )}

          <form
            method="post"
            onSubmit={handleSubmit}
            className="mt-6 space-y-4"
          >
            <div>
              <label
                htmlFor="login-email"
                className="block text-xs font-medium text-[#F5F5F7]/80"
              >
                Email address
              </label>
              <input
                id="login-email"
                type="email"
                autoComplete="email"
                maxLength={254}
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@example.com"
                className="mt-1.5 w-full rounded-xl border border-white/12 bg-[#080A0F] px-3.5 py-2.5 text-sm text-[#F5F5F7] placeholder:text-[#F5F5F7]/30 focus:border-[#36D6E7] focus:outline-none"
              />
            </div>

            <div>
              <label
                htmlFor="login-password"
                className="block text-xs font-medium text-[#F5F5F7]/80"
              >
                Password
              </label>
              <input
                id="login-password"
                type="password"
                autoComplete="current-password"
                maxLength={128}
                required
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                className="mt-1.5 w-full rounded-xl border border-white/12 bg-[#080A0F] px-3.5 py-2.5 text-sm text-[#F5F5F7] placeholder:text-[#F5F5F7]/30 focus:border-[#36D6E7] focus:outline-none"
              />
            </div>

            <Button
              disabled={!ready || pending}
              type="submit"
              variant="cyan"
              className="mt-2 w-full"
            >
              <Lock className="h-4 w-4" /> {pending ? "Signing in…" : "Sign in"}
            </Button>
          </form>

          <p className="mt-6 text-center text-xs text-[#F5F5F7]/55">
            New to VIGILON?{" "}
            <Link href="/register" className="text-[#36D6E7] hover:underline">
              Create an account
            </Link>
          </p>
        </div>
      </main>
      <Footer />
    </>
  );
}
