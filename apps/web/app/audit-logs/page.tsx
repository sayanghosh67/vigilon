import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

type Row = {
  id: string;
  actor_id: string | null;
  action: string;
  target_id: string;
  created_at: string;
};
export default async function AuditLogs() {
  const { data, error } = await backend<Row[]>("/api/v1/workspace/audit");
  return (
    <Shell title="Audit Logs">
      {error && <Issue message={error} />}
      {data?.length === 0 && <p>No audit records.</p>}
      {data?.length ? (
        <div className="overflow-x-auto">
          <table className="min-w-[42rem] w-full text-left">
            <thead>
              <tr>
                {["Timestamp UTC", "Action", "Actor", "Target"].map((item) => (
                  <th key={item} className="p-3">
                    {item}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {data.map((row) => (
                <tr className="border-t border-white/15" key={row.id}>
                  <td className="p-3">{row.created_at}</td>
                  <td className="p-3">{row.action}</td>
                  <td className="p-3 font-mono text-xs">
                    {row.actor_id ?? "System"}
                  </td>
                  <td className="p-3 font-mono text-xs">{row.target_id}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : null}
    </Shell>
  );
}
