"use client";

import { useEffect, useRef, useState } from "react";
import Link from "next/link";
import { authRequest } from "@/lib/auth";
import { openMonitorSocket } from "@/lib/monitor";

type Detection = {
  label: string;
  confidence: number;
  box: [number, number, number, number];
  track_id: string | null;
};
type Frame = {
  width: number;
  height: number;
  jpeg?: string;
  status?: string;
  latency_ms: number;
  detections: Detection[];
  events: { type: string; timestamp_seconds: number }[];
};

export default function LiveMonitor() {
  const video = useRef<HTMLVideoElement>(null);
  const media = useRef<MediaStream | null>(null);
  const socket = useRef<WebSocket | null>(null);
  const timer = useRef<number | undefined>(undefined);
  const generation = useRef(0);
  const [state, setState] = useState("Stopped");
  const [frame, setFrame] = useState<Frame>();
  const [timeline, setTimeline] = useState<Frame["events"]>([]);
  const [confidence, setConfidence] = useState(0.25);
  const [camera, setCamera] = useState("");
  const [cameras, setCameras] = useState<{ id: string; code: string }[]>([]);
  useEffect(() => {
    fetch("/api/workspace/cameras")
      .then((resp) => (resp.ok ? resp.json() : null))
      .then((data) => {
        if (data) setCameras(data.items);
      })
      .catch(() => {});
  }, []);

  useEffect(
    () => () => {
      generation.current++;
      socket.current?.close();
      media.current?.getTracks().forEach((track) => track.stop());
      window.clearTimeout(timer.current);
    },
    [],
  );

  function stop(message = "Stopped") {
    generation.current++;
    window.clearTimeout(timer.current);
    const connection = socket.current;
    socket.current = null;
    connection?.close();
    media.current?.getTracks().forEach((track) => track.stop());
    media.current = null;
    if (video.current) video.current.srcObject = null;
    setFrame(undefined);
    setState(message);
  }

  function socketUrl() {
    const protocol = location.protocol === "https:" ? "wss:" : "ws:";
    const url = new URL(
      process.env.NEXT_PUBLIC_MONITOR_WS_URL ??
        `${protocol}//${location.hostname}:8000/api/v1/monitor/live`,
      location.origin,
    );
    url.searchParams.set("options", JSON.stringify({ fps: 3, confidence }));
    return url;
  }

  async function start(resumeAttempts = 0) {
    if (camera) {
      stop("Connecting to registered camera…");
      setTimeline([]);
      const token = generation.current;
      try {
        const url = socketUrl();
        url.pathname = url.pathname.replace(
          /\/live$/,
          `/cameras/${camera}/live`,
        );
        const connection = await openMonitorSocket(url, "live");
        if (generation.current !== token) {
          connection.close();
          return;
        }
        socket.current = connection;
        connection.onmessage = ({ data }) => {
          const result = JSON.parse(data) as Frame;
          if (
            result.status === "unconfigured" ||
            result.status === "unavailable"
          ) {
            stop(
              result.status === "unconfigured"
                ? "No RTSP source configured."
                : "Inference unavailable.",
            );
          } else if (result.status === "reconnecting") {
            setFrame(undefined);
            setState("Camera disconnected. Reconnecting…");
          } else if (result.jpeg) {
            setState("Monitoring");
            setFrame(result);
            setTimeline((prior) => [...result.events, ...prior].slice(0, 30));
          }
        };
        connection.onclose = () => {
          if (socket.current === connection)
            stop("Registered camera session closed.");
        };
      } catch {
        stop("Unable to start the registered camera.");
      }
      return;
    }
    if (!navigator.mediaDevices?.getUserMedia) {
      setState("Camera access requires localhost or HTTPS.");
      return;
    }
    stop("Waiting for camera permission…");
    setTimeline([]);
    const token = generation.current;
    try {
      const account = await authRequest<{ role: string }>("me");
      if (
        !["resident", "admin", "manager", "operator"].includes(account.role)
      ) {
        throw new Error("This account cannot start a webcam session.");
      }
      if (generation.current !== token) return;
      const stream = await navigator.mediaDevices.getUserMedia({
        video: true,
        audio: false,
      });
      if (generation.current !== token || !video.current) {
        stream.getTracks().forEach((track) => track.stop());
        return;
      }
      media.current = stream;
      video.current.srcObject = stream;
      await video.current.play();
      stream.getVideoTracks()[0].onended = () => {
        if (generation.current === token) stop("Camera disconnected.");
      };
      const url = socketUrl();
      const connection = await openMonitorSocket(url, "webcam");
      if (generation.current !== token) {
        connection.close();
        return;
      }
      socket.current = connection;
      const canvas = document.createElement("canvas");
      const context = canvas.getContext("2d");
      if (!context) throw new Error("Frame capture is unavailable.");
      const send = () => {
        const element = video.current;
        if (
          !element ||
          connection.readyState !== WebSocket.OPEN ||
          generation.current !== token
        )
          return;
        canvas.width = Math.min(element.videoWidth, 640);
        canvas.height = Math.round(
          (canvas.width * element.videoHeight) / element.videoWidth,
        );
        context.drawImage(element, 0, 0, canvas.width, canvas.height);
        canvas.toBlob(
          (blob) => {
            if (blob && connection.readyState === WebSocket.OPEN)
              connection.send(blob);
          },
          "image/jpeg",
          0.75,
        );
      };
      connection.onopen = () => {
        if (generation.current !== token) return;
        setState("Waiting for inference…");
        send();
      };
      connection.onmessage = ({ data }) => {
        const result = JSON.parse(data) as Frame;
        if (generation.current !== token) return;
        if (result.detections) {
          setState("Monitoring");
          setFrame(result);
          setTimeline((prior) => [...result.events, ...prior].slice(0, 30));
        }
        timer.current = window.setTimeout(send, 350);
      };
      connection.onclose = (event) => {
        if (socket.current !== connection) return;
        if (event.code === 1013 && resumeAttempts > 0) {
          stop("Inference is still releasing the paused session. Retrying…");
          const retryGeneration = generation.current;
          timer.current = window.setTimeout(() => {
            if (generation.current === retryGeneration)
              void start(resumeAttempts - 1);
          }, 1200);
          return;
        }
        stop(
          "Monitoring disconnected. Check your session and inference service.",
        );
      };
      setState("Connecting to inference…");
    } catch (error) {
      if (generation.current === token)
        stop(error instanceof Error ? error.message : "Camera unavailable.");
    }
  }

  return (
    <main className="mx-auto max-w-6xl space-y-6 px-5 py-14">
      <Link href="/" className="text-sm text-[#36D6E7]">
        VIGILON / Home
      </Link>
      <h1 className="text-4xl font-semibold">Live Monitor</h1>
      <div className="flex flex-wrap items-center gap-4">
        <select
          aria-label="Camera source"
          className="rounded bg-[#151B26] p-2"
          value={camera}
          onChange={(event) => {
            stop();
            setCamera(event.target.value);
          }}
        >
          <option value="">Browser webcam</option>
          {cameras.map(({ id, code }) => (
            <option key={id} value={id}>
              {code}
            </option>
          ))}
        </select>
        <button
          type="button"
          onClick={() => void start(state === "Paused" ? 2 : 0)}
          className="rounded-lg bg-[#36D6E7] px-4 py-2 text-[#080A0F]"
        >
          {state === "Paused"
            ? "Resume monitoring"
            : camera
              ? "Start camera"
              : "Start webcam"}
        </button>
        {state === "Monitoring" && (
          <button
            type="button"
            onClick={() => stop("Paused")}
            className="rounded-lg border border-white/20 px-4 py-2"
          >
            Pause monitoring
          </button>
        )}
        <button
          type="button"
          onClick={() => stop()}
          className="rounded-lg border border-white/20 px-4 py-2"
        >
          Stop
        </button>
        <label className="flex items-center gap-2">
          Confidence {Math.round(confidence * 100)}%
          <input
            aria-label="Confidence for next session"
            type="range"
            min="0.05"
            max="0.95"
            step="0.05"
            value={confidence}
            onChange={(event) => setConfidence(Number(event.target.value))}
          />
        </label>
      </div>
      <p role="status">
        {state}
        {frame ? ` · ${Math.round(frame.latency_ms)} ms` : ""}
      </p>
      <div className="relative w-fit max-w-full overflow-hidden rounded-xl border border-white/10">
        <video
          ref={video}
          muted
          playsInline
          className="block max-h-[65vh] max-w-full"
        />
        {frame && !frame.jpeg && (
          <svg
            className="pointer-events-none absolute inset-0 size-full"
            viewBox={`0 0 ${frame.width} ${frame.height}`}
            aria-label="Detection overlays"
          >
            {frame.detections.map(
              ({ label, confidence, box, track_id }, index) => (
                <g key={track_id ?? index} fill="#36D6E7">
                  <rect
                    x={box[0]}
                    y={box[1]}
                    width={box[2] - box[0]}
                    height={box[3] - box[1]}
                    fill="none"
                    stroke="#36D6E7"
                    strokeWidth="2"
                  />
                  <text
                    x={box[0]}
                    y={Math.max(15, box[1] - 4)}
                    fontSize="14"
                    stroke="#080A0F"
                    strokeWidth="0.7"
                  >
                    {label} {confidence.toFixed(2)} {track_id}
                  </text>
                </g>
              ),
            )}
          </svg>
        )}
      </div>
      {frame?.jpeg && (
        <div
          role="img"
          aria-label="Annotated registered camera frame"
          className="aspect-video w-full rounded-xl bg-contain bg-center bg-no-repeat"
          style={{
            backgroundImage: `url("data:image/jpeg;base64,${frame.jpeg}")`,
          }}
        />
      )}
      <h2 className="text-xl">Detection timeline</h2>
      {timeline.length ? (
        <ul>
          {timeline.map((event, index) => (
            <li key={index}>
              {event.timestamp_seconds.toFixed(1)} s · {event.type}
            </li>
          ))}
        </ul>
      ) : (
        <p className="text-white/65">No persistent candidates observed.</p>
      )}
    </main>
  );
}
