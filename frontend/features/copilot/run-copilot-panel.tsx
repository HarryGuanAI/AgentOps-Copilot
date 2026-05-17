"use client";

import { AlertTriangle, CheckCircle2, ClipboardPlus, Loader2, MessageSquareText, Wrench } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";

import { confirmAddToRegressionDataset, diagnoseRun, streamCopilotSessionMessages } from "@/lib/api/copilot";
import type { CopilotActionConfirmResult, RunDiagnosis } from "@/lib/types/copilot";
import { evidenceTypeLabel, statusLabel } from "@/lib/ui-labels";

const coreRunId = "demo_run_rag_shanghai_travel_hallucination";

const quickQuestions = [
  "这次运行为什么高风险？",
  "哪些结论没有证据支持？",
  "如何修复这个问题？"
];

export function RunCopilotPanel() {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const runId = pathname === "/runs" ? searchParams.get("run_id") ?? coreRunId : null;
  const [diagnosis, setDiagnosis] = useState<RunDiagnosis | null>(null);
  const [activeQuestion, setActiveQuestion] = useState(quickQuestions[0]);
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [streamedConclusion, setStreamedConclusion] = useState("");
  const [actionResult, setActionResult] = useState<CopilotActionConfirmResult | null>(null);
  const [isConfirmingAction, setIsConfirmingAction] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);

  useEffect(() => {
    if (!runId) {
      setDiagnosis(null);
      return;
    }

    let cancelled = false;
    let hasLoadedDiagnosis = false;
    const abortController = new AbortController();
    setIsLoading(true);
    setIsStreaming(false);
    setError(null);
    setStreamedConclusion("");
    setActionResult(null);
    setActionError(null);
    diagnoseRun(runId, activeQuestion)
      .then(async (result) => {
        if (cancelled) {
          return;
        }
        hasLoadedDiagnosis = true;
        setDiagnosis(result);
        setIsLoading(false);
        setIsStreaming(true);
        await streamCopilotSessionMessages(
          result.session_id,
          activeQuestion,
          {
            onMessageDelta: (delta) => {
              if (!cancelled) {
                setStreamedConclusion((current) => (current ? `${current}\n\n${delta}` : delta));
              }
            },
            onDone: () => {
              if (!cancelled) {
                setIsStreaming(false);
              }
            }
          },
          abortController.signal
        );
      })
      .catch(() => {
        if (!cancelled) {
          if (!hasLoadedDiagnosis) {
            setError("Copilot 诊断加载失败，请稍后重试。");
            setDiagnosis(null);
          }
          setIsStreaming(false);
        }
      })
      .finally(() => {
        if (!cancelled) {
          setIsLoading(false);
        }
      });

    return () => {
      cancelled = true;
      abortController.abort();
    };
  }, [activeQuestion, runId]);

  const handleConfirmAction = async (actionId?: string | null) => {
    if (!runId) {
      return;
    }

    setIsConfirmingAction(true);
    setActionError(null);
    try {
      const result = await confirmAddToRegressionDataset(runId, actionId);
      setActionResult(result);
    } catch {
      setActionError("确认动作执行失败，请稍后重试。");
    } finally {
      setIsConfirmingAction(false);
    }
  };

  if (pathname !== "/runs") {
    return <DefaultCopilotPanel />;
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="mb-4 flex shrink-0 items-center justify-between">
        <div>
          <p className="text-sm font-semibold">诊断助手</p>
          <p className="text-xs text-muted">当前范围：选中的运行</p>
        </div>
        {isLoading || isStreaming ? (
          <Loader2 className="h-5 w-5 animate-spin text-accent" />
        ) : (
          <Link href="/copilot" title="打开诊断助手工作区" className="rounded-md p-1 text-accent transition hover:bg-blue-50">
            <MessageSquareText className="h-5 w-5" />
          </Link>
        )}
      </div>

      <section className="shrink-0 space-y-2">
        {quickQuestions.map((question) => (
          <button
            key={question}
            type="button"
            onClick={() => setActiveQuestion(question)}
            className={
              question === activeQuestion
                ? "w-full rounded-md border border-accent bg-blue-50 px-3 py-2 text-left text-sm font-semibold"
                : "w-full rounded-md border border-line bg-white px-3 py-2 text-left text-sm font-medium text-muted transition hover:border-accent/70 hover:text-ink"
            }
          >
            {question}
          </button>
        ))}
      </section>

      {error ? <div className="mt-4 rounded-lg border border-red-200 bg-red-50 p-3 text-sm text-danger">{error}</div> : null}

      {diagnosis ? (
        <div className="mt-4 min-h-0 flex-1 space-y-4 overflow-y-auto pr-1">
          <section className="rounded-lg border border-line bg-slate-50 p-4">
            <div className="mb-2 flex items-center gap-2">
              <AlertTriangle className="h-4 w-4 text-warning" />
              <p className="text-sm font-semibold">诊断结论</p>
            </div>
            <p className="max-h-64 overflow-y-auto whitespace-pre-wrap text-sm leading-6 text-muted">
              {streamedConclusion || diagnosis.diagnosis_conclusion}
            </p>
            {isStreaming ? <p className="mt-2 text-xs font-medium text-accent">流式输出中</p> : null}
            <div className="mt-3 grid gap-2 text-xs text-muted">
              <p className="break-all">会话编号：{diagnosis.session_id}</p>
              <p className="break-all">消息编号：{diagnosis.assistant_message_id}</p>
            </div>
          </section>

          <section className="rounded-lg border border-line bg-white p-4">
            <p className="text-sm font-semibold">证据引用</p>
            <div className="mt-3 max-h-72 space-y-3 overflow-y-auto pr-1">
              {diagnosis.evidence_refs.map((ref) => (
                <div key={`${ref.evidence_type}-${ref.source_id ?? ref.title}`} className="rounded-md border border-line bg-slate-50 p-3">
                  <p className="text-xs font-medium text-muted">{evidenceTypeLabel(ref.evidence_type)}</p>
                  <p className="mt-1 text-sm font-semibold">{ref.title}</p>
                  <p className="mt-1 text-sm leading-6 text-muted">{ref.summary}</p>
                </div>
              ))}
            </div>
          </section>

          <PanelList title="业务风险" items={diagnosis.business_risks} icon={<AlertTriangle className="h-4 w-4 text-danger" />} />
          <PanelList title="优化建议" items={diagnosis.optimization_suggestions} icon={<Wrench className="h-4 w-4 text-accent" />} />

          <section className="rounded-lg border border-amber-200 bg-amber-50 p-4">
            <div className="mb-2 flex items-center gap-2">
              <ClipboardPlus className="h-4 w-4 text-warning" />
              <p className="text-sm font-semibold">建议动作</p>
            </div>
            {diagnosis.suggested_actions.map((action) => (
              <div key={action.action_type} className="rounded-md border border-amber-200 bg-white p-3">
                <div className="flex items-center justify-between gap-2">
                  <p className="text-sm font-semibold">{action.title}</p>
                  <span className="rounded-md border border-amber-200 px-2 py-1 text-xs font-semibold text-warning">
                    {statusLabel(actionResult?.action_type === action.action_type ? actionResult.status : action.status)}
                  </span>
                </div>
                <p className="mt-2 text-sm leading-6 text-muted">{action.description}</p>
                {action.action_type === "add_to_regression_dataset" ? (
                  <div className="mt-3 space-y-3">
                    <button
                      type="button"
                      onClick={() => handleConfirmAction(action.action_id)}
                      disabled={isConfirmingAction || actionResult?.action_type === action.action_type}
                      className="inline-flex h-9 items-center gap-2 rounded-md bg-ink px-3 text-sm font-semibold text-white transition hover:bg-ink/90 disabled:cursor-not-allowed disabled:bg-slate-300"
                    >
                      {isConfirmingAction ? <Loader2 className="h-4 w-4 animate-spin" /> : <ClipboardPlus className="h-4 w-4" />}
                      确认加入
                    </button>
                    {actionError ? <p className="text-sm text-danger">{actionError}</p> : null}
                    {actionResult?.action_type === action.action_type ? (
                      <div className="rounded-md border border-emerald-200 bg-emerald-50 p-3">
                        <div className="flex items-center gap-2">
                          <CheckCircle2 className="h-4 w-4 text-emerald-600" />
                          <p className="text-sm font-semibold text-emerald-800">
                            {actionResult.created ? "已加入回归测试集" : "已存在回归测试样本"}
                          </p>
                        </div>
                        <p className="mt-2 text-sm leading-6 text-emerald-900">
                          {actionResult.dataset_case.dataset_name} / {actionResult.dataset_case.id}
                        </p>
                        <p className="mt-1 break-all text-xs text-emerald-800">动作编号：{actionResult.action_id}</p>
                      </div>
                    ) : null}
                    {!actionResult && action.action_id ? <p className="break-all text-xs text-muted">动作编号：{action.action_id}</p> : null}
                  </div>
                ) : null}
              </div>
            ))}
          </section>
        </div>
      ) : (
        <div className="mt-4 rounded-lg border border-line bg-slate-50 p-4 text-sm leading-6 text-muted">
          选择一条高风险运行后，诊断助手会基于运行轨迹、证据引用和评测结果生成诊断。
        </div>
      )}
    </div>
  );
}

