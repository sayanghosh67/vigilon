import type { NextRequest } from "next/server";

const id = "[a-f0-9-]{36}";
const writes = new RegExp(
  `^(incidents/candidates/${id}/review|incidents/${id}/(manual-escalations|resolve)|notifications/${id}/(read|acknowledge)|properties|properties/${id}/buildings|buildings/${id}/floors|floors/${id}/apartments)$`,
);

async function proxy(
  request: NextRequest,
  { params }: { params: Promise<{ route: string[] }> },
) {
  const path = (await params).route.join("/");
  if (request.method === "GET" ? path !== "cameras" : !writes.test(path)) {
    return new Response(null, { status: 404 });
  }
  const url = new URL(
    `/api/v1/${path}`,
    process.env.API_BASE_URL ?? "http://127.0.0.1:8000",
  );
  const headers = new Headers();
  for (const key of ["content-type", "cookie", "origin", "x-csrf-token"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  try {
    const response = await fetch(url, {
      method: request.method,
      body: request.method === "POST" ? await request.text() : undefined,
      headers,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(7000),
    });
    return new Response(response.body, {
      status: response.status,
      headers: {
        "Cache-Control": "no-store",
        "Content-Type":
          response.headers.get("Content-Type") ?? "application/json",
      },
    });
  } catch {
    return Response.json(
      { detail: "Application backend is unavailable." },
      { status: 503 },
    );
  }
}

export const GET = proxy;
export const POST = proxy;
