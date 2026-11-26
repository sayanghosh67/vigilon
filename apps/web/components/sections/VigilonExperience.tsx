"use client";

import React, { useEffect, useRef, useState } from "react";
import Link from "next/link";
import dynamic from "next/dynamic";
import gsap from "gsap";
import { ScrollTrigger } from "gsap/ScrollTrigger";
import { motion } from "motion/react";
import {
  ArrowRight,
  Building2,
  Car,
  CheckCircle2,
  Cpu,
  Eye,
  Flame,
  Layers,
  Lock,
  ShieldCheck,
  Users,
  Wind,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { CinematicVideoBackdrop } from "@/components/motion/CinematicVideoBackdrop";
import {
  ILLUSTRATIVE_FLOORS,
  type FloorTelemetry,
} from "@/components/three/BuildingTwinCanvas";

gsap.registerPlugin(ScrollTrigger);

const SurveillanceCameraCanvas = dynamic(
  () =>
    import("@/components/three/SurveillanceCameraCanvas").then(
      (m) => m.SurveillanceCameraCanvas,
    ),
  { ssr: false },
);

const BuildingTwinCanvas = dynamic(
  () =>
    import("@/components/three/BuildingTwinCanvas").then(
      (m) => m.BuildingTwinCanvas,
    ),
  { ssr: false },
);

const PIPELINE_STEPS = [
  {
    step: "01",
    title: "Authorized Optical Ingest",
    detail: "WebRTC & encrypted RTSP streams or uploaded investigation media.",
    accent: "text-[#36D6E7]",
  },
  {
    step: "02",
    title: "Temporal AI Inference",
    detail:
      "Multi-frame bounding-box persistence suppresses single-frame noise.",
    accent: "text-[#34D399]",
  },
  {
    step: "03",
    title: "Human Verification Gate",
    detail: "Authorities review evidence clips before any emergency dispatch.",
    accent: "text-[#F5F5F7]",
  },
  {
    step: "04",
    title: "Location-Aware Routing",
    detail:
      "Building & floor-matched alerts reach affected residents immediately.",
    accent: "text-[#FF453A]",
  },
];

const TECH_STACK = [
  { name: "Next.js 16 + React 19", role: "App Router & SSR" },
  { name: "Three.js + R3F + Drei", role: "3D Hardware & Digital Twin" },
  { name: "GSAP + Motion + Lenis", role: "Scroll Storytelling" },
  { name: "FastAPI + SQLAlchemy", role: "Async API & RBAC Core" },
  { name: "PostgreSQL + Redis", role: "Relational State & Broker" },
  { name: "PyTorch + Ultralytics", role: "Custom Vision Models" },
  { name: "OpenCV + FFmpeg", role: "Media & Evidence Clips" },
  { name: "WebRTC + WebSockets", role: "Low-Latency Streaming" },
];

export function VigilonExperience({ apiStatus }: { apiStatus: string }) {
  const heroRef = useRef<HTMLElement>(null);
  const [scrollProgress, setScrollProgress] = useState(0);
  const [hazardMode, setHazardMode] = useState<"fire" | "smoke">("fire");
  const [selectedFloor, setSelectedFloor] = useState<number>(3);
  const [activePipeline, setActivePipeline] = useState<number>(0);

  const activeFloorData: FloorTelemetry =
    ILLUSTRATIVE_FLOORS.find((f) => f.floor === selectedFloor) ??
    ILLUSTRATIVE_FLOORS[0];

  useEffect(() => {
    const mq = window.matchMedia("(prefers-reduced-motion: reduce)");
    if (mq.matches) return;

    const ctx = gsap.context(() => {
      if (heroRef.current) {
        ScrollTrigger.create({
          trigger: heroRef.current,
          start: "top top",
          end: "bottom top",
          scrub: true,
          onUpdate: (self) => {
            setScrollProgress(self.progress);
          },
        });
      }

      gsap.utils.toArray<HTMLElement>(".reveal-section").forEach((section) => {
        gsap.fromTo(
          section,
          { opacity: 0, y: 32 },
          {
            opacity: 1,
            y: 0,
            duration: 0.85,
            ease: "power3.out",
            scrollTrigger: {
              trigger: section,
              start: "top 82%",
              once: true,
            },
          },
        );
      });
    });

    return () => ctx.revert();
  }, []);

  return (
    <div className="bg-[#080A0F] text-[#F5F5F7]">
      {/* 1. CINEMATIC HERO WITH 3D CAMERA + VIDEO BACKDROP */}
      <section
        ref={heroRef}
        className="relative flex min-h-screen items-center overflow-hidden pt-20"
      >
        <CinematicVideoBackdrop />
        <div className="hairline-grid pointer-events-none absolute inset-0 opacity-60" />

        <div className="relative z-10 mx-auto grid w-full max-w-7xl items-center gap-12 px-6 py-16 lg:grid-cols-12 lg:px-8">
          <div className="lg:col-span-6">
            <motion.div
              initial={{ opacity: 0, y: 18 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.7 }}
              className="inline-flex items-center gap-2.5 rounded-full border border-white/10 bg-[#151B26]/80 px-4 py-1.5 text-xs font-medium tracking-widest text-[#36D6E7] uppercase backdrop-blur-xl"
            >
              <span className="h-1.5 w-1.5 rounded-full bg-[#34D399]" />
              Intelligent Surveillance Platform
            </motion.div>

            <motion.h1
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.85, delay: 0.08 }}
              className="mt-6 text-5xl font-semibold tracking-tight text-[#F5F5F7] sm:text-6xl lg:text-7xl lg:leading-[1.03]"
            >
              VIGILON
              <span className="mt-2 block bg-gradient-to-r from-[#F5F5F7] via-[#F5F5F7] to-[#36D6E7] bg-clip-text text-transparent">
                Intelligence that never looks away.
              </span>
            </motion.h1>

            <motion.p
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.85, delay: 0.16 }}
              className="mt-6 max-w-xl text-base leading-relaxed text-[#F5F5F7]/65 sm:text-lg"
            >
              Detect. Verify. Protect. Unified residential fire and smoke
              awareness paired with verified road-safety incident response.
            </motion.p>

            <motion.div
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.85, delay: 0.24 }}
              className="mt-9 flex flex-wrap items-center gap-4"
            >
              <Link href="/quick-start">
                <Button variant="cyan" size="lg">
                  Get Started <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link href="/#intelligence">
                <Button variant="glass" size="lg">
                  Explore Architecture
                </Button>
              </Link>
            </motion.div>

            <div className="mt-12 flex flex-wrap items-center gap-x-8 gap-y-3 border-t border-white/10 pt-6 text-xs text-[#F5F5F7]/50">
              <span>Zero Facial Recognition</span>
              <span>Human-Verified Dispatch</span>
              <span>API: {apiStatus}</span>
            </div>
          </div>

          <div className="relative h-[420px] sm:h-[520px] lg:col-span-6 lg:h-[600px]">
            <div className="glass-panel relative h-full w-full overflow-hidden rounded-3xl">
              <div className="pointer-events-none absolute top-5 left-5 z-10 flex items-center gap-2 rounded-full border border-white/10 bg-[#080A0F]/75 px-3 py-1 text-[11px] tracking-wider text-[#F5F5F7]/75 backdrop-blur-md">
                <span className="h-1.5 w-1.5 rounded-full bg-[#36D6E7]" />
                OPTICAL UNIT · INTERACTIVE 3D
              </div>
              <div className="pointer-events-none absolute right-5 bottom-5 z-10 text-[11px] text-[#F5F5F7]/45">
                Move cursor &amp; scroll to articulate gimbal
              </div>
              <SurveillanceCameraCanvas scrollProgress={scrollProgress} />
            </div>
          </div>
        </div>
      </section>

      {/* 2. ANIMATED AI DETECTION EXPLANATION */}
      <section
        id="intelligence"
        className="reveal-section mx-auto max-w-7xl px-6 py-28 lg:px-8"
      >
        <div className="max-w-2xl">
          <p className="text-xs font-semibold tracking-[0.2em] text-[#36D6E7] uppercase">
            Temporal Vision Engine
          </p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight sm:text-5xl">
            Multi-frame certainty, not single-frame guesses.
          </h2>
          <p className="mt-5 text-base leading-relaxed text-[#F5F5F7]/65">
            VIGILON evaluates bounding-box persistence across consecutive frames
            before raising an incident candidate—filtering transient glare,
            shadows, and compression artifacts.
          </p>
        </div>

        <div className="glass-panel mt-12 grid gap-8 rounded-3xl p-6 sm:p-10 lg:grid-cols-12">
          <div className="relative flex min-h-[280px] items-center justify-center overflow-hidden rounded-2xl border border-white/10 bg-[#080A0F] p-6 lg:col-span-7">
            <div className="hairline-grid absolute inset-0 opacity-70" />
            <div className="relative z-10 w-full max-w-md space-y-4">
              <div className="flex items-center justify-between text-[11px] tracking-wider text-[#F5F5F7]/50 uppercase">
                <span>Illustrative Preview · Phase 1</span>
                <span className="text-[#34D399]">Temporal Window: 12f</span>
              </div>
              <div className="relative h-44 rounded-xl border border-white/10 bg-[#151B26]/70 p-4">
                <motion.div
                  animate={{ x: [0, 14, 0], y: [0, -6, 0] }}
                  transition={{
                    duration: 4,
                    repeat: Infinity,
                    ease: "easeInOut",
                  }}
                  className="absolute top-6 left-8 h-24 w-32 rounded-lg border-2 border-[#36D6E7] bg-[#36D6E7]/10"
                >
                  <span className=" -top-5 left-0 absolute rounded bg-[#36D6E7] px-1.5 py-0.5 text-[10px] font-semibold text-[#080A0F]">
                    PERSON · ZONE A
                  </span>
                </motion.div>
                <motion.div
                  animate={{ opacity: [0.45, 0.95, 0.45] }}
                  transition={{
                    duration: 2.8,
                    repeat: Infinity,
                    ease: "easeInOut",
                  }}
                  className="absolute right-8 bottom-6 h-16 w-28 rounded-lg border-2 border-[#FF453A] bg-[#FF453A]/10"
                >
                  <span className="-top-5 left-0 absolute rounded bg-[#FF453A] px-1.5 py-0.5 text-[10px] font-semibold text-white">
                    THERMAL CANDIDATE
                  </span>
                </motion.div>
              </div>
              <p className="text-xs text-[#F5F5F7]/50">
                Real bounding-box telemetry activates once custom PyTorch /
                Ultralytics weights are trained and registered in Phase 5–6.
              </p>
            </div>
          </div>

          <div className="flex flex-col justify-center space-y-6 lg:col-span-5">
            <div className="flex items-start gap-4">
              <Eye className="mt-1 h-5 w-5 shrink-0 text-[#36D6E7]" />
              <div>
                <h3 className="text-base font-medium">
                  Real-Time Bounding Boxes
                </h3>
                <p className="mt-1 text-sm text-[#F5F5F7]/60">
                  Class-level detection for fire, smoke, persons, and vehicles
                  streamed over WebSockets.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-4">
              <Layers className="mt-1 h-5 w-5 shrink-0 text-[#34D399]" />
              <div>
                <h3 className="text-base font-medium">
                  Restricted-Zone Polygons
                </h3>
                <p className="mt-1 text-sm text-[#F5F5F7]/60">
                  Authorized boundary monitoring triggers alerts only when
                  tracked objects enter defined zones.
                </p>
              </div>
            </div>
            <div className="flex items-start gap-4">
              <Lock className="mt-1 h-5 w-5 shrink-0 text-[#F5F5F7]/80" />
              <div>
                <h3 className="text-base font-medium">
                  Privacy by Architecture
                </h3>
                <p className="mt-1 text-sm text-[#F5F5F7]/60">
                  Strictly no facial recognition, biometric templates, or
                  criminal-intent profiling.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 3. INTERACTIVE FIRE & SMOKE + ROAD SAFETY SHOWCASE */}
      <section
        id="safety"
        className="reveal-section mx-auto max-w-7xl px-6 py-24 lg:px-8"
      >
        <div className="grid gap-8 lg:grid-cols-2">
          {/* Fire & Smoke Interactive Showcase */}
          <div className="glass-panel flex flex-col justify-between rounded-3xl p-8">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold tracking-[0.18em] text-[#FF453A] uppercase">
                  Residential Safety
                </span>
                <div className="inline-flex rounded-full border border-white/10 bg-[#080A0F] p-1">
                  <button
                    type="button"
                    onClick={() => setHazardMode("fire")}
                    className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium transition ${
                      hazardMode === "fire"
                        ? "bg-[#FF453A] text-white"
                        : "text-[#F5F5F7]/60 hover:text-white"
                    }`}
                  >
                    <Flame className="h-3.5 w-3.5" /> Fire
                  </button>
                  <button
                    type="button"
                    onClick={() => setHazardMode("smoke")}
                    className={`flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium transition ${
                      hazardMode === "smoke"
                        ? "bg-[#36D6E7] text-[#080A0F]"
                        : "text-[#F5F5F7]/60 hover:text-white"
                    }`}
                  >
                    <Wind className="h-3.5 w-3.5" /> Smoke
                  </button>
                </div>
              </div>

              <h3 className="mt-5 text-2xl font-semibold">
                {hazardMode === "fire"
                  ? "Early Flame Signature Detection"
                  : "Pre-Ignition Smoke Plume Tracking"}
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-[#F5F5F7]/65">
                {hazardMode === "fire"
                  ? "Detects high-intensity flame regions in residential corridors, basements, and lobbies, routing alerts to matching building floors."
                  : "Identifies dispersing smoke plumes before open flames spread, giving residents and building authorities critical lead time."}
              </p>
            </div>

            <div className="mt-8 rounded-2xl border border-white/10 bg-[#080A0F] p-5">
              <div className="flex items-center justify-between text-xs text-[#F5F5F7]/50">
                <span>Illustrative Routing Preview</span>
                <span
                  className={
                    hazardMode === "fire" ? "text-[#FF453A]" : "text-[#36D6E7]"
                  }
                >
                  {hazardMode === "fire" ? "RESIDENTIAL FIRE" : "EARLY SMOKE"}
                </span>
              </div>
              <p className="mt-3 text-sm text-[#F5F5F7]/85">
                Target: Building residents on affected floor + Verified
                Authority Console.
              </p>
            </div>
          </div>

          {/* Road Safety Candidate Showcase */}
          <div className="glass-panel flex flex-col justify-between rounded-3xl p-8">
            <div>
              <div className="flex items-center justify-between">
                <span className="text-xs font-semibold tracking-[0.18em] text-[#36D6E7] uppercase">
                  Road &amp; Highway Safety
                </span>
                <Car className="h-5 w-5 text-[#36D6E7]" />
              </div>

              <h3 className="mt-5 text-2xl font-semibold">
                Accident Candidate Review Pipeline
              </h3>
              <p className="mt-3 text-sm leading-relaxed text-[#F5F5F7]/65">
                Roadway anomalies are flagged strictly as{" "}
                <strong className="font-medium text-[#F5F5F7]">
                  candidates
                </strong>{" "}
                and routed exclusively to verified authorities—never broadcast
                to residential users or dispatched without human confirmation.
              </p>
            </div>

            <div className="mt-8 rounded-2xl border border-white/10 bg-[#080A0F] p-5">
              <div className="flex items-center justify-between text-xs text-[#F5F5F7]/50">
                <span>Mandatory Verification Gate</span>
                <span className="text-[#34D399]">Human Sign-Off Required</span>
              </div>
              <div className="mt-3 flex items-center gap-3 text-sm text-[#F5F5F7]/85">
                <ShieldCheck className="h-4 w-4 shrink-0 text-[#34D399]" />
                <span>
                  Candidate Flag → Evidence Clip → Authority Confirm → Dispatch
                  Log
                </span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* 4. ANIMATED SURVEILLANCE ARCHITECTURE */}
      <section
        id="architecture"
        className="reveal-section mx-auto max-w-7xl px-6 py-24 lg:px-8"
      >
        <div className="max-w-2xl">
          <p className="text-xs font-semibold tracking-[0.2em] text-[#34D399] uppercase">
            End-to-End Architecture
          </p>
          <h2 className="mt-3 text-3xl font-semibold tracking-tight sm:text-4xl">
            From optical sensor to verified response.
          </h2>
        </div>

        <div className="mt-12 grid gap-4 md:grid-cols-4">
          {PIPELINE_STEPS.map((item, idx) => {
            const isActive = activePipeline === idx;
            return (
              <button
                key={item.step}
                type="button"
                onClick={() => setActivePipeline(idx)}
                className={`glass-panel rounded-2xl p-6 text-left transition-all cursor-pointer ${
                  isActive
                    ? "border-[#36D6E7]/50 bg-[#151B26]/90"
                    : "hover:border-white/20"
                }`}
              >
                <span className={`font-mono text-xs font-bold ${item.accent}`}>
                  {item.step}
                </span>
                <h3 className="mt-3 text-base font-semibold text-[#F5F5F7]">
                  {item.title}
                </h3>
                <p className="mt-2 text-xs leading-relaxed text-[#F5F5F7]/60">
                  {item.detail}
                </p>
              </button>
            );
          })}
        </div>
      </section>

      {/* 5. INTERACTIVE 3D APARTMENT-BUILDING DIGITAL TWIN */}
      <section
        id="twin"
        className="reveal-section mx-auto max-w-7xl px-6 py-24 lg:px-8"
      >
        <div className="glass-panel grid items-center gap-10 rounded-3xl p-6 sm:p-10 lg:grid-cols-12">
          <div className="lg:col-span-5">
            <p className="text-xs font-semibold tracking-[0.2em] text-[#36D6E7] uppercase">
              3D Digital Twin
            </p>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight">
              Floor-accurate spatial awareness.
            </h2>
            <p className="mt-4 text-sm leading-relaxed text-[#F5F5F7]/65">
              Select a floor in the 3D tower or list below to inspect
              illustrative camera placement and zone coverage.
            </p>

            <div className="mt-6 space-y-2">
              {ILLUSTRATIVE_FLOORS.map((f) => (
                <button
                  key={f.floor}
                  type="button"
                  onClick={() => setSelectedFloor(f.floor)}
                  className={`flex w-full items-center justify-between rounded-xl border px-4 py-3 text-left text-xs transition cursor-pointer ${
                    selectedFloor === f.floor
                      ? "border-[#36D6E7]/60 bg-[#36D6E7]/10 text-[#F5F5F7]"
                      : "border-white/8 bg-[#080A0F]/60 text-[#F5F5F7]/65 hover:border-white/20"
                  }`}
                >
                  <span className="font-medium">{f.label}</span>
                  <span className="text-[#36D6E7]">{f.cameras} cams</span>
                </button>
              ))}
            </div>

            <div className="mt-5 rounded-xl border border-white/10 bg-[#080A0F] p-4 text-xs">
              <div className="flex justify-between text-[#F5F5F7]/50">
                <span>Selected Zone (Illustrative)</span>
                <span className="text-[#34D399]">{activeFloorData.status}</span>
              </div>
              <p className="mt-1.5 font-medium text-[#F5F5F7]">
                {activeFloorData.zone}
              </p>
            </div>
          </div>

          <div className="h-[380px] rounded-2xl border border-white/10 bg-[#080A0F] sm:h-[460px] lg:col-span-7">
            <BuildingTwinCanvas
              selectedFloor={selectedFloor}
              onSelectFloor={setSelectedFloor}
            />
          </div>
        </div>
      </section>

      {/* 6. RESIDENT & AUTHORITY PORTAL INTRODUCTIONS */}
      <section
        id="portals"
        className="reveal-section mx-auto max-w-7xl px-6 py-24 lg:px-8"
      >
        <div className="grid gap-8 md:grid-cols-2">
          <div className="glass-panel rounded-3xl p-8">
            <Building2 className="h-6 w-6 text-[#34D399]" />
            <h3 className="mt-5 text-2xl font-semibold">Resident Portal</h3>
            <p className="mt-3 text-sm leading-relaxed text-[#F5F5F7]/65">
              Register your apartment building, floor, and unit—or independent
              house—to receive verified fire and smoke alerts matched directly
              to your property.
            </p>
            <div className="mt-6">
              <Link href="/register?role=resident">
                <Button variant="glass" size="sm">
                  Register as Resident
                </Button>
              </Link>
            </div>
          </div>

          <div className="glass-panel rounded-3xl p-8">
            <ShieldCheck className="h-6 w-6 text-[#36D6E7]" />
            <h3 className="mt-5 text-2xl font-semibold">
              Authority &amp; Admin Console
            </h3>
            <p className="mt-3 text-sm leading-relaxed text-[#F5F5F7]/65">
              Manage encrypted camera registries, review AI incident candidates,
              inspect evidence playback, and coordinate verified emergency
              responses.
            </p>
            <div className="mt-6">
              <Link href="/register?role=authority">
                <Button variant="glass" size="sm">
                  Request Authority Access
                </Button>
              </Link>
            </div>
          </div>
        </div>
      </section>

      {/* 7. TECHNOLOGY STACK & PROJECT INFO */}
      <section
        id="project"
        className="reveal-section mx-auto max-w-7xl px-6 py-24 lg:px-8"
      >
        <div className="grid gap-12 lg:grid-cols-12">
          <div className="lg:col-span-7">
            <div className="flex items-center gap-2 text-xs font-semibold tracking-[0.2em] text-[#36D6E7] uppercase">
              <Cpu className="h-4 w-4" /> Technology Stack
            </div>
            <h2 className="mt-3 text-3xl font-semibold tracking-tight">
              Built for real-time reliability.
            </h2>
            <div className="mt-8 grid gap-3 sm:grid-cols-2">
              {TECH_STACK.map((tech) => (
                <div
                  key={tech.name}
                  className="rounded-2xl border border-white/8 bg-[#151B26]/50 px-5 py-4"
                >
                  <p className="text-sm font-medium text-[#F5F5F7]">
                    {tech.name}
                  </p>
                  <p className="mt-1 text-xs text-[#F5F5F7]/55">{tech.role}</p>
                </div>
              ))}
            </div>
          </div>

          <div className="glass-panel rounded-3xl p-8 lg:col-span-5">
            <div className="flex items-center gap-2 text-xs font-semibold tracking-[0.2em] text-[#34D399] uppercase">
              <Users className="h-4 w-4" /> Project &amp; Engineering Team
            </div>
            <h3 className="mt-3 text-2xl font-semibold">
              Transparent, Safety-First AI
            </h3>
            <p className="mt-4 text-sm leading-relaxed text-[#F5F5F7]/65">
              VIGILON is being engineered as a multi-phase academic &amp;
              production-grade surveillance prototype. Every detection model is
              trained from scratch on licensed datasets using Kaggle GPU
              resources, with zero fabricated metrics.
            </p>
            <ul className="mt-6 space-y-2.5 text-xs text-[#F5F5F7]/75">
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399]" />
                No facial recognition or identity profiling
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399]" />
                Human verification required prior to dispatch
              </li>
              <li className="flex items-center gap-2">
                <CheckCircle2 className="h-4 w-4 text-[#34D399]" />
                Encrypted camera credentials &amp; immutable audit logs
              </li>
            </ul>
          </div>
        </div>
      </section>
    </div>
  );
}
