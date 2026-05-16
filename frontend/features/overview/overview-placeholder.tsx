const metrics = [
  ["总运行次数", "30+"],
  ["成功率", "86%"],
  ["平均评测分", "81"],
  ["高风险运行数", "4"],
  ["幻觉风险率", "18%"],
  ["工具调用失败率", "7%"],
  ["平均延迟", "1.8s"],
  ["估算成本", "¥12.40"]
];

export function OverviewPlaceholder() {
  return (
    <section>
      <div className="mb-6">
        <h1 className="text-2xl font-semibold tracking-normal">Overview</h1>
        <p className="mt-2 text-sm text-muted">Agent 质量、风险、延迟和成本的工作台总览。</p>
      </div>

      <div className="grid grid-cols-4 gap-4">
        {metrics.map(([label, value]) => (
          <div key={label} className="rounded-lg border border-line bg-white p-4 shadow-soft">
            <p className="text-xs text-muted">{label}</p>
            <p className="mt-2 text-2xl font-semibold">{value}</p>
          </div>
        ))}
      </div>

      <div className="mt-5 grid grid-cols-[1.4fr_1fr] gap-5">
        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <h2 className="text-base font-semibold">健康趋势</h2>
          <div className="mt-5 h-64 rounded-md border border-dashed border-line bg-slate-50" />
        </div>
        <div className="rounded-lg border border-line bg-white p-5 shadow-soft">
          <h2 className="text-base font-semibold">最近异常</h2>
          <div className="mt-4 space-y-3 text-sm text-muted">
            <p>RAG 高幻觉风险比例升高</p>
            <p>金额类回答缺少引用</p>
            <p>Workflow 审批检查缺失</p>
          </div>
        </div>
      </div>
    </section>
  );
}

