import "server-only";
import { cookies } from "next/headers";
import { redirect } from "next/navigation";

export async function backend<T>(
  path: string,
): Promise<{ data?: T; error?: string }> {
  let response;
  try {
    response = await fetch(
      new URL(path, process.env.API_BASE_URL ?? "http://127.0.0.1:8000"),
      {
        headers: { cookie: (await cookies()).toString() },
        cache: "no-store",
        signal: AbortSignal.timeout(6000),
      },
    );
  } catch {
    return { error: "The service could not be reached." };
  }
  if (response.status === 401) redirect("/login");
  if (!response.ok) {
    const payload = await response.json().catch(() => ({}));
    return {
      error:
        typeof payload.detail === "string"
          ? payload.detail
          : "The service could not load this view.",
    };
  }
  return { data: await response.json() };
}
