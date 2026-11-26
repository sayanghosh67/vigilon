"use client";

import Link from "next/link";
import { useEffect, useRef, useState } from "react";
import { authRequest } from "@/lib/auth";
import { monitorTicket } from "@/lib/monitor";

export default function VideoInvestigation() {
  const resultUrl = useRef("");
  const request = useRef<XMLHttpRequest | null>(null);
  const [file, setFile] = useState<File>();
  const [status, setStatus] = useState("Choose a local image or video.");
  const [url, setUrl] = useState("");
  const [isVideo, setIsVideo] = useState(false);
  const [running, setRunning] = useState(false);
  const [cameras, setCameras] = useState<{ id: string; code: string }[]>([]);
  const [camera, setCamera] = useState("");
  const [road, setRoad] = useState(false);
  const [retainEvidence, setRetainEvidence] = useState(false);
  const [created, setCreated] = useState<string[]>([]);
  useEffect(() => {
    fetch("/api/workspace/cameras")
      .then((response) => (response.ok ? response.json() : null))
      .then((data) => {
        if (data) setCameras(data.items);
      })
      .catch(() => {});
  }, []);
  useEffect(
    () => () => {
      request.current?.abort();
      URL.revokeObjectURL(resultUrl.current);
    },
    [],
  );

  async function run() {
    if (!file || running) return;
    setRunning(true);
    try {
      const { csrf_token } = await authRequest<{ csrf_token: string }>("me");
      const movie =
        file.type.startsWith("video/") ||
        /\.(mp4|mov|avi|webm|mkv|ogv)$/i.test(file.name);
      const register = movie && Boolean(camera);
      const query = new URLSearchParams({ annotated: String(!register) });
      if (register) {
        if (retainEvidence && file.size > 16 * 1024 * 1024) {
          throw new Error("Retained video must be at most 16 MiB.");
        }
        query.set("camera_id", camera);
        if (retainEvidence) query.set("retain_evidence", "true");
        query.set(
          "options",
          JSON.stringify({ road_context: road, stopping_candidates: road }),
        );
      }
      setCreated([]);
      const mode = movie ? "video" : "image";
      const cloud = process.env.NEXT_PUBLIC_MONITOR_API_URL;
      const ticket = cloud ? await monitorTicket(mode, csrf_token) : undefined;
      const endpoint = cloud
        ? new URL(`/api/v1/monitor/${mode}`, cloud).href
        : `/api/monitor/${mode}`;
      const xhr = new XMLHttpRequest();
      request.current = xhr;
      xhr.open("POST", `${endpoint}?${query}`);
      xhr.setRequestHeader("Content-Type", "application/octet-stream");
      if (ticket) xhr.setRequestHeader("Authorization", `Bearer ${ticket}`);
      else xhr.setRequestHeader("X-CSRF-Token", csrf_token);
      xhr.responseType = "blob";
      xhr.upload.onprogress = (event) => {
        if (event.lengthComputable)
          setStatus(
            `Uploading ${Math.round((event.loaded / event.total) * 100)}%`,
          );
      };
      xhr.upload.onload = () =>
        setStatus("Upload complete. Running inference…");
      xhr.onerror = () => {
        setStatus("Connection failed.");
        setRunning(false);
      };
      xhr.onabort = () => {
        setStatus("Upload cancelled.");
        setRunning(false);
      };
      xhr.onload = async () => {
        try {
          if (xhr.status !== 200) {
            const message = JSON.parse(await xhr.response.text());
            throw new Error(
              typeof message.detail === "string"
                ? message.detail
                : "Media request failed.",
            );
          }
          if (register) {
            const result = JSON.parse(await xhr.response.text());
            setCreated(result.candidate_ids);
            setStatus(
              `Processed ${result.frames_processed} samples. ${result.candidate_ids.length} new review candidates.`,
            );
            return;
          }
          const source = movie
            ? URL.createObjectURL(xhr.response)
            : `data:image/jpeg;base64,${JSON.parse(await xhr.response.text()).annotated_jpeg_base64}`;
          URL.revokeObjectURL(resultUrl.current);
          resultUrl.current = source;
          setIsVideo(movie);
          setUrl(source);
          setStatus("Annotation ready.");
        } catch (error) {
          setStatus(
            error instanceof Error ? error.message : "Media request failed.",
          );
        } finally {
          setRunning(false);
        }
      };
      setStatus("Uploading…");
      xhr.send(file);
    } catch (error) {
      setStatus(
        error instanceof Error
          ? error.message
          : "Sign in before processing media.",
      );
      setRunning(false);
    }
  }

  return (
    <main className="mx-auto max-w-5xl space-y-6 px-5 py-14">
      <Link href="/" className="text-sm text-[#36D6E7]">
        VIGILON / Home
      </Link>
      <h1 className="text-4xl font-semibold">Video Investigation</h1>
      <label
        className="block rounded-xl border border-dashed border-white/30 p-8"
        onDragOver={(event) => event.preventDefault()}
        onDrop={(event) => {
          event.preventDefault();
          setFile(event.dataTransfer.files[0]);
        }}
      >
        Drop media or select a file
        <input
          className="mt-3 block"
          type="file"
          accept="image/*,video/*,.mkv,.avi"
          onChange={(event) => setFile(event.target.files?.[0])}
        />
        {file && <span className="mt-2 block text-sm">{file.name}</span>}
      </label>
      {cameras.length > 0 && (
        <div className="flex flex-wrap items-center gap-3">
          <label>
            Associate a video with a camera{" "}
            <select
              aria-label="Camera"
              value={camera}
              onChange={(event) => setCamera(event.target.value)}
              className="rounded bg-[#151B26] p-2"
            >
              <option value="">Annotation only</option>
              {cameras.map(({ id, code }) => (
                <option key={id} value={id}>
                  {code}
                </option>
              ))}
            </select>
          </label>
          {camera && (
            <label>
              <input
                type="checkbox"
                checked={road}
                onChange={(event) => setRoad(event.target.checked)}
              />{" "}
              Analyze road context
            </label>
          )}
          {camera && (
            <label>
              <input
                type="checkbox"
                checked={retainEvidence}
                onChange={(event) => setRetainEvidence(event.target.checked)}
              />{" "}
              Retain source video for review (up to 16 MiB)
            </label>
          )}
        </div>
      )}
      {created.length > 0 && (
        <Link
          href="/incident-management"
          className="block text-[#36D6E7] underline"
        >
          Review the new candidates
        </Link>
      )}
      <button
        type="button"
        disabled={!file || running}
        onClick={run}
        className="rounded-lg bg-[#36D6E7] px-4 py-2 text-[#080A0F] disabled:opacity-50"
      >
        Process media
      </button>
      {running && (
        <button
          type="button"
          onClick={() => request.current?.abort()}
          className="ml-3 underline"
        >
          Cancel upload
        </button>
      )}
      <p role="status">{status}</p>
      {url && (
        <>
          {isVideo ? (
            <video controls src={url} className="w-full" />
          ) : (
            <div
              aria-label="Annotated image"
              role="img"
              className="aspect-video bg-contain bg-center bg-no-repeat"
              style={{ backgroundImage: `url("${url}")` }}
            />
          )}
          <a
            href={url}
            download={isVideo ? "annotated.mp4" : "annotated.jpg"}
            className="text-[#36D6E7] underline"
          >
            Download annotated output
          </a>
        </>
      )}
    </main>
  );
}
