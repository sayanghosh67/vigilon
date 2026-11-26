"use client";

import { type FormEvent, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { ArrowLeft, UserPlus } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { authRequest } from "@/lib/auth";

const inputClass =
  "mt-1.5 w-full rounded-xl border border-white/12 bg-[#080A0F] px-3.5 py-2.5 text-sm text-[#F5F5F7] focus:border-[#36D6E7] focus:outline-none";

function Field({
  name,
  label,
  type = "text",
  minLength,
  maxLength = 100,
  autoComplete,
}: {
  name: string;
  label: string;
  type?: string;
  minLength?: number;
  maxLength?: number;
  autoComplete?: string;
}) {
  return (
    <label className="block text-xs font-medium text-[#F5F5F7]/80">
      {label}
      <input
        name={name}
        type={type}
        minLength={minLength}
        maxLength={maxLength}
        autoComplete={autoComplete}
        required
        className={inputClass}
      />
    </label>
  );
}

const subscribe = () => () => {};

export default function RegisterPage() {
  const router = useRouter();
  const ready = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setPending(true);
    setError("");
    const data = Object.fromEntries(
      Array.from(new FormData(event.currentTarget), ([key, value]) => [
        key,
        String(value),
      ]),
    );
    try {
      await authRequest("register", { ...data, kind: "public" });
      router.replace("/account");
      router.refresh();
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Registration failed.");
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <Navbar />
      <main className="flex min-h-screen items-center justify-center bg-[#080A0F] px-6 pt-24 pb-16">
        <div className="glass-panel w-full max-w-lg rounded-3xl p-8">
          <Link
            href="/"
            className="inline-flex items-center gap-2 text-xs text-[#F5F5F7]/60"
          >
            <ArrowLeft className="h-3.5 w-3.5" /> Back to VIGILON
          </Link>
          <h1 className="mt-5 text-2xl font-semibold">
            Create your VIGILON account
          </h1>
          <form
            method="post"
            onSubmit={handleSubmit}
            className="mt-5 space-y-4"
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <Field name="full_name" label="Full name" autoComplete="name" />
              <Field
                name="email"
                label="Email address"
                type="email"
                maxLength={254}
                autoComplete="email"
              />
            </div>
            <Field
              name="password"
              label="Password (at least 12 characters)"
              type="password"
              minLength={12}
              maxLength={128}
              autoComplete="new-password"
            />
            {error && (
              <p role="alert" className="text-sm text-red-300">
                {error}
              </p>
            )}
            <Button
              type="submit"
              disabled={!ready || pending}
              variant="cyan"
              className="w-full"
            >
              <UserPlus className="h-4 w-4" />
              {pending ? "Creating account…" : "Create account"}
            </Button>
            <p className="text-center text-xs text-[#F5F5F7]/60">
              Already registered?{" "}
              <Link href="/login" className="text-[#36D6E7] hover:underline">
                Sign in
              </Link>
            </p>
          </form>
        </div>
      </main>
      <Footer />
    </>
  );
}
