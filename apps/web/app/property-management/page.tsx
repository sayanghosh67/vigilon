import Link from "next/link";
import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";
import {
  ResidenceReview,
  type Member,
  type ResidenceRequest,
} from "./residence-review";
import { PropertyAccess, type Grant } from "./property-access";
import { InventoryForms, type Inventory } from "./inventory-forms";

type Property = {
  id: string;
  identifier: string;
  address: string;
  kind: "house" | "apartment";
};

export default async function PropertyManagement({
  searchParams,
}: {
  searchParams: Promise<{ property?: string; page?: string }>;
}) {
  const { property, page } = await searchParams;
  const requested = Number(page);
  const currentPage = Number.isInteger(requested)
    ? Math.min(10000, Math.max(1, requested))
    : 1;
  const [properties, account] = await Promise.all([
    backend<Property[]>(
      `/api/v1/properties?limit=51&offset=${(currentPage - 1) * 50}`,
    ),
    backend<{ role: string }>("/api/v1/auth/me"),
  ]);
  const administrator = account.data?.role === "admin";
  const propertyId =
    properties.data &&
    typeof property === "string" &&
    /^[a-f0-9-]{36}$/.test(property)
      ? property
      : undefined;
  const [selected, requests, memberships, grants] = await Promise.all([
    administrator && propertyId
      ? backend<Inventory>(`/api/v1/properties/${propertyId}/inventory`)
      : undefined,
    administrator && properties.data
      ? backend<ResidenceRequest[]>("/api/v1/residence-requests")
      : undefined,
    propertyId
      ? backend<Member[]>(`/api/v1/properties/${propertyId}/memberships`)
      : undefined,
    administrator && propertyId
      ? backend<Grant[]>(`/api/v1/properties/${propertyId}/grants`)
      : undefined,
  ]);
  return (
    <Shell title="Properties">
      {properties.error && <Issue message={properties.error} />}
      {properties.data && (
        <>
          {administrator && (
            <InventoryForms
              key={`inventory-${propertyId ?? ""}`}
              inventory={selected?.data}
            />
          )}
          {grants?.error && <Issue message={grants.error} />}
          {propertyId && grants?.data && (
            <PropertyAccess
              key={`grants-${propertyId}`}
              propertyId={propertyId}
              grants={grants.data}
            />
          )}
          {selected?.error && <Issue message={selected.error} />}
          {requests?.error && <Issue message={requests.error} />}
          {memberships?.error && <Issue message={memberships.error} />}
          <ResidenceReview
            key={`review-${propertyId ?? ""}`}
            propertyId={propertyId}
            requests={requests?.data}
            members={memberships?.data}
          />
          <h2 className="mt-8 text-2xl font-semibold">Registered properties</h2>
          <ul className="mt-3 divide-y divide-white/15">
            {properties.data.slice(0, 50).map((item) => (
              <li key={item.id} className="py-3">
                <Link
                  className="text-[#36D6E7] underline"
                  href={`/property-management?property=${item.id}&page=${currentPage}`}
                >
                  {item.identifier}
                </Link>
                <span className="ml-3 text-white/70">
                  {item.address} · {item.kind}
                </span>
              </li>
            ))}
          </ul>
          {properties.data.length === 0 && <p>No properties on this page.</p>}
          {(currentPage > 1 || properties.data.length > 50) && (
            <nav aria-label="Property pages" className="mt-4 flex gap-4">
              {currentPage > 1 && (
                <Link className="underline" href={`?page=${currentPage - 1}`}>
                  Previous page
                </Link>
              )}
              <span>Page {currentPage}</span>
              {properties.data.length > 50 && currentPage < 10000 && (
                <Link className="underline" href={`?page=${currentPage + 1}`}>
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
