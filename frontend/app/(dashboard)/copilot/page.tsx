import { CopilotWorkspacePage } from "@/features/copilot/copilot-workspace-page";
import { getCopilotSessionMessages, getCopilotSessions } from "@/lib/api/copilot";

export default async function CopilotPage() {
  const sessionsResponse = await getCopilotSessions();
  const selectedSession = sessionsResponse.items[0] ?? null;
  const sessionMessages = selectedSession ? await getCopilotSessionMessages(selectedSession.id) : null;

  return (
    <CopilotWorkspacePage
      sessions={sessionsResponse.items}
      messages={sessionMessages?.messages ?? []}
      actions={sessionMessages?.actions ?? []}
    />
  );
}
