import Link from "next/link";
import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

const stats = {
  registered_cameras: "Registered cameras",
  enabled_cameras: "Enabled cameras",
  pending_candidates: "Pending candidates",
  verified_incidents: "Verified incidents",
  unread_notifications: "Unread notifications",
};

export default async function CommandCentre() {
  const { data, error } = await backend<Record<keyof typeof stats, number>>(
    "/api/v1/workspace/summary",
  );
  return (
    <Shell title="Command Centre">
      {error && <Issue message={error} />}
      {data && (
        <dl className="grid grid-cols-2 divide-y divide-white/10 rounded-2xl border border-white/10 bg-[#151B26] sm:grid-cols-3 xl:grid-cols-5">
          {(Object.keys(stats) as (keyof typeof stats)[]).map((key) => (
            <div key={key} className="space-y-3 p-6">
              <dt className="text-sm text-white/65">{stats[key]}</dt>
              <dd className="text-4xl tabular-nums">{data[key]}</dd>
            </div>
          ))}
        </dl>
      )}
      <div className="mt-8 flex flex-wrap gap-4">
        <Link
          href="/live-monitor"
          className="rounded-lg bg-[#36D6E7] px-4 py-2 text-[#080A0F]"
        >
          Start a webcam session
        </Link>
        <Link
          href="/video-investigation"
          className="rounded-lg border border-white/20 px-4 py-2"
        >
          Analyze local media
        </Link>
      </div>
    </Shell>
  );
}
