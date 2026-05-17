import { WorkbenchShell } from "@/components/layout/workbench-shell";
import { isDemoModeEnabled } from "@/lib/server-demo-mode";

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  return <WorkbenchShell demoModeEnabled={isDemoModeEnabled()}>{children}</WorkbenchShell>;
}
