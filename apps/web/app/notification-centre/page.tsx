import { Shell, Issue } from "@/components/workspace/Shell";
import { Action } from "@/components/workspace/Action";
import { backend } from "@/lib/workspace";

type Notice = {
  id: string;
  type: string;
  address: string;
  location: string;
  read_at: string | null;
};
export default async function Notifications() {
  const { data, error } = await backend<Notice[]>("/api/v1/notifications");
  return (
    <Shell title="Notification Centre">
      {error && <Issue message={error} />}
      {data?.length === 0 && <p>No notifications.</p>}
      {data?.map((row) => (
        <article className="border-b border-white/15 py-4" key={row.id}>
          <h2 className="text-xl font-semibold">
            {row.type.replaceAll("_", " ")}
          </h2>
          <p>
            {row.address} · {row.location}
            {row.read_at ? " · Read" : " · Unread"}
          </p>
          {!row.read_at && (
            <Action path={`notifications/${row.id}/read`} label="Mark read" />
          )}
          <Action
            path={`notifications/${row.id}/acknowledge`}
            label="Acknowledge incident"
          />
        </article>
      ))}
    </Shell>
  );
}
