"use client";

import { type FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";

export type Grant = {
  user_id: string;
  full_name: string;
  email: string;
  role: string;
};
const field = "mt-1 block rounded bg-[#151B26] p-2";

export function PropertyAccess({
  propertyId,
  grants,
}: {
  propertyId: string;
  grants: Grant[];
}) {
  const router = useRouter();
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; error?: boolean }>();
  const endpoint = `/api/workspace/properties/${propertyId}/grants`;

  async function mutate(
    method: "POST" | "DELETE",
    data?: FormData,
    userId?: string,
  ) {
    if (busy) return false;
    setBusy(true);
    setMessage(undefined);
    try {
      const { csrf_token } = await authRequest<{ csrf_token: string }>("me");
      const response = await fetch(
        userId ? `${endpoint}/${userId}` : endpoint,
        {
          method,
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf_token,
          },
          body: data ? JSON.stringify(Object.fromEntries(data)) : undefined,
        },
      );
      if (!response.ok) {
        const result = await response.json().catch(() => null);
        throw new Error(
          typeof result?.detail === "string"
            ? result.detail
            : "Property access could not be saved.",
        );
      }
      setMessage({
        text:
          method === "POST"
            ? "Property access granted."
            : "Property access revoked.",
      });
      router.refresh();
      return true;
    } catch (error) {
      setMessage({
        text:
          error instanceof Error
            ? error.message
            : "Property access could not be saved.",
        error: true,
      });
      return false;
    } finally {
      setBusy(false);
    }
  }

  async function grant(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = event.currentTarget;
    if (await mutate("POST", new FormData(form))) form.reset();
  }

  return (
    <section className="mt-6 space-y-4 rounded-xl border border-white/15 p-4">
      <h2 className="text-xl font-semibold">Property access</h2>
      {message && (
        <p role={message.error ? "alert" : "status"}>{message.text}</p>
      )}
      <form
        className="flex flex-wrap items-end gap-3"
        method="post"
        onSubmit={grant}
      >
        <label>
          User email
          <input
            className={field}
            name="email"
            type="email"
            maxLength={254}
            required
          />
        </label>
        <label>
          Access role
          <select className={field} name="role">
            <option value="manager">Property manager</option>
            <option value="operator">Operator</option>
          </select>
        </label>
        <button
          className="rounded bg-[#36D6E7] px-3 py-2 text-[#080A0F]"
          disabled={busy}
        >
          Grant access
        </button>
      </form>
      {grants.length ? (
        <ul className="divide-y divide-white/15">
          {grants.map((entry) => (
            <li
              className="flex flex-wrap items-center gap-3 py-2"
              key={entry.user_id}
            >
              <span>
                {entry.full_name} · {entry.email} · {entry.role}
              </span>
              <button
                className="rounded border border-white/25 px-3 py-1.5"
                disabled={busy}
                onClick={() => mutate("DELETE", undefined, entry.user_id)}
              >
                Revoke access
              </button>
            </li>
          ))}
        </ul>
      ) : (
        <p>No property access grants.</p>
      )}
    </section>
  );
}
