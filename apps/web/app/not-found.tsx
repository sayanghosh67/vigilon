import Link from "next/link";

export default function NotFound() {
  return (
    <main className="mx-auto flex min-h-screen max-w-2xl flex-col items-start justify-center gap-4 px-6 py-16">
      <h1 className="text-3xl font-semibold">Page not found</h1>
      <p className="text-white/70">
        This VIGILON page may have moved or the address may be incorrect.
      </p>
      <Link
        href="/"
        className="rounded-lg bg-[#36D6E7] px-4 py-2 font-medium text-[#080A0F]"
      >
        Return to VIGILON home
      </Link>
    </main>
  );
}
