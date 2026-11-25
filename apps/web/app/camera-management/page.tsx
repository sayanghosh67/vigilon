import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

type Camera = {
  id: string;
  code: string;
  location: string;
  zone: string;
  camera_type: string;
  active: boolean;
};
export default async function Cameras() {
  const { data, error } = await backend<{ total: number; items: Camera[] }>(
    "/api/v1/cameras?limit=100",
  );
  return (
    <Shell title="Camera Management">
      {error && <Issue message={error} />}
      {data && (
        <p className="mb-4 text-white/70">
          {data.total} registered in your scope
        </p>
      )}
      {data?.items.length ? (
        <div className="overflow-x-auto">
          <table className="w-full min-w-[36rem] text-left">
            <thead className="border-b border-white/20">
              <tr>
                {["Code", "Location", "Zone", "Type", "Registration"].map(
                  (field) => (
                    <th className="p-3" key={field}>
                      {field}
                    </th>
                  ),
                )}
              </tr>
            </thead>
            <tbody>
              {data.items.map((row) => (
                <tr key={row.id} className="border-b border-white/10">
                  <th className="p-3 font-medium">{row.code}</th>
                  <td className="p-3">{row.location}</td>
                  <td className="p-3">{row.zone}</td>
                  <td className="p-3">{row.camera_type}</td>
                  <td className="p-3">{row.active ? "Enabled" : "Disabled"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        data && <p>No cameras have been registered in your scope.</p>
      )}
    </Shell>
  );
}
