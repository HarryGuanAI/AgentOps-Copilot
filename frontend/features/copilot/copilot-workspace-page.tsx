import { Bot, CheckCircle2, FileText, History, Library, MessageSquareText, ShieldAlert, Sparkles } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";

import type { CopilotActionSummary, CopilotMessageSummary, CopilotSessionSummary } from "@/lib/types/copilot";
import { actionTypeLabel, evidenceTypeLabel, statusLabel } from "@/lib/ui-labels";

const prompts = [
  "解释这次运行为什么高风险",
  "哪些结论没有证据支持",
  "生成 Markdown 评测报告",
  "总结最近告警的处理优先级"
];

export function CopilotWorkspacePage({
  sessions,
  selectedSessionId,
  messages,
  actions
}: {
  sessions: CopilotSessionSummary[];
  selectedSessionId: string | null;
  messages: CopilotMessageSummary[];
  actions: CopilotActionSummary[];
}) {
  const selectedSession = sessions.find((session) => session.id === selectedSessionId) ?? sessions[0] ?? null;
  const evidenceRefs = messages.flatMap((message) => message.evidence_refs ?? []);

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">诊断助手工作区</h1>
          <p className="mt-2 text-sm text-muted">跨运行、评测、告警和报告汇总上下文，查看证据引用和待确认动作。</p>
        </div>
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这里说明诊断助手工作区当前汇总的会话、证据和待确认动作状态。"
        >
          <p className="text-xs text-muted">当前页面状态</p>
          <p className="mt-1 text-sm font-semibold">诊断助手工作区</p>
        </div>
      </header>

      <div className="grid grid-cols-[260px_minmax(0,1fr)_300px] gap-5">
        <aside className="space-y-4">
          <PanelTitle icon={<History className="h-4 w-4" />} title="历史会话" />
          <p className="text-xs leading-5 text-muted">会话是历史诊断会话，点击任意会话可以切换中间对话内容。</p>
          <div
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="会话列表保存诊断助手围绕运行、评测或告警产生的连续对话。"
          >
            {sessions.length ? (
              sessions.map((session) => (
                <Link
                  key={session.id}
                  href={`/copilot?session_id=${session.id}`}
                  data-role="copilot-session-link"
                  className={`block border-b border-line p-3 transition hover:bg-blue-50 last:border-b-0 ${
                    session.id === selectedSession?.id ? "bg-blue-50" : ""
                  }`}
                >
                  <div className="flex items-start justify-between gap-2">
                    <h2 className="min-w-0 truncate text-sm font-semibold" title={session.title}>
                      {session.title}
                    </h2>
                    <Badge>{session.pending_action_count} 个动作</Badge>
                  </div>
                  <p className="mt-2 line-clamp-2 text-xs text-muted">{session.last_message_preview ?? "暂无消息"}</p>
                </Link>
              ))
            ) : (
              <p className="p-4 text-sm text-muted">暂无会话。可先在运行追踪页面诊断一条高风险运行。</p>
            )}
          </div>

          <PanelTitle icon={<Library className="h-4 w-4" />} title="提示词库" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-3 shadow-soft"
            data-hint="提示词库提供常见诊断问题入口，帮助快速追问风险原因、证据缺口和下一步动作。"
          >
            <p className="mb-3 text-xs leading-5 text-muted">提示词库是可复用的问题模板，用于快速发起常见诊断追问。</p>
            <div className="grid gap-2">
              {prompts.map((prompt) => (
                <button
                  key={prompt}
                  type="button"
                  className="rounded border border-line bg-slate-50 px-3 py-2 text-left text-xs font-medium"
                >
                  {prompt}
                </button>
              ))}
            </div>
          </div>
        </aside>

        <main className="min-w-0 space-y-4">
          <PanelTitle icon={<MessageSquareText className="h-4 w-4" />} title="对话区" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="对话区展示你与诊断助手的连续沟通内容，回答会基于系统内运行、评测、告警和报告数据。"
          >
            {selectedSession ? (
              <div>
                <div className="flex items-start justify-between gap-3 border-b border-line pb-3">
                  <div>
                    <h2 className="text-sm font-semibold">{selectedSession.title}</h2>
                    <p className="mt-1 text-xs text-muted">当前范围：{scopeLabel(selectedSession.scope)}</p>
                  </div>
                  <Badge>{selectedSession.message_count} 条消息</Badge>
                </div>
                <div data-role="copilot-message-scroll" className="mt-4 max-h-[560px] space-y-3 overflow-y-auto pr-2">
                  {messages.map((message) => (
                    <article key={message.id} className="rounded-lg border border-line bg-slate-50 p-3">
                      <div className="flex items-center gap-2 text-xs text-muted">
                        {message.role === "assistant" ? <Bot className="h-4 w-4" /> : <Sparkles className="h-4 w-4" />}
                        <span>{message.role === "assistant" ? "诊断助手" : "用户"}</span>
                      </div>
                      <p className="mt-2 whitespace-pre-wrap text-sm leading-6">{message.content}</p>
                    </article>
                  ))}
                </div>
              </div>
            ) : (
              <EmptyState />
            )}
          </div>
        </main>

        <aside className="space-y-4">
          <PanelTitle icon={<ShieldAlert className="h-4 w-4" />} title="证据与动作" />
          <p className="text-xs leading-5 text-muted">证据与动作记录助手引用的依据和需要人工确认的操作。</p>
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="证据引用展示诊断回答所依据的运行证据、评测结论或告警上下文。"
          >
            <h2 className="text-sm font-semibold">证据引用</h2>
            <div className="mt-3 space-y-2">
              {evidenceRefs.length ? (
                evidenceRefs.map((item, index) => <EvidenceItem key={index} item={item} />)
              ) : (
                <p className="text-xs text-muted">暂无证据引用。</p>
              )}
            </div>
          </div>

          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="待确认动作展示助手建议但需要人工确认的治理操作。"
          >
            <h2 className="text-sm font-semibold">待确认动作</h2>
            <div className="mt-3 space-y-2">
              {actions.length ? (
                actions.map((action) => (
                  <article key={action.id} className="rounded border border-line bg-slate-50 p-3">
                    <div className="flex items-center justify-between gap-2">
                      <p className="text-xs font-semibold">{action.summary}</p>
                      <Badge>{statusLabel(action.status)}</Badge>
                    </div>
                    <p className="mt-2 text-xs text-muted">{actionTypeLabel(action.action_type)}</p>
                  </article>
                ))
              ) : (
                <p className="text-xs text-muted">暂无待确认动作。</p>
              )}
            </div>
          </div>

          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="安全边界说明诊断助手只提供建议和待确认动作，不会自动改配置或关闭告警。"
          >
            <div className="flex items-center gap-2 text-success">
              <CheckCircle2 className="h-4 w-4" />
              <h2 className="text-sm font-semibold">安全边界</h2>
            </div>
            <p className="mt-2 text-xs leading-5 text-muted">诊断助手只生成建议和待确认动作，不会静默修改 Agent 配置或关闭告警。</p>
          </div>
        </aside>
      </div>
    </section>
  );
}

