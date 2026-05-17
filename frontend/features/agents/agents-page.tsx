import { Activity, AlertTriangle, Bot, CheckCircle2, GitBranch, RadioTower, ShieldCheck } from "lucide-react";
import type { ReactNode } from "react";

import type { AgentItem, AgentVersionItem } from "@/lib/types/agents";
import { agentTypeLabel, statusLabel } from "@/lib/ui-labels";

const metricDescriptions = {
  agents: "当前范围内可见的 Agent 数量。关闭演示功能时，只统计真实接入 Agent。",
  runs: "当前范围内这些 Agent 已上报到平台的运行总次数。",
  highRisk: "当前范围内被评测或规则判定为高风险的运行数量。",
  alerts: "当前范围内仍处于待处理状态的告警数量。"
};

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
        <div
          className="explainable-card rounded-lg border border-line bg-white px-4 py-3 text-right shadow-soft"
          data-hint="这里说明 Agent 健康矩阵当前使用的数据范围，方便区分真实接入数据和 Demo 数据。"
        >
          <p className="text-xs text-muted">当前数据范围</p>
          <p className="mt-1 text-sm font-semibold">{demoModeEnabled ? "Demo + 真实 Agent" : "仅真实接入 Agent"}</p>
        </div>
      </header>

      {!demoModeEnabled ? (
        <section
          className="explainable-card rounded-lg border border-blue-200 bg-blue-50 p-4"
          data-hint="真实接入视图会隐藏演示数据，只保留外部 Agent 通过 SDK 或 Ingestion API 上报的数据。"
        >
          <p className="text-sm font-semibold text-accent">真实接入视图</p>
          <p className="mt-2 text-sm leading-6 text-muted">
            演示功能已关闭。当前页面隐藏 Demo Agent，只保留通过 SDK 或 Trace Ingestion API 接入的真实 Agent、
            版本和运行摘要。
          </p>
        </section>
      ) : null}

      <div className="grid grid-cols-4 gap-3">
        <Metric label="Agent 数量" value={String(agents.length)} icon={<Bot className="h-4 w-4" />} description={metricDescriptions.agents} />
        <Metric label="运行次数" value={String(totalRuns)} icon={<Activity className="h-4 w-4" />} description={metricDescriptions.runs} />
        <Metric label="高风险运行" value={String(highRiskRuns)} icon={<AlertTriangle className="h-4 w-4" />} description={metricDescriptions.highRisk} />
        <Metric label="待处理告警" value={String(openAlerts)} icon={<RadioTower className="h-4 w-4" />} description={metricDescriptions.alerts} />
      </div>

      <div className="grid grid-cols-[repeat(auto-fit,minmax(min(100%,360px),1fr))] gap-3">
        <section
          className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
          data-hint="平均分只统计已经生成 Evaluation 的运行；没有 Evaluation 时会显示未评估。"
        >
          <p className="text-sm font-semibold">平均分来自平台评测结果</p>
          <p className="mt-2 text-xs leading-5 text-muted">
            真实 Run 接入后，平台会由 Worker 提取 Evidence 并生成 Evaluation，再把分数、风险等级和指标回写到 Run。没有评测结果时，诊断助手暂不能生成运行诊断报告，但仍可查看 Trace、Span、Token 和成本。
          </p>
        </section>
        <section
          className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
          data-hint="版本记录来自每次 Trace 上报的 agent_version、model_name 和 prompt_hash，不是平台手工创建的发布单。"
        >
          <p className="text-sm font-semibold">版本号来自 Agent 每次 Trace 上报的 agent_version 字段</p>
          <p className="mt-2 text-xs leading-5 text-muted">
            Agent 升级后应上报新的 agent_version；如果 Prompt 或模型配置也变化，可同时上报 prompt_hash、model_name 和 config。平台会自动建立新版本记录，并把最近上报的版本标记为当前启用。
          </p>
        </section>
      </div>

      <div className="grid grid-cols-[minmax(0,1.05fr)_minmax(0,0.95fr)] gap-5">
        <section className="space-y-4">
          <PanelTitle icon={<Bot className="h-4 w-4" />} title="Agent 列表" />
          <p className="text-xs leading-5 text-muted">这里展示当前范围内的 Agent。每张卡片说明 Agent 类型、环境、接入方式、版本和健康概况。</p>
          <div className="max-h-[720px] space-y-3 overflow-y-auto pr-1">
            {agents.length > 0 ? (
              agents.map((agent) => (
                <article
                  key={agent.id}
                  className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
                  data-hint="Agent 卡片用于快速确认这个 Agent 是否启用、属于哪类业务、运行是否稳定以及是否存在高风险。"
                >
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
              <div
                className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
                data-hint="没有 Agent 时，说明当前范围还没有收到真实运行上报。"
              >
                <p className="text-sm font-semibold">尚未接入真实 Agent</p>
                <p className="mt-2 text-sm leading-6 text-muted">请先使用 SDK 或 Trace Ingestion API 上报运行，再回到这里查看真实接入配置。</p>
              </div>
            )}
          </div>
        </section>

        <section className="space-y-4">
          <PanelTitle icon={<ShieldCheck className="h-4 w-4" />} title="健康摘要" />
          <div
            className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft"
            data-hint="健康摘要聚合当前选中 Agent 的运行次数、告警、延迟、Token 和成本，用于判断这个 Agent 的运行状态。"
          >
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
          <p className="text-xs leading-5 text-muted">
            版本列表展示该 Agent 通过 Trace 上报过的版本。这里的 v1、v2 等版本号来自 Agent 上报的 agent_version 字段；当 Agent 升级、Prompt 改版或模型配置变化时，应随 Trace 上报新的版本信息，平台会自动归档并展示。
          </p>
          <div
            className="explainable-card rounded-lg border border-line bg-white shadow-soft"
            data-hint="版本列表用于追踪同一个 Agent 的不同上报版本。新版本通常由 Agent 侧升级后通过 agent_version 上报生成，帮助定位模型、Prompt 或配置变更是否影响运行质量。"
          >
            {versions.length > 0 ? (
              versions.map((version) => (
                <article key={version.id} className="border-b border-line p-4 transition hover:bg-slate-50 last:border-b-0">
                  <div className="flex items-start justify-between gap-3">
                    <div className="min-w-0">
                      <h2 className="text-sm font-semibold">版本 {version.version}</h2>
                      <p className="mt-1 truncate text-xs text-muted" title={version.id}>
                        版本 ID：{version.id}
                      </p>
                      <p className="mt-1 text-xs text-muted">来源：Trace 上报的 agent_version={version.version}</p>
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

function Metric({ label, value, icon, description }: { label: string; value: string; icon: ReactNode; description: string }) {
  return (
    <div className="explainable-card rounded-lg border border-line bg-white p-4 shadow-soft" data-hint={description}>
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
