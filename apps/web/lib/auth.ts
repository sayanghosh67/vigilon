export async function authRequest<T>(
  action: "login" | "register" | "me" | "logout" | "profile" | "residence",
  body?: Record<string, string | null>,
  csrfToken?: string,
): Promise<T> {
  const headers = new Headers();
  if (body) headers.set("Content-Type", "application/json");
  if (csrfToken) headers.set("X-CSRF-Token", csrfToken);
  const response = await fetch(`/api/auth/${action}`, {
    method: action === "me" ? "GET" : "POST",
    credentials: "same-origin",
    cache: "no-store",
    headers,
    body: body ? JSON.stringify(body) : undefined,
  });
  if (!response.ok) {
    const details = await response.json().catch(() => null);
    throw new Error(
      typeof details?.detail === "string"
        ? details.detail
        : "Review the form fields and try again.",
    );
  }
  return response.status === 204 ? (undefined as T) : response.json();
}
