import Link from "next/link";
import type { ReactNode } from "react";

const links = [
  ["Quick Start", "/quick-start"],
  ["Command Centre", "/command-centre"],
  ["Live Monitor", "/live-monitor"],
  ["Cameras", "/camera-management"],
  ["Properties", "/property-management"],
  ["User Directory", "/user-management"],
  ["Authority Applications", "/authority-applications"],
  ["Digital Twin", "/digital-twin"],

  ["Investigation", "/video-investigation"],
  ["Incidents", "/incident-management"],
  ["Notifications", "/notification-centre"],
  ["Emergency Response", "/emergency-response"],
  ["Model Laboratory", "/model-laboratory"],
  ["System Health", "/system-health"],
  ["Analytics", "/analytics"],
  ["Audit Logs", "/audit-logs"],

  ["Account", "/account"],
];

export function Shell({
  title,
  children,
}: {
  title: string;
  children: ReactNode;
}) {
  return (
    <main className="mx-auto w-full max-w-[112rem] px-5 py-10 sm:px-10 2xl:py-16">
      <Link
        href="/"
        className="text-sm font-semibold tracking-widest text-[#36D6E7]"
      >
        VIGILON
      </Link>
      <nav
        className="mt-5 flex flex-wrap gap-x-6 gap-y-3 border-b border-white/15 pb-6 text-sm"
        aria-label="Operations"
      >
        {links.map(([label, href]) => (
          <Link
            key={href}
            href={href}
            aria-current={label === title ? "page" : undefined}
            className="text-[#F5F5F7]/80 aria-[current=page]:text-[#36D6E7] hover:text-white focus-visible:outline"
          >
            {label}
          </Link>
        ))}
      </nav>
      <h1 className="my-10 text-4xl font-semibold tracking-tight sm:text-5xl">
        {title}
      </h1>
      {children}
    </main>
  );
}

export function Issue({ message }: { message: string }) {
  return (
    <p
      role="alert"
      className="rounded-xl border border-red-400/35 px-4 py-3 text-red-200"
    >
      {message}
    </p>
  );
}
