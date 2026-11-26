"use client";

import { type FormEvent, useState } from "react";
import { authRequest } from "@/lib/auth";
import { Button } from "@/components/ui/button";

export type Account = {
  full_name: string;
  email: string;
  phone: string | null;
  role: string;
  authority_status: string | null;
  residence_matching_pending: boolean;
  memberships: { property_id: string; status: string }[];
  csrf_token: string;
};

const field = "mt-1 block w-full rounded bg-[#151B26] p-2";

export function ResidenceForm({
  csrf,
  matchingPending,
  onSaved,
}: {
  csrf: string;
  matchingPending: boolean;
  onSaved: (account: Account) => void;
}) {
  const [kind, setKind] = useState("house");
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ text: string; error?: boolean }>();

  async function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (busy) return;
    const form = event.currentTarget;
    const payload = Object.fromEntries(
      Array.from(new FormData(form), ([name, value]) => [
        name,
        String(value).trim(),
      ]),
    );
    setBusy(true);
    setMessage(undefined);
    try {
      onSaved(await authRequest<Account>("residence", payload, csrf));
      form.reset();
      setMessage({ text: "Residence request submitted." });
    } catch (error) {
      setMessage({
        text:
          error instanceof Error
            ? error.message
            : "The request could not be sent.",
        error: true,
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="space-y-3 rounded-xl border border-white/15 p-4">
      <h2 className="text-lg font-semibold">Property membership</h2>
      {matchingPending ? (
        <p>One residence request is awaiting a property match.</p>
      ) : (
        <form method="post" onSubmit={submit} className="space-y-3">
          <label className="block">
            Residence type
            <select
              className={field}
              name="kind"
              value={kind}
              onChange={(event) => setKind(event.target.value)}
            >
              <option value="house">Independent house</option>
              <option value="apartment">Apartment</option>
            </select>
          </label>
          <label className="block">
            Property address
            <input className={field} name="address" required maxLength={300} />
          </label>
          {kind === "house" ? (
            <label className="block">
              Property identifier
              <input
                className={field}
                name="property_identifier"
                required
                minLength={3}
                maxLength={64}
              />
            </label>
          ) : (
            <div className="grid gap-3 sm:grid-cols-3">
              <label>
                Building name
                <input
                  className={field}
                  name="building_name"
                  required
                  maxLength={100}
                />
              </label>
              <label>
                Floor
                <input className={field} name="floor" required maxLength={40} />
              </label>
              <label>
                Flat number
                <input
                  className={field}
                  name="flat_number"
                  required
                  maxLength={40}
                />
              </label>
            </div>
          )}
          <Button variant="cyan" type="submit" disabled={busy}>
            Request membership
          </Button>
        </form>
      )}
      {message && (
        <p role={message.error ? "alert" : "status"}>{message.text}</p>
      )}
    </section>
  );
}
