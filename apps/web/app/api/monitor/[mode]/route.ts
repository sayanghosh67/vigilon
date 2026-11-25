import type { NextRequest } from "next/server";

export async function POST(
  request: NextRequest,
  { params }: { params: Promise<{ mode: string }> },
) {
  const { mode } = await params;
  if (mode !== "image" && mode !== "video" && mode !== "ticket") {
    return new Response(null, { status: 404 });
  }
  const purpose = request.nextUrl.searchParams.get("purpose");
  if (
    mode === "ticket" &&
    !["image", "video", "live", "webcam"].includes(purpose ?? "")
  ) {
    return new Response(null, { status: 404 });
  }
  const path = mode === "ticket" ? `ticket/${purpose}` : mode;
  const upstream = new URL(
    `/api/v1/monitor/${path}`,
    process.env.API_BASE_URL ?? "http://127.0.0.1:8000",
  );
  if (mode !== "ticket") upstream.search = request.nextUrl.search;
  const headers = new Headers();
  for (const key of ["content-type", "cookie", "origin", "x-csrf-token"]) {
    const value = request.headers.get(key);
    if (value) headers.set(key, value);
  }
  try {
    const init: RequestInit & { duplex: "half" } = {
      method: "POST",
      headers,
      body: request.body,
      duplex: "half",
      cache: "no-store",
      redirect: "error",
      signal: request.signal,
    };
    const result = await fetch(upstream, init);
    const outgoing = new Headers({ "Cache-Control": "no-store" });
    for (const key of ["content-type", "content-disposition", "retry-after"]) {
      const value = result.headers.get(key);
      if (value) outgoing.set(key, value);
    }
    return new Response(result.body, {
      status: result.status,
      headers: outgoing,
    });
  } catch {
    return Response.json(
      { detail: "Monitoring service unavailable." },
      { status: 503 },
    );
  }
}
