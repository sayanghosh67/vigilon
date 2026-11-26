import { Shell, Issue } from "@/components/workspace/Shell";
import { Action } from "@/components/workspace/Action";
import { backend } from "@/lib/workspace";

export type Candidate = {
  id: string;
  label: string;
  camera_code: string;
  address: string;
  location: string;
  frame_offset: number;
  has_evidence: boolean;
  confidence: number | null;
  decision: string | null;
  incident_id: string | null;
  status: string | null;
};

export default async function IncidentManagement() {
  const { data, error } = await backend<Candidate[]>(
    "/api/v1/incidents/candidates",
  );
  return (
    <Shell title="Incident Management">
      {error && <Issue message={error} />}
      {data?.length === 0 && <p>No review candidates in your scope.</p>}
      {data?.map((row) => (
        <article className="border-b border-white/15 py-5" key={row.id}>
          <h2 className="text-xl font-semibold">
            {row.label.replaceAll("_", " ")}
          </h2>
          <p>
            {row.camera_code} · {row.address} · {row.location}
          </p>
          <p className="text-white/65">
            Uploaded clip at {row.frame_offset.toFixed(1)} s ·{" "}
            {row.confidence === null
              ? "Heuristic"
              : `Score ${row.confidence.toFixed(3)}`}{" "}
            · {row.status ?? row.decision ?? "Pending review"}
          </p>
          {row.has_evidence && (
            <a
              className="mt-2 inline-block text-[#36D6E7] underline"
              href={`/api/evidence/${row.id}`}
            >
              Download retained source clip
            </a>
          )}
          {(!row.decision || row.decision === "inconclusive") && (
            <Action
              path={`incidents/candidates/${row.id}/review`}
              label="Submit review"
            >
              <select
                name="decision"
                aria-label="Decision"
                className="rounded bg-[#151B26] p-2"
              >
                <option value="approve">Verify</option>
                <option value="reject">Reject</option>
                <option value="inconclusive">Inconclusive</option>
              </select>
              <input
                required
                minLength={3}
                maxLength={500}
                name="reason"
                aria-label="Review reason"
                placeholder="Review reason"
                className="rounded border border-white/20 bg-[#151B26] p-2"
              />
            </Action>
          )}
          {row.incident_id && row.status !== "resolved" && (
            <Action
              path={`incidents/${row.incident_id}/resolve`}
              label="Resolve incident"
            />
          )}
        </article>
      ))}
    </Shell>
  );
}
