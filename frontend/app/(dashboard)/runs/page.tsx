import { RunsPage as RunsScreen } from "@/features/runs/runs-page";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export const dynamic = "force-dynamic";

export default function RunsPage({ searchParams }: { searchParams?: { run_id?: string } }) {
  return <RunsScreen searchParams={searchParams} demoModeEnabled={isDemoModeEnabled()} />;
}
