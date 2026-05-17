"use client";

import { AlertTriangle, CheckCircle2, ClipboardPlus, Loader2, MessageSquareText, Send, Trash2, Wrench } from "lucide-react";
import Link from "next/link";
import { usePathname, useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";

import { confirmAddToRegressionDataset, diagnoseRun, streamCopilotSessionMessages, streamCopilotSystemChat } from "@/lib/api/copilot";
import { getRunDetail } from "@/lib/api/runs";
import type { CopilotActionConfirmResult, RunDiagnosis } from "@/lib/types/copilot";
import { evidenceTypeLabel, statusLabel } from "@/lib/ui-labels";

const coreRunId = "demo_run_rag_shanghai_travel_hallucination";
const overviewChatStorageKey = "agentops-overview-assistant-chat";

const quickQuestions = [
  "这次运行的评测结论是什么？",
  "有哪些证据支持或不支持？",
  "后续还需要优化什么？"
];

type ChatMessage = {
  id: string;
  role: "assistant" | "user";
  content: string;
  actions?: Array<{ href: string; label: string }>;
};

const defaultOverviewMessages: ChatMessage[] = [
  {
    id: "welcome",
    role: "assistant",
    content:
      "我是诊断助手，可以连续回答你关于系统整体状态、风险趋势、待处理告警、评测结果和功能入口的问题。聊天记录保存在当前浏览器。",
    actions: [
      { href: "/runs", label: "查看高风险运行" },
      { href: "/copilot", label: "打开诊断助手工作区" }
    ]
  }
];

const overviewQuickQuestions = ["总结当前系统状态", "我应该先处理什么？", "怎么查看高风险运行？"];

const pageQuickQuestions: Record<string, string[]> = {
  "/overview": overviewQuickQuestions,
  "/evaluations": ["总结评测任务", "失败样本在哪里？", "是否建议发布？"],
  "/alerts": ["为什么触发？", "优先级怎么排？", "如何处理告警？"],
  "/copilot": ["整理诊断会话", "下一步动作？", "哪些动作待确认？"],
  "/agents": ["哪些 Agent 风险最高？", "生产环境健康吗？", "怎么治理低分 Agent？"]
};

export function RunCopilotPanel({ demoModeEnabled }: { demoModeEnabled: boolean }) {
  const pathname = usePathname();
  const searchParams = useSearchParams();
  const runId = pathname === "/runs" ? searchParams.get("run_id") ?? (demoModeEnabled ? coreRunId : null) : null;
  const [runRiskLevel, setRunRiskLevel] = useState<string | null>(null);
  const [diagnosis, setDiagnosis] = useState<RunDiagnosis | null>(null);
  const [activeQuestion, setActiveQuestion] = useState(quickQuestions[0]);
  const [isLoading, setIsLoading] = useState(false);
  const [isStreaming, setIsStreaming] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [streamedConclusion, setStreamedConclusion] = useState("");
  const [actionResult, setActionResult] = useState<CopilotActionConfirmResult | null>(null);
  const [isConfirmingAction, setIsConfirmingAction] = useState(false);
  const [actionError, setActionError] = useState<string | null>(null);
  const runQuickQuestions = questionsForRunRisk(runRiskLevel);

  useEffect(() => {
    if (!runId) {
      setRunRiskLevel(null);
      setActiveQuestion(quickQuestions[0]);
      return;
    }

    let cancelled = false;
    getRunDetail(runId)
      .then((detail) => {
        if (cancelled) {
          return;
        }
        const risk = detail.risk_level ?? null;
        setRunRiskLevel(risk);
        setActiveQuestion(questionsForRunRisk(risk)[0]);
      })
      .catch(() => {
        if (!cancelled) {
          setRunRiskLevel(null);
          setActiveQuestion(quickQuestions[0]);
        }
      });

    return () => {
      cancelled = true;
    };
  }, [runId]);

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
            setError("这条运行暂无评测或证据数据，诊断助手暂不能生成诊断；可先查看运行轨迹和原始数据。");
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
    return <DefaultCopilotPanel demoModeEnabled={demoModeEnabled} />;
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
        {runQuickQuestions.map((question) => (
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

          {diagnosis.suggested_actions.length > 0 ? (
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
          ) : null}
        </div>
      ) : (
        <div className="mt-4 rounded-lg border border-line bg-slate-50 p-4 text-sm leading-6 text-muted">
          选择一条已评测运行后，诊断助手会基于运行轨迹、证据引用和评测结果生成诊断。
        </div>
      )}
    </div>
  );
}

function questionsForRunRisk(riskLevel?: string | null) {
  if (riskLevel === "high") {
    return ["这次运行为什么高风险？", "哪些结论没有证据支持？", "如何修复这个问题？"];
  }
  if (riskLevel === "medium") {
    return ["这次运行为什么需要关注？", "哪些证据还不充分？", "后续怎么优化？"];
  }
  if (riskLevel === "low") {
    return ["这次运行为什么是低风险？", "有哪些证据支持？", "还需要优化什么？"];
  }
  return quickQuestions;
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

function DefaultCopilotPanel({ demoModeEnabled }: { demoModeEnabled: boolean }) {
  const pathname = usePathname();
  const messagesEndRef = useRef<HTMLDivElement | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>(defaultOverviewMessages);
  const [input, setInput] = useState("");
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [isStreaming, setIsStreaming] = useState(false);
  const [chatError, setChatError] = useState<string | null>(null);
  const quickQuestionsForPage = pageQuickQuestions[pathname] ?? overviewQuickQuestions;
  const storageKey = chatStorageKey(pathname);

  useEffect(() => {
    const savedMessages = window.localStorage.getItem(storageKey);
    if (savedMessages) {
      try {
        const parsedMessages = JSON.parse(savedMessages) as ChatMessage[];
        if (Array.isArray(parsedMessages) && parsedMessages.length > 0) {
          setMessages(parsedMessages);
          return;
        }
      } catch {
        window.localStorage.removeItem(storageKey);
      }
    }
    setMessages(defaultOverviewMessages);
  }, [storageKey]);

  useEffect(() => {
    window.localStorage.setItem(storageKey, JSON.stringify(messages));
  }, [messages, storageKey]);

  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ block: "end" });
  }, [messages]);

  async function submitQuestion(question: string) {
    const normalizedQuestion = question.trim();
    if (!normalizedQuestion || isStreaming) {
      return;
    }

    const userMessageId = `user-${Date.now()}`;
    const assistantMessageId = `assistant-${Date.now()}`;
    const userMessage: ChatMessage = {
      id: userMessageId,
      role: "user",
      content: normalizedQuestion
    };
    const assistantMessage: ChatMessage = {
      id: assistantMessageId,
      role: "assistant",
      content: ""
    };
    setMessages((current) => [...current, userMessage, assistantMessage]);
    setInput("");
    setChatError(null);
    setIsStreaming(true);

    const abortController = new AbortController();
    try {
      await streamCopilotSystemChat(
        {
          question: normalizedQuestion,
          scope: { page: pathname, data_range: demoModeEnabled ? "demo_and_real" : "real" },
          sessionId,
          includeDemo: demoModeEnabled
        },
        {
          onMessageDelta: (delta) => {
            setMessages((current) =>
              current.map((message) =>
                message.id === assistantMessageId
                  ? { ...message, content: `${message.content}${delta}` }
                  : message
              )
            );
          },
          onDone: (data) => {
            if (typeof data.session_id === "string") {
              setSessionId(data.session_id);
            }
          }
        },
        abortController.signal
      );
    } catch {
      setChatError("诊断助手暂时无法连接后端流式接口，请稍后重试。");
      setMessages((current) =>
        current.map((message) =>
          message.id === assistantMessageId ? { ...message, content: "诊断助手暂时无法生成回答，请稍后重试。" } : message
        )
      );
    } finally {
      setIsStreaming(false);
    }
  }

  function clearMessages() {
    setMessages(defaultOverviewMessages);
    setSessionId(null);
    setChatError(null);
    window.localStorage.removeItem(storageKey);
  }

  return (
    <div className="flex h-full min-h-0 flex-col">
      <div className="mb-3 flex shrink-0 items-center justify-between">
        <div>
          <p className="text-sm font-semibold">诊断助手</p>
          <p className="text-xs text-muted">当前范围：{demoModeEnabled ? "Demo + 真实接入" : "真实接入配置"}</p>
        </div>
        <div className="flex items-center gap-1">
          <button
            type="button"
            onClick={clearMessages}
            title="清空当前对话"
            aria-label="清空当前对话"
            className="rounded-md p-1 text-muted transition hover:bg-slate-100 hover:text-ink"
          >
            <Trash2 className="h-4 w-4" />
          </button>
          <Link href="/copilot" title="打开诊断助手工作区" className="rounded-md p-1 text-accent transition hover:bg-blue-50">
            <MessageSquareText className="h-5 w-5" />
          </Link>
        </div>
      </div>

      <p className="mb-3 shrink-0 text-xs leading-5 text-muted">拖动左侧边缘可调整宽度。这里支持围绕系统状态和主要功能连续对话。</p>

      <div className="mb-3 flex shrink-0 flex-wrap gap-2">
        {quickQuestionsForPage.map((question) => (
          <button
            key={question}
            type="button"
            onClick={() => submitQuestion(question)}
            disabled={isStreaming}
            className="rounded-md border border-line bg-slate-50 px-3 py-2 text-xs font-medium text-ink transition hover:border-accent/50 hover:text-accent"
          >
            {question}
          </button>
        ))}
      </div>

      <div className="min-h-0 flex-1 space-y-3 overflow-y-auto rounded-lg border border-line bg-slate-50 p-3">
        {messages.map((message) => (
          <article
            key={message.id}
            className={
              message.role === "assistant"
                ? "rounded-lg border border-line bg-white p-3"
                : "ml-6 rounded-lg border border-blue-200 bg-blue-50 p-3"
            }
          >
            <p className="text-xs font-semibold text-muted">{message.role === "assistant" ? "诊断助手" : "你"}</p>
            <p className="mt-2 whitespace-pre-wrap text-sm leading-6 text-ink">
              {message.content || (message.role === "assistant" && isStreaming ? "正在分析系统数据..." : "")}
            </p>
            {message.actions?.length ? (
              <div className="mt-3 flex flex-wrap gap-2">
                {message.actions.map((action) => (
                  <Link
                    key={`${message.id}-${action.href}`}
                    href={action.href}
                    className="inline-flex items-center rounded-md border border-accent/30 bg-blue-50 px-3 py-2 text-xs font-semibold text-accent transition hover:border-accent hover:bg-blue-100"
                  >
                    {action.label}
                  </Link>
                ))}
              </div>
            ) : null}
          </article>
        ))}
        {chatError ? <p className="rounded-md border border-red-200 bg-red-50 p-3 text-sm text-danger">{chatError}</p> : null}
        <div ref={messagesEndRef} data-chat-scroll-anchor="true" />
      </div>

      <form
        className="mt-3 shrink-0 space-y-3"
        onSubmit={(event) => {
          event.preventDefault();
          submitQuestion(input);
        }}
      >
        <label className="block">
          <span className="sr-only">输入你想了解的问题</span>
          <textarea
            value={input}
            onChange={(event) => setInput(event.target.value)}
            onKeyDown={(event) => {
              if (event.key === "Enter" && !event.shiftKey) {
                event.preventDefault();
                submitQuestion(input);
              }
            }}
            placeholder="输入你想了解的问题"
            title="按 Enter 发送，Shift+Enter 换行"
            aria-label="输入你想了解的问题。按 Enter 发送，Shift+Enter 换行"
            rows={3}
            className="w-full resize-none rounded-md border border-line bg-white px-3 py-2 text-sm leading-6 outline-none transition focus:border-accent"
          />
        </label>
        <div className="flex flex-wrap items-center gap-2">
          <button type="submit" className="inline-flex items-center gap-2 rounded-md bg-ink px-3 py-2 text-xs font-semibold text-white transition hover:bg-ink/90">
            {isStreaming ? <Loader2 className="h-3.5 w-3.5 animate-spin" /> : <Send className="h-3.5 w-3.5" />}
            {isStreaming ? "生成中" : "发送"}
          </button>
          <button
            type="button"
            onClick={clearMessages}
            className="inline-flex items-center gap-2 rounded-md border border-line bg-white px-3 py-2 text-xs font-medium text-ink transition hover:border-accent/50 hover:text-accent"
          >
            <Trash2 className="h-3.5 w-3.5" />
            清空对话
          </button>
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
      </form>
    </div>
  );
}

