import { notFound } from "next/navigation";
import { ResearchPage } from "@/features/research/research-page";

export const metadata = { title: "Research" };

export default async function Page({ params }: { params: Promise<{ sessionId: string }> }) {
  const { sessionId } = await params;
  if (!/^[0-9a-f]{32}$/.test(sessionId)) notFound();
  return <ResearchPage key={sessionId} sessionId={sessionId} />;
}
