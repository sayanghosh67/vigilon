"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";
import { Button } from "@/components/ui/button";

type Account = {
  full_name: string;
  email: string;
  role: string;
  residence_matching_pending: boolean;
  authority_status: string | null;
  memberships: { property_id: string; status: string }[];
  csrf_token: string;
};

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
  const [pending, setPending] = useState(false);
  const router = useRouter();

  useEffect(() => {
    void authRequest<Account>("me")
      .then(setAccount)
      .catch((cause: Error) => {
        setError(cause.message);
      });
  }, []);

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
          {account.residence_matching_pending && (
            <p>
              Property verification is pending. You can sign in and check this
              status here.
            </p>
          )}
          {account.memberships.map(({ property_id, status }) => (
            <p key={property_id}>Property membership: {status}</p>
          ))}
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
