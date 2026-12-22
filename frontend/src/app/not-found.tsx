import Link from "next/link";

export default function NotFound() {
  return <div className="mx-auto max-w-xl p-10">
    <h1 className="text-2xl font-semibold">Conversation unavailable</h1>
    <p className="mt-2 text-sm text-muted-foreground">Check the conversation address or open an existing conversation from the sidebar.</p>
    <Link href="/" className="mt-5 inline-block text-sm text-accent-text underline">Go to overview</Link>
  </div>;
}