function PanelList({ title, items, icon }: { title: string; items: string[]; icon: React.ReactNode }) {
  return (
    <section className="rounded-lg border border-line bg-white p-4">
      <div className="mb-2 flex items-center gap-2">
        {icon}
        <p className="text-sm font-semibold">{title}</p>
      </div>
      <ul className="space-y-2">
        {items.map((item) => (
          <li key={item} className="text-sm leading-6 text-muted">
            {item}
          </li>
        ))}
      </ul>
    </section>
  );
}

function DefaultCopilotPanel() {
  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="mb-4 flex items-center justify-between">
        <div>
          <p className="text-sm font-semibold">诊断助手</p>
          <p className="text-xs text-muted">当前范围：Demo 全量</p>
        </div>
        <Link href="/copilot" title="打开诊断助手工作区" className="rounded-md p-1 text-accent transition hover:bg-blue-50">
          <MessageSquareText className="h-5 w-5" />
        </Link>
      </div>
      <div className="rounded-lg border border-line bg-slate-50 p-4">
        <p className="text-sm font-medium">建议从这里开始</p>
        <p className="mt-2 text-sm leading-6 text-muted">
          选择一条高风险运行后，我会基于运行轨迹、证据引用和评测结果给出诊断结论。
        </p>
        <p className="mt-3 text-xs leading-5 text-muted">
          右侧面板用于展示当前页面上下文的诊断建议；它不是普通聊天输入框。需要完整会话、历史记录和证据动作面板时，请点击右上角气泡图标打开诊断助手工作区。
        </p>
        <div className="mt-3 flex flex-wrap gap-2">
          <Link
            href="/runs"
            className="rounded-md border border-line bg-white px-3 py-2 text-xs font-medium text-ink transition hover:border-accent/50 hover:text-accent"
          >
            查看高风险运行
          </Link>
          <Link
            href="/copilot"
            className="rounded-md bg-ink px-3 py-2 text-xs font-semibold text-white transition hover:bg-ink/90"
          >
            打开诊断助手工作区
          </Link>
        </div>
      </div>
    </div>
  );
}