function PanelTitle({ title, icon }: { title: string; icon: ReactNode }) {
  return (
    <div className="flex items-center gap-2">
      <span className="text-accent">{icon}</span>
      <h2 className="text-sm font-semibold">{title}</h2>
    </div>
  );
}

function Badge({ children }: { children: ReactNode }) {
  return <span className="shrink-0 rounded border border-line bg-slate-50 px-2 py-1 text-xs text-muted">{children}</span>;
}

function EvidenceItem({ item }: { item: unknown }) {
  const evidence = item as { title?: string; summary?: string; evidence_type?: string };
  return (
    <article className="rounded border border-line bg-slate-50 p-3">
      <div className="flex items-center gap-2 text-xs text-muted">
        <FileText className="h-4 w-4" />
        <span>{evidenceTypeLabel(evidence.evidence_type ?? "evidence")}</span>
      </div>
      <p className="mt-2 text-xs font-semibold">{evidence.title ?? "证据"}</p>
      <p className="mt-1 text-xs leading-5 text-muted">{evidence.summary ?? ""}</p>
    </article>
  );
}

function EmptyState() {
  return (
    <div className="py-12 text-center">
      <MessageSquareText className="mx-auto h-8 w-8 text-muted" />
      <p className="mt-3 text-sm font-semibold">暂无诊断会话</p>
      <p className="mt-2 text-xs text-muted">可以先从运行追踪页面选择高风险运行并发起诊断。</p>
    </div>
  );
}

function scopeLabel(scope: Record<string, unknown>) {
  if (typeof scope.run_id === "string") {
    return `运行 ${scope.run_id}`;
  }
  if (typeof scope.page === "string") {
    return scope.page;
  }
  return "全局诊断";
}
