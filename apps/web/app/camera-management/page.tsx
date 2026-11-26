import Link from "next/link";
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
const pageSize = 25;
const types = ["fixed", "ptz", "doorbell", "other"];

export default async function Cameras({
  searchParams,
}: {
  searchParams: Promise<Record<string, string | string[] | undefined>>;
}) {
  const params = await searchParams;
  const read = (key: string) => {
    const value = params[key];
    return typeof value === "string" ? value : "";
  };
  const search = read("search").trim().slice(0, 100);
  const type = types.includes(read("camera_type")) ? read("camera_type") : "";
  const active = ["true", "false"].includes(read("active"))
    ? read("active")
    : "";
  const requestedPage = Number(read("page"));
  const page = Number.isInteger(requestedPage)
    ? Math.min(4001, Math.max(1, requestedPage))
    : 1;
  const offset = (page - 1) * pageSize;
  const query = new URLSearchParams();
  if (search) query.set("search", search);
  if (type) query.set("camera_type", type);
  if (active) query.set("active", active);
  const pageLink = (number: number) => {
    const filters = new URLSearchParams(query);
    filters.set("page", String(number));
    return `/camera-management?${filters}`;
  };
  const upstream = new URLSearchParams(query);
  upstream.set("limit", String(pageSize));
  upstream.set("offset", String(offset));
  const { data, error } = await backend<{ total: number; items: Camera[] }>(
    `/api/v1/cameras?${upstream}`,
  );
  return (
    <Shell title="Camera Management">
      {error && <Issue message={error} />}
      <form
        key={query.toString()}
        className="mb-5 flex flex-wrap items-end gap-3"
        action="/camera-management"
      >
        <label className="grid gap-1">
          Search cameras
          <input
            name="search"
            defaultValue={search}
            maxLength={100}
            placeholder="Code, location, or zone"
            className="rounded bg-[#151B26] p-2"
          />
        </label>
        <label className="grid gap-1">
          Camera type
          <select
            name="camera_type"
            defaultValue={type}
            className="rounded bg-[#151B26] p-2"
          >
            <option value="">All types</option>
            {types.map((value) => (
              <option key={value}>{value}</option>
            ))}
          </select>
        </label>
        <label className="grid gap-1">
          Registration
          <select
            name="active"
            defaultValue={active}
            className="rounded bg-[#151B26] p-2"
          >
            <option value="">All registrations</option>
            <option value="true">Enabled</option>
            <option value="false">Disabled</option>
          </select>
        </label>
        <button className="rounded bg-[#36D6E7] px-4 py-2 text-[#080A0F]">
          Apply filters
        </button>
        <Link className="p-2 underline" href="/camera-management">
          Clear filters
        </Link>
      </form>
      {data && (
        <p className="mb-4 text-white/70">
          {data.total} matching cameras in your scope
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
        data && <p>No cameras match this page and filters.</p>
      )}
      {data && (page > 1 || offset + pageSize < data.total) && (
        <nav
          aria-label="Camera result pages"
          className="mt-5 flex items-center gap-4"
        >
          {page > 1 && (
            <Link className="underline" href={pageLink(page - 1)}>
              Previous page
            </Link>
          )}
          <span>Page {page}</span>
          {offset + pageSize < data.total && page < 4001 && (
            <Link className="underline" href={pageLink(page + 1)}>
              Next page
            </Link>
          )}
        </nav>
      )}
    </Shell>
  );
}
