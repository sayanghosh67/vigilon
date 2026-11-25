import React from "react";
import Link from "next/link";

export function Footer() {
  return (
    <footer className="border-t border-white/8 bg-[#080A0F] text-[#F5F5F7]/70">
      <div className="mx-auto max-w-7xl px-6 py-16 lg:px-8">
        <div className="grid gap-10 md:grid-cols-4">
          <div className="md:col-span-2">
            <div className="flex items-center gap-3 text-sm font-semibold tracking-[0.18em] text-[#F5F5F7]">
              <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/15 bg-[#151B26] text-xs font-bold text-[#36D6E7]">
                V
              </span>
              <span>VIGILON</span>
            </div>
            <p className="mt-4 max-w-md text-sm leading-relaxed text-[#F5F5F7]/55">
              An AI-assisted surveillance, anomaly verification, and
              location-aware emergency notification platform. Detect. Verify.
              Protect.
            </p>
            <p className="mt-4 text-xs text-[#F5F5F7]/40">
              Phase 1 Public Interface · Product visualizations on this page are
              illustrative until backend AI inference is connected.
            </p>
          </div>

          <div>
            <h3 className="text-xs font-semibold tracking-widest text-[#F5F5F7] uppercase">
              Platform
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link href="/#intelligence" className="hover:text-[#36D6E7]">
                  AI Detection
                </Link>
              </li>
              <li>
                <Link href="/#safety" className="hover:text-[#36D6E7]">
                  Fire &amp; Road Safety
                </Link>
              </li>
              <li>
                <Link href="/#twin" className="hover:text-[#36D6E7]">
                  3D Building Twin
                </Link>
              </li>
              <li>
                <Link href="/#architecture" className="hover:text-[#36D6E7]">
                  System Architecture
                </Link>
              </li>
            </ul>
          </div>

          <div>
            <h3 className="text-xs font-semibold tracking-widest text-[#F5F5F7] uppercase">
              Access
            </h3>
            <ul className="mt-4 space-y-2.5 text-sm">
              <li>
                <Link href="/login" className="hover:text-[#36D6E7]">
                  Portal Log in
                </Link>
              </li>
              <li>
                <Link href="/register" className="hover:text-[#36D6E7]">
                  Create Account
                </Link>
              </li>
              <li>
                <Link href="/#portals" className="hover:text-[#36D6E7]">
                  Resident &amp; Authority
                </Link>
              </li>
              <li>
                <Link href="/#project" className="hover:text-[#36D6E7]">
                  Project &amp; Ethics
                </Link>
              </li>
            </ul>
          </div>
        </div>

        <div className="mt-12 flex flex-col items-start justify-between gap-4 border-t border-white/8 pt-8 text-xs text-[#F5F5F7]/45 sm:flex-row sm:items-center">
          <p>© {new Date().getFullYear()} VIGILON Project. Greenfield Build.</p>
          <p>No facial recognition · Human-verified emergency dispatch</p>
        </div>
      </div>
    </footer>
  );
}
