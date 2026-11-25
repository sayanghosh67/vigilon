"use client";
import { useState, type ReactNode, type FormEvent } from "react";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";

export function Action({
  path,
  label,
  children,
}: {
  path: string;
  label: string;
  children?: ReactNode;
}) {
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const router = useRouter();
  async function run(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const body = Object.fromEntries(new FormData(event.currentTarget));
    setBusy(true);
    try {
      const account = await authRequest<{ csrf_token: string }>("me");
      const result = await fetch(`/api/workspace/${path}`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": account.csrf_token,
        },
        body: JSON.stringify(body),
      });
      const payload = await result.json();
      if (!result.ok)
        throw new Error(
          typeof payload.detail === "string"
            ? payload.detail
            : "Invalid form values.",
        );
      setMessage(
        payload.status === "manual_record_only"
          ? "Manual record saved."
          : "Saved.",
      );
      router.refresh();
    } catch (error) {
      setMessage(error instanceof Error ? error.message : "Request failed.");
    } finally {
      setBusy(false);
    }
  }
  return (
    <form onSubmit={run} className="my-3 flex flex-wrap items-center gap-2">
      {children}
      <button
        disabled={busy}
        className="rounded-md border border-[#36D6E7]/45 px-3 py-1 text-sm text-[#36D6E7] disabled:opacity-50"
      >
        {busy ? "Saving…" : label}
      </button>
      {message && (
        <span role="status" className="text-sm">
          {message}
        </span>
      )}
    </form>
  );
}
