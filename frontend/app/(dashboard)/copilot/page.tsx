import { CopilotWorkspacePage } from "@/features/copilot/copilot-workspace-page";
import { getCopilotSessionMessages, getCopilotSessions } from "@/lib/api/copilot";

export default async function CopilotPage({
  searchParams
}: {
  searchParams?: {
    session_id?: string;
  };
}) {
  const sessionsResponse = await getCopilotSessions();
  const selectedSession =
    sessionsResponse.items.find((session) => session.id === searchParams?.session_id) ?? sessionsResponse.items[0] ?? null;
  const sessionMessages = selectedSession ? await getCopilotSessionMessages(selectedSession.id) : null;

  return (
    <CopilotWorkspacePage
      sessions={sessionsResponse.items}
      selectedSessionId={selectedSession?.id ?? null}
      messages={sessionMessages?.messages ?? []}
      actions={sessionMessages?.actions ?? []}
    />
  );
}
