"use client";

import { type FormEvent, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";
import { type Account, ResidenceForm } from "./residence-form";
import { Button } from "@/components/ui/button";

const roleNames: Record<string, string> = {
  applicant: "Authority applicant",
  authority: "Approved authority",
  manager: "Property owner or building manager",
  operator: "Surveillance operator",
  admin: "Administrator",
  resident: "Resident",
};

export default function AccountPage() {
  const [account, setAccount] = useState<Account>();
  const [error, setError] = useState("");
  const [status, setStatus] = useState("");
  const [pending, setPending] = useState(false);
  const router = useRouter();

  useEffect(() => {
    void authRequest<Account>("me")
      .then(setAccount)
      .catch((cause: Error) => {
        setError(cause.message);
      });
  }, []);

  async function saveProfile(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (!account || pending) return;
    const fields = new FormData(event.currentTarget);
    setError("");
    setStatus("");
    setPending(true);
    try {
      const updated = await authRequest<Account>(
        "profile",
        {
          full_name: String(fields.get("full_name") ?? "").trim(),
          phone: String(fields.get("phone") ?? "").trim() || null,
        },
        account.csrf_token,
      );
      setAccount(updated);
      setStatus("Profile saved.");
    } catch (cause) {
      setError(
        cause instanceof Error ? cause.message : "Profile update failed.",
      );
    } finally {
      setPending(false);
    }
  }

  async function logout() {
    if (!account) return;
    setPending(true);
    try {
      await authRequest("logout", undefined, account.csrf_token);
      router.replace("/login");
    } catch (cause) {
      setError(cause instanceof Error ? cause.message : "Sign-out failed.");
      setPending(false);
    }
  }

  return (
    <main className="mx-auto max-w-lg space-y-4 px-6 py-24">
      <h1 className="text-2xl font-semibold">Your account</h1>
      {error && (
        <p role="alert" className="text-red-300">
          {error}
        </p>
      )}
      {account ? (
        <>
          <p>
            {account.full_name} · {account.email}
          </p>
          <p>{roleNames[account.role] ?? account.role}</p>
          {account.authority_status && (
            <p>Authority verification: {account.authority_status}</p>
          )}
          {account.memberships.map(({ property_id, status }) => (
            <p key={property_id}>Property membership: {status}</p>
          ))}
          <form
            method="post"
            onSubmit={saveProfile}
            className="space-y-3 rounded-xl border border-white/15 p-4"
          >
            <h2 className="text-lg font-semibold">Profile settings</h2>
            <label className="block">
              Full name
              <input
                name="full_name"
                autoComplete="name"
                required
                maxLength={100}
                defaultValue={account.full_name}
                className="mt-1 block w-full rounded bg-[#151B26] p-2"
              />
            </label>
            <label className="block">
              Contact phone (optional)
              <input
                name="phone"
                type="tel"
                autoComplete="tel"
                maxLength={32}
                defaultValue={account.phone ?? ""}
                className="mt-1 block w-full rounded bg-[#151B26] p-2"
              />
            </label>
            <Button type="submit" variant="cyan" disabled={pending}>
              Save profile
            </Button>
            {status && <p role="status">{status}</p>}
          </form>
          {account.role === "resident" && (
            <ResidenceForm
              csrf={account.csrf_token}
              matchingPending={account.residence_matching_pending}
              onSaved={setAccount}
            />
          )}
          <Button variant="cyan" disabled={pending} onClick={logout}>
            Sign out
          </Button>
        </>
      ) : error ? (
        <Link className="text-[#36D6E7]" href="/login">
          Sign in
        </Link>
      ) : (
        <p role="status">Loading account…</p>
      )}
    </main>
  );
}
