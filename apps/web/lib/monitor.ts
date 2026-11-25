import { authRequest } from "./auth";

export async function monitorTicket(
  purpose: "image" | "video" | "live",
  csrfToken?: string,
): Promise<string> {
  const csrf =
    csrfToken ?? (await authRequest<{ csrf_token: string }>("me")).csrf_token;
  const response = await fetch(`/api/monitor/ticket?purpose=${purpose}`, {
    method: "POST",
    headers: { "X-CSRF-Token": csrf },
    cache: "no-store",
  });
  const result = await response.json();
  if (!response.ok) {
    throw new Error(result.detail ?? "Monitoring authorization unavailable.");
  }
  return result.ticket;
}

export async function openMonitorSocket(url: URL): Promise<WebSocket> {
  if (process.env.NEXT_PUBLIC_MONITOR_WS_URL) {
    return new WebSocket(url, ["vigilon-monitor", await monitorTicket("live")]);
  }
  return new WebSocket(url);
}
