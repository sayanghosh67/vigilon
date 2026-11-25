export async function getApiStatus(baseUrl: string): Promise<string> {
  try {
    const response = await fetch(new URL("/health/ready", baseUrl), {
      cache: "no-store",
      signal: AbortSignal.timeout(5000),
    });

    if (response.status === 503) return "Dependencies unavailable";
    if (!response.ok) return "API unavailable";

    const payload = await response.json();
    return payload.status === "ready" ? "Ready" : "API unavailable";
  } catch {
    return "API unavailable";
  }
}
