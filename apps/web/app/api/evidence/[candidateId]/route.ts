import type { NextRequest } from "next/server";

export const maxDuration = 60;

const candidateUuid = /^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$/i;

export async function GET(
  request: NextRequest,
  { params }: { params: Promise<{ candidateId: string }> },
) {
  const { candidateId } = await params;
  if (!candidateUuid.test(candidateId)) {
    return new Response(null, { status: 404 });
  }
  const url = new URL(
    `/api/v1/incidents/candidates/${candidateId}/evidence`,
    process.env.API_BASE_URL ?? "http://127.0.0.1:8000",
  );
  try {
    const upstream = await fetch(url, {
      headers: { cookie: request.headers.get("cookie") ?? "" },
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(45000),
    });
    const headers = new Headers({
      "Cache-Control": "private, no-store",
      "X-Content-Type-Options": "nosniff",
    });
    for (const field of [
      "content-type",
      "content-disposition",
      "retry-after",
    ]) {
      const value = upstream.headers.get(field);
      if (value) headers.set(field, value);
    }
    return new Response(upstream.body, { status: upstream.status, headers });
  } catch {
    return Response.json(
      { detail: "Evidence service unavailable" },
      { status: 503, headers: { "Cache-Control": "private, no-store" } },
    );
  }
}
