import { getDashboardOverview } from "@/lib/api/dashboard";
import { OverviewPage } from "@/features/overview/overview-page";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default async function Page() {
  const demoModeEnabled = isDemoModeEnabled();
  const overview = await getDashboardOverview({ includeDemo: demoModeEnabled });
  return <OverviewPage overview={overview} demoModeEnabled={demoModeEnabled} />;
}
