import { getDashboardOverview } from "@/lib/api/dashboard";
import { OverviewPage } from "@/features/overview/overview-page";

export default async function Page() {
  const overview = await getDashboardOverview();
  return <OverviewPage overview={overview} />;
}
