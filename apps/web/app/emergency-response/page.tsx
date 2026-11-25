import { Shell, Issue } from "@/components/workspace/Shell";
import { Action } from "@/components/workspace/Action";
import { backend } from "@/lib/workspace";
import type { Candidate } from "../incident-management/page";

export default async function EmergencyResponse() {
  const { data, error } = await backend<Candidate[]>(
    "/api/v1/incidents/candidates",
  );
  const incidents = data?.filter(
    (row) => row.incident_id && row.status !== "resolved",
  );
  return (
    <Shell title="Emergency Response">
      {error && <Issue message={error} />}
      <p className="text-white/75">
        Log a manual escalation after contacting the responsible organization.
        The record does not send an external message.
      </p>
      {incidents?.length === 0 && (
        <p className="mt-6">No open verified incidents in your scope.</p>
      )}
      {incidents?.map((row) => (
        <article className="border-b border-white/15 py-4" key={row.id}>
          <h2 className="text-xl">
            {row.camera_code} · {row.location}
          </h2>
          <Action
            path={`incidents/${row.incident_id}/manual-escalations`}
            label="Save manual record"
          >
            <select
              name="department"
              aria-label="Organization"
              className="rounded bg-[#151B26] p-2"
            >
              {[
                "fire brigade",
                "police",
                "traffic authority",
                "ambulance",
                "building management",
              ].map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
            <input
              required
              minLength={3}
              maxLength={100}
              name="reference"
              aria-label="Manual contact reference"
              placeholder="Manual contact reference"
              className="rounded border border-white/20 bg-[#151B26] p-2"
            />
          </Action>
        </article>
      ))}
    </Shell>
  );
}
