import type { NextRequest } from "next/server";

export const maxDuration = 60;

const maxBody = 16 * 1024;

async function readBody(body: ReadableStream<Uint8Array> | null) {
  const reader = body?.getReader();
  if (!reader) return "";
  let size = 0;
  const decoder = new TextDecoder();
  let text = "";
  for (;;) {
    const { done, value } = await reader.read();
    if (done) return text + decoder.decode();
    size += value.byteLength;
    if (size > maxBody) {
      await reader.cancel();
      return null;
    }
    text += decoder.decode(value, { stream: true });
  }
}

type Context = { params: Promise<{ action: string }> };

async function proxy(request: NextRequest, { params }: Context) {
  const { action } = await params;
  const allowed =
    request.method === "GET"
      ? action === "me"
      : ["login", "register", "logout", "profile", "residence"].includes(
          action,
        );
  if (!allowed) return new Response(null, { status: 404 });

  const headers = new Headers();
  for (const name of ["content-type", "cookie", "origin", "x-csrf-token"]) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }

  try {
    const body = await readBody(request.body);
    if (body === null) {
      return Response.json(
        { detail: "Request body is too large" },
        { status: 413 },
      );
    }
    const base = process.env.API_BASE_URL ?? "http://127.0.0.1:8000";
    const upstream = await fetch(new URL(`/api/v1/auth/${action}`, base), {
      method: request.method,
      headers,
      body: request.method === "POST" ? body || undefined : undefined,
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(55000),
    });
    const outgoing = new Headers({ "Cache-Control": "no-store" });
    for (const name of ["content-type", "retry-after"]) {
      const value = upstream.headers.get(name);
      if (value) outgoing.set(name, value);
    }
    for (const cookie of upstream.headers.getSetCookie()) {
      outgoing.append("Set-Cookie", cookie);
    }
    return new Response(upstream.body, {
      status: upstream.status,
      headers: outgoing,
    });
  } catch {
    return Response.json(
      { detail: "Authentication service unavailable" },
      { status: 503, headers: { "Cache-Control": "no-store" } },
    );
  }
}

export const GET = proxy;
export const POST = proxy;
