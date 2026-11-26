"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { authRequest } from "@/lib/auth";

export type ResidenceRequest = {
  user_id: string;
  full_name: string;
  residence: {
    kind: string;
    address: string;
    property_identifier?: string;
    building_name?: string;
    floor?: string;
    flat_number?: string;
  };
};
export type Member = { id: string; full_name: string; email: string };
const button = "rounded border border-white/25 px-3 py-1.5 disabled:opacity-50";

export function ResidenceReview({
  propertyId,
  requests,
  members,
}: {
  propertyId?: string;
  requests?: ResidenceRequest[];
  members?: Member[];
}) {
  const router = useRouter();
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  async function submit(path: string, message: string, approved?: boolean) {
    if (pending) return;
    setPending(true);
    setStatus("");
    setError("");
    try {
      const { csrf_token } = await authRequest<{ csrf_token: string }>("me");
      const response = await fetch(`/api/workspace/${path}`, {
        method: approved === undefined ? "POST" : "PUT",
        headers: {
          "Content-Type": "application/json",
          "X-CSRF-Token": csrf_token,
        },
        body: approved === undefined ? undefined : JSON.stringify({ approved }),
      });
      if (!response.ok) {
        const error = await response.json().catch(() => null);
        throw new Error(
          typeof error?.detail === "string"
            ? error.detail
            : "The review could not be saved.",
        );
      }
      setStatus(message);
      router.refresh();
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The review could not be saved.",
      );
    } finally {
      setPending(false);
    }
  }

  if (!requests && (!propertyId || !members)) return null;

  return (
    <section className="mt-6 space-y-4 rounded-xl border border-white/15 p-4">
      {status && <p role="status">{status}</p>}
      {error && (
        <p role="alert" className="text-red-300">
          {error}
        </p>
      )}
      {requests && (
        <div>
          <h2 className="text-xl font-semibold">
            Unmatched residence requests
          </h2>
          {requests.length === 0 && <p>No pending requests.</p>}
          <ul className="divide-y divide-white/15">
            {requests.map(({ user_id, full_name, residence }) => (
              <li
                key={user_id}
                className="flex flex-wrap items-center gap-3 py-3"
              >
                <span>
                  {full_name} · {residence.address}
                  {[
                    residence.property_identifier,
                    residence.building_name,
                    residence.floor,
                    residence.flat_number,
                  ]
                    .filter(Boolean)
                    .map((value, index) => (
                      <span key={index}> · {value}</span>
                    ))}
                </span>
                <button
                  className={button}
                  disabled={pending}
                  onClick={() =>
                    submit(
                      `residence-requests/${user_id}/match`,
                      "Residence matched. Membership is ready for review.",
                    )
                  }
                >
                  Match residence
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
      {propertyId && members && (
        <div>
          <h2 className="text-xl font-semibold">
            Pending property memberships
          </h2>
          {members.length === 0 && <p>No pending memberships.</p>}
          <ul className="divide-y divide-white/15">
            {members.map(({ id, full_name, email }) => (
              <li key={id} className="flex flex-wrap items-center gap-3 py-3">
                <span>
                  {full_name} · {email}
                </span>
                <button
                  className={button}
                  disabled={pending}
                  onClick={() =>
                    submit(
                      `properties/${propertyId}/memberships/${id}/review`,
                      "Membership approved.",
                      true,
                    )
                  }
                >
                  Approve
                </button>
                <button
                  className={button}
                  disabled={pending}
                  onClick={() =>
                    submit(
                      `properties/${propertyId}/memberships/${id}/review`,
                      "Membership rejected.",
                      false,
                    )
                  }
                >
                  Reject
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}
    </section>
  );
}
