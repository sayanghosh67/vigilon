import assert from "node:assert/strict";
import { test } from "node:test";
import { getApiStatus } from "../apps/web/app/health.ts";

test("reports ready after fetching API readiness", async (context) => {
  const fetchMock = context.mock.method(globalThis, "fetch", async () =>
    Response.json({ status: "ready" }),
  );
  assert.equal(await getApiStatus("http://localhost:8000"), "Ready");
  assert.equal(
    String(fetchMock.mock.calls[0].arguments[0]),
    "http://localhost:8000/health/ready",
  );
});

test("reports dependency failures", async (context) => {
  context.mock.method(
    globalThis,
    "fetch",
    async () => new Response(null, { status: 503 }),
  );
  assert.equal(
    await getApiStatus("http://localhost:8000"),
    "Dependencies unavailable",
  );
});

test("handles network errors", async (context) => {
  context.mock.method(globalThis, "fetch", async () => {
    throw new Error("Connection refused");
  });
  assert.equal(await getApiStatus("http://localhost:8000"), "API unavailable");
});
