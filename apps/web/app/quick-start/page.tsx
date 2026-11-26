import type { Metadata } from "next";
import Link from "next/link";
import { Camera, LayoutDashboard, Upload } from "lucide-react";
import { Navbar } from "@/components/layout/Navbar";

export const metadata: Metadata = { title: "Quick Start | VIGILON" };

const guides = [
  {
    id: "webcam",
    title: "Try my webcam",
    icon: Camera,
    steps: [
      "Sign in, or create a free VIGILON account.",
      "Open Live Monitor, choose Browser webcam, and select Start webcam. Allow camera access when your browser asks.",
      "Stand in view to try person detection. Select Stop when you’re done.",
    ],
    href: "/live-monitor",
    action: "Open Live Monitor",
  },
  {
    id: "media",
    title: "Analyze a file",
    icon: Upload,
    steps: [
      "Sign in with an administrator, manager, or operator account.",
      "Open Video Investigation and choose an image or a short video you have permission to use.",
      "Select Process media. Review the annotated output and download it when it’s ready.",
    ],
    href: "/video-investigation",
    action: "Open Video Investigation",
  },
  {
    id: "workspace",
    title: "Find my workspace",
    icon: LayoutDashboard,
    steps: [
      "Open Your account to see your role and update your contact details.",
      "As a resident, request property membership or open Notification Centre to see alerts available to you.",
      "If you manage a property or operate cameras, open Command Centre to find the views available to your role.",
    ],
    href: "/account",
    action: "Open Your account",
  },
] as const;

const actionClass =
  "inline-flex rounded-lg bg-[#36D6E7] px-4 py-2 font-semibold text-[#080A0F] hover:bg-cyan-200 focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-cyan-300";

export default function QuickStart() {
  return (
    <>
      <Navbar />
      <main className="mx-auto max-w-5xl px-5 pt-28 pb-16 sm:px-8">
        <h1 className="text-4xl font-semibold tracking-tight sm:text-5xl">
          Quick Start
        </h1>
        <p className="mt-4 max-w-xl text-white/75">
          New to VIGILON? Pick one thing to try. You can read this guide before
          creating an account.
        </p>
        <div className="mt-5 flex flex-wrap items-center gap-4">
          <Link href="/register" className={actionClass}>
            Create an account
          </Link>
          <Link href="/login" className="p-2 text-cyan-200 underline">
            Sign in
          </Link>
        </div>
        <nav
          aria-label="Quick Start topics"
          className="mt-8 flex flex-wrap gap-3"
        >
          {guides.map(({ id, title, icon: Icon }) => (
            <a
              key={id}
              href={`#${id}`}
              className="inline-flex items-center gap-2 rounded-lg border border-white/20 p-3 hover:bg-white/10"
            >
              <Icon size={18} aria-hidden="true" />
              {title}
            </a>
          ))}
        </nav>
        <div className="mt-5 grid gap-4 lg:grid-cols-3">
          {guides.map(({ id, title, steps, href, action }) => (
            <section
              key={id}
              id={id}
              aria-labelledby={`${id}-title`}
              className="glass-panel flex scroll-mt-24 flex-col rounded-2xl p-5"
            >
              <h2 id={`${id}-title`} className="text-xl font-semibold">
                {title}
              </h2>
              <ol className="mt-3 mb-5 list-decimal space-y-3 pl-5 text-sm leading-relaxed text-white/80">
                {steps.map((step) => (
                  <li key={step}>{step}</li>
                ))}
              </ol>
              <Link href={href} className={`mt-auto self-start ${actionClass}`}>
                {action}
              </Link>
            </section>
          ))}
        </div>
        <section aria-labelledby="help-title" className="mt-10 space-y-3">
          <h2 id="help-title" className="text-2xl font-semibold">
            Troubleshooting
          </h2>
          <details className="rounded-xl border border-white/15 p-4">
            <summary className="cursor-pointer font-medium">
              My camera won’t start
            </summary>
            <p className="mt-2 text-white/75">
              Open your browser’s site permissions, allow camera access, and try
              again. If it connects and then disconnects, check the inference
              service in{" "}
              <Link className="text-cyan-200 underline" href="/system-health">
                System Health
              </Link>
              .
            </p>
          </details>
          <details className="rounded-xl border border-white/15 p-4">
            <summary className="cursor-pointer font-medium">
              What does a detection score mean?
            </summary>
            <p className="mt-2 text-white/75">
              The score shows how strongly the model identified something in a
              frame. Models can miss things or flag ordinary scenes. An incident
              candidate needs human review.
            </p>
          </details>
        </section>
      </main>
    </>
  );
}
