import Link from "next/link";
import { Issue, Shell } from "@/components/workspace/Shell";
import { backend } from "@/lib/workspace";
import {
  ApplicationQueue,
  type AuthorityApplication,
} from "./application-queue";

const pageSize = 25;

export default async function AuthorityApplications({
  searchParams,
}: {
  searchParams: Promise<{ page?: string | string[] }>;
}) {
  const { page } = await searchParams;
  const requested = typeof page === "string" ? Number(page) : 1;
  const current = Number.isSafeInteger(requested)
    ? Math.min(10_000, Math.max(1, requested))
    : 1;
  const { data, error } = await backend<AuthorityApplication[]>(
    `/api/v1/authority-applications?limit=${pageSize + 1}&offset=${(current - 1) * pageSize}`,
  );

  return (
    <Shell title="Authority Applications">
      {error && <Issue message={error} />}
      {data && (
        <>
          <ApplicationQueue applications={data.slice(0, pageSize)} />
          {(current > 1 || data.length > pageSize) && (
            <nav
              aria-label="Application pages"
              className="mt-5 flex flex-wrap gap-4"
            >
              {current > 1 && (
                <Link href={`?page=${current - 1}`} className="underline">
                  Previous page
                </Link>
              )}
              <span>Page {current}</span>
              {data.length > pageSize && current < 10_000 && (
                <Link href={`?page=${current + 1}`} className="underline">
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
