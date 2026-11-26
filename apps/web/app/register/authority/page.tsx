"use client";

import { type FormEvent, useState, useSyncExternalStore } from "react";
import Link from "next/link";
import { RegistrationField } from "@/components/auth/RegistrationField";
import { Navbar } from "@/components/layout/Navbar";
import { Footer } from "@/components/layout/Footer";
import { Button } from "@/components/ui/button";
import { authRequest } from "@/lib/auth";

const subscribe = () => () => {};

export default function AuthorityRegistrationPage() {
  const ready = useSyncExternalStore(
    subscribe,
    () => true,
    () => false,
  );
  const [pending, setPending] = useState(false);
  const [submitted, setSubmitted] = useState(false);
  const [error, setError] = useState("");

  async function apply(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (pending) return;
    setPending(true);
    setError("");
    const fields = Object.fromEntries(
      [...new FormData(event.currentTarget)].map(([key, value]) => [
        key,
        String(value),
      ]),
    );
    try {
      await authRequest("register", { ...fields, kind: "authority" });
      setSubmitted(true);
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The application could not be submitted.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <>
      <Navbar />
      <main className="flex min-h-screen items-center justify-center bg-[#080A0F] px-6 pb-16 pt-24">
        <div className="glass-panel w-full max-w-xl rounded-3xl p-8">
          <Link
            href="/register"
            className="text-xs text-[#36D6E7] hover:underline"
          >
            Back to resident registration
          </Link>
          <h1 className="mt-5 text-2xl font-semibold">
            Apply for authority access
          </h1>
          {submitted ? (
            <div className="mt-5 space-y-3">
              <p role="status">
                Application submitted for administrator review.
              </p>
              <p className="text-sm text-white/75">
                Sign in with your new account to check its review status.
              </p>
              <Link href="/login" className="text-[#36D6E7] hover:underline">
                Sign in to view your application
              </Link>
            </div>
          ) : (
            <form method="post" onSubmit={apply} className="mt-5 space-y-4">
              <p className="text-sm text-white/75">
                Authority access requires administrator approval for your
                jurisdiction.
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <RegistrationField
                  name="full_name"
                  label="Full name"
                  autoComplete="name"
                />
                <RegistrationField
                  name="email"
                  label="Email address"
                  type="email"
                  maxLength={254}
                  autoComplete="email"
                />
                <RegistrationField
                  name="phone"
                  label="Contact phone"
                  type="tel"
                  maxLength={32}
                  autoComplete="tel"
                />
                <RegistrationField
                  name="department"
                  label="Department"
                  autoComplete="organization"
                />
                <RegistrationField name="official_id" label="Official ID" />
                <RegistrationField name="jurisdiction" label="Jurisdiction" />
              </div>
              <RegistrationField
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
                variant="cyan"
                disabled={!ready || pending}
                className="w-full"
              >
                {pending ? "Submitting…" : "Submit authority application"}
              </Button>
            </form>
          )}
        </div>
      </main>
      <Footer />
    </>
  );
}
