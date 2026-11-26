import Link from "next/link";
import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";

const roles = [
  "resident",
  "applicant",
  "authority",
  "manager",
  "operator",
  "admin",
];

type User = {
  id: string;
  email: string;
  full_name: string;
  role: string;
  active: boolean;
};

export default async function UserManagement({
  searchParams,
}: {
  searchParams: Promise<{ search?: string; role?: string; page?: string }>;
}) {
  const params = await searchParams;
  const search =
    typeof params.search === "string" ? params.search.trim().slice(0, 100) : "";
  const role =
    typeof params.role === "string" && roles.includes(params.role)
      ? params.role
      : "";
  const requested = Number(params.page);
  const page = Number.isInteger(requested)
    ? Math.min(10000, Math.max(1, requested))
    : 1;
  const pageSize = 25;
  const filters = new URLSearchParams();
  if (search) filters.set("search", search);
  if (role) filters.set("role", role);
  const pageLink = (nextPage: number) => {
    const query = new URLSearchParams(filters);
    query.set("page", String(nextPage));
    return `/user-management?${query}`;
  };
  const query = new URLSearchParams(filters);
  query.set("limit", String(pageSize + 1));
  query.set("offset", String((page - 1) * pageSize));
  const { data, error } = await backend<User[]>(`/api/v1/users?${query}`);

  return (
    <Shell title="User Directory">
      {error && <Issue message={error} />}
      {data && (
        <>
          <form
            action="/user-management"
            key={filters.toString()}
            className="mb-5 flex flex-wrap items-end gap-3"
          >
            <label className="grid gap-1">
              Name or email
              <input
                name="search"
                defaultValue={search}
                maxLength={100}
                className="rounded bg-[#151B26] p-2"
              />
            </label>
            <label className="grid gap-1">
              Role
              <select
                name="role"
                aria-label="Role"
                defaultValue={role}
                className="rounded bg-[#151B26] p-2"
              >
                <option value="">All roles</option>
                {roles.map((value) => (
                  <option key={value}>{value}</option>
                ))}
              </select>
            </label>
            <button className="rounded bg-[#36D6E7] px-4 py-2 text-[#080A0F]">
              Apply filters
            </button>
            <Link className="p-2 underline" href="/user-management">
              Clear filters
            </Link>
          </form>
          {data.length > 0 ? (
            <div className="overflow-x-auto">
              <table className="w-full min-w-[30rem] text-left">
                <thead className="border-b border-white/20">
                  <tr>
                    {["Name", "Email", "Role", "Account status"].map(
                      (label) => (
                        <th key={label} scope="col" className="p-3">
                          {label}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {data.slice(0, pageSize).map((user) => (
                    <tr key={user.id} className="border-b border-white/10">
                      <th scope="row" className="p-3 font-medium">
                        {user.full_name}
                      </th>
                      <td className="p-3">{user.email}</td>
                      <td className="p-3">{user.role}</td>
                      <td className="p-3">
                        {user.active ? "Enabled" : "Disabled"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <p>No users match these filters.</p>
          )}
          {(page > 1 || data.length > pageSize) && (
            <nav aria-label="User result pages" className="mt-5 flex gap-4">
              {page > 1 && (
                <Link href={pageLink(page - 1)} className="underline">
                  Previous page
                </Link>
              )}
              <span>Page {page}</span>
              {data.length > pageSize && page < 10000 && (
                <Link href={pageLink(page + 1)} className="underline">
                  Next page
                </Link>
              )}
            </nav>
          )}
        </>
      )}
    </Shell>
  );
}