function buildOverviewAssistantReply(question: string): ChatMessage {
  const normalizedQuestion = question.toLowerCase();
  const baseId = `assistant-${Date.now()}`;

  if (normalizedQuestion.includes("评测") || normalizedQuestion.includes("失败样本") || normalizedQuestion.includes("发布")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "评测中心当前重点是差旅报销高风险问答集和 RAG v1 回归评测。先看失败样本的风险指标与期望行为，再决定是否发布；如果高幻觉风险和引用覆盖问题未收敛，建议暂缓发布并补充回归样本。",
      actions: [
        { href: "/evaluations", label: "查看评测任务" },
        { href: "/runs?run_id=demo_run_rag_shanghai_travel_hallucination", label: "打开失败来源运行" }
      ]
    };
  }

  if (normalizedQuestion.includes("触发") || normalizedQuestion.includes("优先级") || normalizedQuestion.includes("处理告警")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "告警通常由高幻觉风险、缺少关键引用或规则阈值被突破触发。优先处理仍处于打开状态、关联生产 Agent、且能追溯到高风险运行的告警；处理时先确认证据，再沉淀回归样本，最后关闭或继续观察。",
      actions: [
        { href: "/alerts", label: "进入告警中心" },
        { href: "/reports", label: "查看诊断报告" }
      ]
    };
  }

  if (normalizedQuestion.includes("规则") || normalizedQuestion.includes("阈值") || normalizedQuestion.includes("启用规则")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "启用规则就是系统正在值班的告警条件。规则设置在告警中心下方的「规则阈值」区域：那里能看到每条规则监控什么指标、看多长时间窗口、超过什么阈值会触发、触发后是什么严重级别。当前页面先提供查看和解释，修改规则走后端 PATCH /api/v1/alert-rules/{rule_id}；如果真实视图启用规则是 0，就说明真实范围还没有正在运行的告警规则，可以先打开演示功能看内置规则样例。",
      actions: [
        { href: "/alerts", label: "查看规则阈值" },
        { href: "/copilot", label: "继续问规则配置" }
      ]
    };
  }

  if (normalizedQuestion.includes("诊断会话") || normalizedQuestion.includes("动作待确认") || normalizedQuestion.includes("下一步动作")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "诊断助手工作区适合整理已生成的诊断会话、证据引用和待确认动作。下一步建议确认是否加入回归测试集，并把核心高风险运行与对应告警串起来复核。",
      actions: [
        { href: "/copilot", label: "整理诊断会话" },
        { href: "/alerts", label: "查看关联告警" }
      ]
    };
  }

  if (normalizedQuestion.includes("先处理") || normalizedQuestion.includes("待处理") || normalizedQuestion.includes("告警")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "建议先处理待处理告警和高风险运行：优先看金额类回答缺少引用、引用覆盖率低于阈值和高幻觉风险比例升高的问题。这些事项通常会影响费用审核、合规判断和用户信任。",
      actions: [
        { href: "/alerts", label: "进入告警中心" },
        { href: "/runs", label: "查看高风险运行" }
      ]
    };
  }

  if (normalizedQuestion.includes("高风险") || normalizedQuestion.includes("运行")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "高风险次数要看占比和集中度，不是只看数字本身。少量高风险如果集中在同一个 Agent、同一类问题或同一条流程规则上，就应该优先处理；如果分散且没有 open 告警，可以先作为质量改进项跟踪。建议进入运行追踪筛选高风险运行，确认是 RAG 证据缺失、引用不足，还是 Workflow 审批/工具调用问题，再把可复现样本加入回归测试集。",
      actions: [
        { href: "/runs?run_id=demo_run_rag_shanghai_travel_hallucination", label: "打开核心高风险运行" },
        { href: "/evaluations", label: "查看评测中心" }
      ]
    };
  }

  if (normalizedQuestion.includes("功能") || normalizedQuestion.includes("页面") || normalizedQuestion.includes("怎么")) {
    return {
      id: baseId,
      role: "assistant",
      content:
        "主要功能入口包括：总览查看整体健康，运行追踪查看单次运行证据链，评测中心管理回归数据集和评测任务，告警中心处理风险事件，诊断助手工作区查看连续诊断会话。",
      actions: [
        { href: "/overview", label: "回到总览" },
        { href: "/copilot", label: "打开诊断助手工作区" }
      ]
    };
  }

  return {
    id: baseId,
    role: "assistant",
    content:
      "当前系统整体已接入 Demo 数据：总览显示运行质量、风险分布、Agent 排行和最近异常。建议从待处理告警和高风险运行开始排查，再把关键失败样本沉淀到回归测试集中。",
    actions: [
      { href: "/alerts", label: "处理告警" },
      { href: "/runs", label: "查看高风险运行" },
      { href: "/copilot", label: "打开诊断助手工作区" }
    ]
  };
}

function chatStorageKey(pathname: string) {
  return pathname === "/overview" ? overviewChatStorageKey : `${overviewChatStorageKey}:${pathname}`;
}
