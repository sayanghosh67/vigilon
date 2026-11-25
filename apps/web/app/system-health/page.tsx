import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

export default async function SystemHealth() {
  const [api, inference] = await Promise.all([
    backend<{ checks: Record<string, string> }>("/health/ready"),
    backend<{ status: string }>("/api/v1/workspace/inference"),
  ]);
  return (
    <Shell title="System Health">
      {api.error && <Issue message={api.error} />}
      <dl className="space-y-3">
        {api.data &&
          Object.entries(api.data.checks).map(([key, value]) => (
            <div key={key} className="flex gap-4">
              <dt className="capitalize">{key}</dt>
              <dd>{value}</dd>
            </div>
          ))}
        <div className="flex gap-4">
          <dt>Inference</dt>
          <dd>{inference.data?.status ?? inference.error}</dd>
        </div>
      </dl>
    </Shell>
  );
}
