"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Issue } from "@/components/workspace/Shell";
import { authRequest } from "@/lib/auth";

export type AuthorityApplication = {
  id: string;
  department: string;
  official_id: string;
  jurisdiction: string;
};

type Decision = { application: AuthorityApplication; approve: boolean };

const button = "rounded border border-white/25 px-3 py-1.5 disabled:opacity-50";

export function ApplicationQueue({
  applications,
}: {
  applications: AuthorityApplication[];
}) {
  const router = useRouter();
  const [decision, setDecision] = useState<Decision>();
  const [pending, setPending] = useState(false);
  const [status, setStatus] = useState("");
  const [error, setError] = useState("");

  function choose(application: AuthorityApplication, approve: boolean) {
    setStatus("");
    setError("");
    setDecision({ application, approve });
  }

  async function submit() {
    if (!decision || pending) return;
    const { application, approve } = decision;
    setPending(true);
    setError("");
    try {
      const { csrf_token } = await authRequest<{ csrf_token: string }>("me");
      const response = await fetch(
        `/api/workspace/authority-applications/${application.id}/review`,
        {
          method: "PUT",
          headers: {
            "Content-Type": "application/json",
            "X-CSRF-Token": csrf_token,
          },
          body: JSON.stringify({ approved: approve }),
        },
      );
      if (!response.ok) {
        const payload = await response.json().catch(() => null);
        if (response.status === 409) {
          setDecision(undefined);
          router.refresh();
        }
        throw new Error(
          typeof payload?.detail === "string"
            ? payload.detail
            : "The decision could not be saved.",
        );
      }
      setStatus(`Application ${approve ? "approved" : "rejected"}.`);
      setDecision(undefined);
      router.refresh();
    } catch (cause) {
      setError(
        cause instanceof Error
          ? cause.message
          : "The decision could not be saved.",
      );
    } finally {
      setPending(false);
    }
  }

  return (
    <section aria-labelledby="pending-applications" className="space-y-4">
      <h2 id="pending-applications" className="text-xl font-semibold">
        Pending applications
      </h2>
      {status && <p role="status">{status}</p>}
      {error && <Issue message={error} />}
      {applications.length === 0 && (
        <p>No pending applications on this page.</p>
      )}
      <ul className="divide-y divide-white/15">
        {applications.map((application) => {
          const selected = decision?.application.id === application.id;
          return (
            <li key={application.id} className="space-y-3 py-4">
              <h3 className="break-words font-semibold">
                {application.department}
              </h3>
              <dl className="flex flex-wrap gap-x-6 gap-y-2 text-white/75">
                <div className="min-w-0">
                  <dt className="font-medium">Official ID</dt>
                  <dd className="break-all">{application.official_id}</dd>
                </div>
                <div className="min-w-0">
                  <dt className="font-medium">Jurisdiction</dt>
                  <dd className="break-words">{application.jurisdiction}</dd>
                </div>
              </dl>
              {selected ? (
                <div className="space-y-2">
                  <p>
                    {decision.approve
                      ? "Approve this application and grant authority access for the listed jurisdiction?"
                      : "Reject this authority application?"}
                  </p>
                  <div className="flex flex-wrap gap-2">
                    <button
                      type="button"
                      className={button}
                      disabled={pending}
                      onClick={submit}
                    >
                      {decision.approve
                        ? "Confirm approval"
                        : "Confirm rejection"}
                    </button>
                    <button
                      type="button"
                      className={button}
                      disabled={pending}
                      onClick={() => {
                        setDecision(undefined);
                        setError("");
                      }}
                    >
                      Cancel
                    </button>
                  </div>
                </div>
              ) : (
                <div className="flex flex-wrap gap-2">
                  <button
                    type="button"
                    className={button}
                    disabled={pending}
                    onClick={() => choose(application, true)}
                  >
                    Approve
                  </button>
                  <button
                    type="button"
                    className={button}
                    disabled={pending}
                    onClick={() => choose(application, false)}
                  >
                    Reject
                  </button>
                </div>
              )}
            </li>
          );
        })}
      </ul>
    </section>
  );
}
