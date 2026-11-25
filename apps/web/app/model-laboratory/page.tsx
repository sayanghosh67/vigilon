import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

type Model = {
  id: string;
  name: string;
  source: string;
  version: string;
  license: string;
  device: string | null;
  status: string;
  classes: Record<string, string>;
  sha256: string;
};
export default async function Models() {
  const { data, error } = await backend<{ status: string; models: Model[] }>(
    "/api/v1/workspace/inference",
  );
  return (
    <Shell title="Model Laboratory">
      {error && <Issue message={error} />}
      {data && (
        <ul className="divide-y divide-white/15 rounded-2xl border border-white/15 bg-[#151B26]">
          {data.models.map((row) => (
            <li key={row.id} className="space-y-2 p-6">
              <h2 className="text-xl font-semibold">{row.name}</h2>
              <p className="text-[#36D6E7]">
                {row.status} · {row.device ?? "No active device"}
              </p>
              <p>{Object.values(row.classes).join(", ")}</p>
              <p className="text-sm text-white/70">
                {row.version} · {row.license}
              </p>
              <code className="block break-all text-xs text-white/65">
                {row.sha256}
              </code>
              <a
                href={row.source}
                target="_blank"
                rel="noreferrer"
                className="text-sm text-[#36D6E7] underline"
              >
                Publisher
              </a>
            </li>
          ))}
        </ul>
      )}
    </Shell>
  );
}
