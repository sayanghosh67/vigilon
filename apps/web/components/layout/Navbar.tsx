"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";
import { Button } from "@/components/ui/button";

const NAV_LINKS = [
  { href: "/quick-start", label: "Quick Start" },
  { href: "/#intelligence", label: "Intelligence" },
  { href: "/#safety", label: "Safety" },
  { href: "/#architecture", label: "Architecture" },
  { href: "/#twin", label: "Digital Twin" },
  { href: "/#portals", label: "Portals" },
  { href: "/command-centre", label: "Command Centre" },
];

export function Navbar({ apiStatus }: { apiStatus?: string }) {
  const [open, setOpen] = useState(false);

  return (
    <header className="glass-nav fixed inset-x-0 top-0 z-50">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-6 lg:px-8">
        <Link
          href="/"
          className="flex items-center gap-3 text-sm font-semibold tracking-[0.18em] text-[#F5F5F7]"
        >
          <span className="flex h-8 w-8 items-center justify-center rounded-lg border border-white/15 bg-[#151B26] text-xs font-bold text-[#36D6E7]">
            V
          </span>
          <span>VIGILON</span>
        </Link>

        <nav className="hidden items-center gap-7 lg:flex" aria-label="Primary">
          {NAV_LINKS.map((link) => (
            <Link
              key={link.href}
              href={link.href}
              className="text-xs font-medium tracking-wide text-[#F5F5F7]/70 transition-colors hover:text-[#F5F5F7]"
            >
              {link.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center gap-3 lg:flex">
          {apiStatus && (
            <span
              className="flex items-center gap-2 rounded-full border border-white/10 bg-[#151B26]/80 px-3 py-1 text-[11px] text-[#F5F5F7]/70"
              title="Live FastAPI readiness check"
            >
              <span
                className={`h-1.5 w-1.5 rounded-full ${
                  apiStatus === "Ready" ? "bg-[#34D399]" : "bg-[#FF453A]"
                }`}
              />
              API: {apiStatus}
            </span>
          )}
          <Link href="/login">
            <Button variant="ghost" size="sm">
              Log in
            </Button>
          </Link>
          <Link href="/register">
            <Button variant="cyan" size="sm">
              Register
            </Button>
          </Link>
        </div>

        <button
          type="button"
          className="rounded-lg p-2 text-[#F5F5F7]/80 hover:bg-white/10 lg:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-label={open ? "Close menu" : "Open menu"}
          aria-expanded={open}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>

      {open && (
        <div className="border-t border-white/10 bg-[#080A0F]/95 px-6 py-5 backdrop-blur-2xl lg:hidden">
          <div className="flex flex-col gap-4">
            {NAV_LINKS.map((link) => (
              <Link
                key={link.href}
                href={link.href}
                onClick={() => setOpen(false)}
                className="text-sm font-medium text-[#F5F5F7]/80 hover:text-[#F5F5F7]"
              >
                {link.label}
              </Link>
            ))}
            <div className="mt-2 flex gap-3 border-t border-white/10 pt-4">
              <Link
                href="/login"
                className="flex-1"
                onClick={() => setOpen(false)}
              >
                <Button variant="glass" size="sm" className="w-full">
                  Log in
                </Button>
              </Link>
              <Link
                href="/register"
                className="flex-1"
                onClick={() => setOpen(false)}
              >
                <Button variant="cyan" size="sm" className="w-full">
                  Register
                </Button>
              </Link>
            </div>
          </div>
        </div>
      )}
    </header>
  );
}
