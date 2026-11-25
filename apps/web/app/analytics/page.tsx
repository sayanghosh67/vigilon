import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

type Row = { date: string; category: string; candidates: number };
export default async function Analytics() {
  const { data, error } = await backend<Row[]>("/api/v1/workspace/analytics");
  const upper = Math.max(1, ...(data ?? []).map((row) => row.candidates));
  return (
    <Shell title="Analytics">
      {error && <Issue message={error} />}
      {data?.length === 0 && <p>No candidate history in your scope.</p>}
      {data?.length ? (
        <ul className="max-w-3xl space-y-4" aria-label="Candidates by UTC day">
          {data.map((row) => (
            <li key={row.date + row.category}>
              <div className="flex justify-between gap-4">
                <span>
                  {row.date} · {row.category.replaceAll("_", " ")}
                </span>
                <span>{row.candidates}</span>
              </div>
              <div
                aria-hidden="true"
                className="mt-1 h-2 rounded bg-[#36D6E7]"
                style={{ width: `${(100 * row.candidates) / upper}%` }}
              />
            </li>
          ))}
        </ul>
      ) : null}
    </Shell>
  );
}
