import { AlertsPage } from "@/features/alerts/alerts-page";
import { getAlertRules, getAlerts, getReports } from "@/lib/api/alerts";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default async function Page() {
  const demoModeEnabled = isDemoModeEnabled();
  const [alerts, rules, reports] = await Promise.all([
    getAlerts({ includeDemo: demoModeEnabled }),
    getAlertRules({ includeDemo: demoModeEnabled }),
    getReports({ includeDemo: demoModeEnabled })
  ]);

  return <AlertsPage alerts={alerts.items} rules={rules.items} reports={reports.items} />;
}
