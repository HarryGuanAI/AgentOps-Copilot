import { Activity, AlertTriangle, Bot, CheckCircle2, GitBranch, RadioTower, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import type { AgentItem, AgentVersionItem } from "@/lib/types/agents";
import { agentTypeLabel, statusLabel } from "@/lib/ui-labels";

export function AgentsPage({
  agents,
  selectedAgent,
  versions,
  demoModeEnabled
}: {
  agents: AgentItem[];
  selectedAgent: AgentItem | null;
  versions: AgentVersionItem[];
  demoModeEnabled: boolean;
}) {
  const totalRuns = agents.reduce((sum, agent) => sum + agent.health.total_runs, 0);
  const highRiskRuns = agents.reduce((sum, agent) => sum + agent.health.high_risk_runs, 0);
  const openAlerts = agents.reduce((sum, agent) => sum + agent.health.open_alerts, 0);

  return (
    <section className="space-y-5">
      <header className="flex items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-normal">Agent 健康矩阵</h1>
          <p className="mt-2 text-sm text-muted">
            {demoModeEnabled
              ? "查看 Demo 与真实接入 Agent 的接入状态、版本信息和运行健康。"
              : "只查看真实接入 Agent 的配置、版本信息和运行健康。"}
          </p>
        </div>
        <div className="rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft">
          <p className="text-xs text-muted">当前数据范围</p>
          <p className="mt-1 text-sm font-semibold">{demoModeEnabled ? "Demo + 真实 Agent" : "仅真实接入 Agent"}</p>
        </div>
      </header>

      {!demoModeEnabled ? (
        <section className="rounded-lg border border-blue-200 bg-blue-50 p-4">
          <p className="text-sm font-semibold text-accent">真实接入视图</p>
          <p className="mt-2 text-sm leading-6 text-muted">
            演示功能已关闭。当前页面隐藏 Demo Agent，只保留通过 SDK 或 Trace Ingestion API 接入的真实 Agent、
            版本和运行摘要。
          </p>
        </section>
      ) : null}

      <div className="grid grid-cols-4 gap-3">
        <Metric label="Agent 数量" value={String(agents.length)} icon={<Bot className="h-4 w-4" />} />
        <Metric label="运行次数" value={String(totalRuns)} icon={<Activity className="h-4 w-4" />} />
        <Metric label="高风险运行" value={String(highRiskRuns)} icon={<AlertTriangle className="h-4 w-4" />} />
        <Metric label="待处理告警" value={String(openAlerts)} icon={<RadioTower className="h-4 w-4" />} />
      </div>

      <div className="grid grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<Bot className="h-4 w-4" />} title="Agent 列表" />
          <div className="max-h-[720px] space-y-3 overflow-y-auto pr-1">
            {agents.length > 0 ? (
              agents.map((agent) => (
                <article key={agent.id} className="rounded-lg border border-line bg-white p-4 shadow-soft">
                  <div className="flex items-start justify-between gap-3">
                    <div>
                      <h2 className="text-sm font-semibold">{agent.name}</h2>
                      <p className="mt-1 text-xs text-muted">
                        {agentTypeLabel(agent.agent_type)} / 环境：{agent.environment} / 接入方式：{agent.integration_type}
                      </p>
                    </div>
                    <Badge>{statusLabel(agent.status)}</Badge>
                  </div>
                  <div className="mt-4 grid grid-cols-4 gap-2 text-xs">
                    <MiniStat label="当前版本" value={agent.current_version?.version ?? "未上报"} />
                    <MiniStat label="平均分" value={formatScore(agent.health.average_score)} />
                    <MiniStat label="成功率" value={`${agent.health.success_rate}%`} />
                    <MiniStat label="高风险" value={String(agent.health.high_risk_runs)} />
                  </div>
                </article>
              ))
            ) : (
              <div className="rounded-lg border border-line bg-white p-4 shadow-soft">
                <p className="text-sm font-semibold">尚未接入真实 Agent</p>
                <p className="mt-2 text-sm leading-6 text-muted">请先使用 SDK 或 Trace Ingestion API 上报运行，再回到这里查看真实接入配置。</p>
              </div>
            )}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<ShieldCheck className="h-4 w-4" />} title="健康摘要" />
          <div className="rounded-lg border border-line bg-white p-4 shadow-soft">
            {selectedAgent ? (
              <div>
                <div className="flex items-start justify-between gap-3">
                  <div className="min-w-0">
                    <h2 className="text-sm font-semibold">{selectedAgent.name}</h2>
                    <p className="mt-1 text-xs text-muted">{ownerText(selectedAgent.owner)}</p>
                    <p className="mt-1 truncate text-xs text-muted" title={selectedAgent.id}>
                      Agent ID：{selectedAgent.id}
                    </p>
                  </div>
                  <CheckCircle2 className="h-4 w-4 text-success" />
                </div>
                <div className="mt-4 grid grid-cols-2 gap-2 text-xs">
                  <MiniStat label="运行次数" value={String(selectedAgent.health.total_runs)} />
                  <MiniStat label="待处理告警" value={String(selectedAgent.health.open_alerts)} />
                  <MiniStat label="平均延迟" value={`${selectedAgent.health.average_latency_ms}ms`} />
                  <MiniStat label="估算成本" value={`$${selectedAgent.health.estimated_cost}`} />
                  <MiniStat label="Token" value={String(selectedAgent.health.total_tokens)} />
                  <MiniStat label="平均分" value={formatScore(selectedAgent.health.average_score)} />
                </div>
              </div>
            ) : (
              <p className="text-sm text-muted">当前没有 Agent。</p>
            )}
          </div>

          <PanelTitle icon={<GitBranch className="h-4 w-4" />} title="版本列表" />
          <div className="rounded-lg border border-line bg-white shadow-soft">
            {versions.length > 0 ? (
              versions.map((version) => (
                <article key={version.id} className="border-b border-line p-4 last:border-b-0">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h2 className="text-sm font-semibold">版本 {version.version}</h2>
                      <p className="mt-1 truncate text-xs text-muted" title={version.id}>
                        版本 ID：{version.id}
                      </p>
                      <p className="mt-1 text-xs text-muted">{version.release_notes ?? "暂无版本说明"}</p>
                    </div>
                    <Badge>{version.is_active ? "当前启用" : "历史版本"}</Badge>
                  </div>
                  <div className="mt-3 grid grid-cols-2 gap-2 text-xs">
                    <MiniStat label="模型名称" value={version.model_name ?? "未上报"} />
                    <MiniStat label="Prompt 指纹（可选）" value={version.prompt_hash ?? "未上报"} />
                  </div>
                </article>
              ))
            ) : (
              <p className="p-4 text-sm text-muted">该 Agent 暂无版本记录。</p>
            )}
          </div>
        </section>
      </div>
    </section>
  );
}

function Metric({ label, value, icon }: { label: string; value: string; icon: ReactNode }) {
  return (
    <div className="rounded-lg border border-line bg-white p-4 shadow-soft">
      <div className="flex items-center gap-2 text-muted">
        {icon}
        <span className="text-xs">{label}</span>
      </div>
      <p className="mt-2 text-2xl font-semibold">{value}</p>
    </div>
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

function MiniStat({ label, value }: { label: string; value: string }) {
  return (
    <div className="min-w-0 rounded border border-line bg-slate-50 px-3 py-2">
      <p className="text-muted">{label}</p>
      <p className="mt-1 truncate font-semibold" title={value}>
        {value}
      </p>
    </div>
  );
}

function formatScore(score: number | null) {
  return score === null ? "未评估" : String(score);
}

function ownerText(owner?: string | null) {
  return owner ? `负责人：${owner}` : "负责人：暂未配置（该 Agent 接入时未上报 owner 字段）";
}

function Badge({ children }: { children: ReactNode }) {
  return <span className="rounded border border-line bg-slate-50 px-2 py-1 text-xs text-muted">{children}</span>;
}
