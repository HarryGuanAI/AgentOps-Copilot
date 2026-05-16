import { AlertsPage } from "@/features/alerts/alerts-page";
import { getAlertRules, getAlerts, getReports } from "@/lib/api/alerts";

export default async function Page() {
  const [alerts, rules, reports] = await Promise.all([getAlerts(), getAlertRules(), getReports()]);

  return <AlertsPage alerts={alerts.items} rules={rules.items} reports={reports.items} />;
}
