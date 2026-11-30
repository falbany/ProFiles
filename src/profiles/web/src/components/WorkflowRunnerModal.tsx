import { useEffect, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from "react";
import {
  AlertCircle,
  Check,
  CheckCircle2,
  Copy,
  FastForward,
  Loader2,
  Rocket,
  Webhook,
  X,
} from "lucide-react";
import {
  abortWorkflowSession,
  respondWorkflowSession,
  startWorkflowSession,
} from "../api/client";
import { useModalA11y } from "../hooks/useModalA11y";
import { MarkdownMessage } from "./MarkdownMessage";
import type { WorkflowSessionState, WorkflowStepRecord } from "../api/types";

interface WorkflowRunnerModalProps {
  isOpen: boolean;
  onClose: () => void;
  directory: string;
  filename: string;
  /** Absolute scanned-row path (#262) — wins over directory/filename. */
  path?: string;
  release?: string;
  args?: string;
  onFinished?: (status: string, message: string) => void;
}

/** Terminal statuses: no abort is sent when the session already ended. */
function isSessionTerminal(status: string | undefined): boolean {
  return status === "completed" || status === "aborted" || status === "failed";
}

/**
 * Presentational keyboard hint inside a gate button (Y / S / N / ↵), so the
 * shortcuts are discoverable where the eye already is instead of only in
 * the ShortcutsModal. aria-hidden keeps the button's accessible name clean
 * ("Execute Step", not "Execute Step Y") for queries and screen readers.
 */
function KeyHint({ label }: { label: string }) {
  return (
    <kbd
      aria-hidden="true"
      className="ml-1.5 inline-block rounded border border-line/60 bg-elevated/60 px-1 py-px font-mono text-[10px] font-normal leading-none opacity-90"
    >
      {label}
    </kbd>
  );
}

/**
 * Fire-and-forget abort of a still-interactive session (modal closed
 * mid-workflow). Errors are suppressed: closing must never surface them.
 */
function abortIfInteractive(session: WorkflowSessionState | null): void {
  if (!session || isSessionTerminal(session.status)) return;
  abortWorkflowSession(session.session_id).catch(() => {
    /* the session is cleaned up by the server TTL anyway */
  });
}

/** Visible status words for the sidebar rows (WCAG 1.4.1: not color-only). */
const STATUS_WORDS: Record<WorkflowStepRecord["status"], string> = {
  running: "running",
  completed: "done",
  skipped: "skipped",
  failed: "failed",
  pending: "pending",
};

/**
 * Ghost copy button pinned to the top-right of a command/output block
 * (#78). Same clipboard pattern as the rest of the app: a silent catch,
 * because some desktop webviews expose no clipboard API (#31).
 */
function CopyButton({ text }: { text: string }) {
  const [copied, setCopied] = useState(false);
  const timerRef = useRef<number | undefined>(undefined);
  useEffect(() => () => window.clearTimeout(timerRef.current), []);

  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      window.clearTimeout(timerRef.current);
      timerRef.current = window.setTimeout(() => setCopied(false), 1500);
    } catch {
      /* clipboard API unavailable in some desktop webviews */
    }
  };

  return (
    <button
      type="button"
      onClick={handleCopy}
      aria-label={copied ? "Copied" : "Copy content"}
      title={copied ? "Copied!" : "Copy content"}
      className="absolute right-2 top-2 rounded-md p-1.5 text-ink-muted hover:bg-elevated hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
    >
      {copied ? <Check className="h-3.5 w-3.5" /> : <Copy className="h-3.5 w-3.5" />}
    </button>
  );
}

export function WorkflowRunnerModal({
  isOpen,
  onClose,
  directory,
  filename,
  path,
  release,
  args,
  onFinished,
}: WorkflowRunnerModalProps) {
  const [session, setSession] = useState<WorkflowSessionState | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [selectedStepIndex, setSelectedStepIndex] = useState<number | null>(null);
  /** Server-side session is gone (404): recovery UI replaces the gates (#79). */
  const [sessionGone, setSessionGone] = useState(false);
  /** Bumped by Restart to re-run the start effect with identical props (#79). */
  const [restartNonce, setRestartNonce] = useState(0);
  const dialogRef = useRef<HTMLDivElement>(null);
  /** Re-entry guard: one in-flight respond per session gate (#83 class). */
  const respondingRef = useRef(false);
  /** Current primary action button (status-dependent); initial/transition focus (#81). */
  const primaryActionRef = useRef<HTMLButtonElement>(null);
  /** One close per modal lifetime: guards double-invocation from any handler (#83). */
  const closingRef = useRef(false);

  useEffect(() => {
    if (!isOpen || (!path && (!directory || !filename))) {
      setSession(null);
      setError(null);
      setSessionGone(false);
      setSelectedStepIndex(null);
      closingRef.current = false;
      return;
    }

    let active = true;
    setLoading(true);
    setError(null);
    setSessionGone(false);
    setSelectedStepIndex(null);

    startWorkflowSession({
      path: path || undefined,
      directory,
      filename,
      release,
      args,
    })
      .then((s) => {
        if (!active) return;
        setSession(s);
        setLoading(false);
        if (s.status === "completed" || s.status === "aborted" || s.status === "failed") {
          onFinished?.(s.status, s.final_message || "");
        }
      })
      .catch((err: any) => {
        if (!active) return;
        if (err?.status === 404) setSessionGone(true);
        setError(err.message || "Failed to start workflow");
        setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [isOpen, directory, filename, path, release, args, restartNonce]);

  const handleRespond = async (action: "yes" | "skip" | "no" | "ack" | "bypass") => {
    // Re-entry guard: a racing double-click or a held key must not answer
    // the same gate twice (same failure class as the #83 double-close).
    if (!session || respondingRef.current) return;
    respondingRef.current = true;
    setLoading(true);
    try {
      const next = await respondWorkflowSession(session.session_id, action);
      setSession(next);
      if (next.status === "completed" || next.status === "aborted" || next.status === "failed") {
        onFinished?.(next.status, next.final_message || "");
      }
    } catch (err: any) {
      if (err?.status === 404) {
        // Server-side session expired (TTL) or unknown id: every further
        // respond would 404 too — switch to the recovery UI (#79).
        setSessionGone(true);
        setError(err.message || "Workflow session on the server has expired.");
      } else {
        setError(err.message || "Failed to process workflow response");
      }
    } finally {
      respondingRef.current = false;
      setLoading(false);
    }
  };

  // Close on Escape key press: abort the interactive session first (#24).
  const sessionRef = useRef(session);
  sessionRef.current = session;
  // Gate answers from the keyboard read the latest respond fn / inspection
  // state through refs: this window listener attaches once per open, so
  // state closures would go stale (same reason as sessionRef, #24).
  const respondRef = useRef(handleRespond);
  respondRef.current = handleRespond;
  const inspectedRef = useRef(selectedStepIndex);
  inspectedRef.current = selectedStepIndex;
  // Roving tabindex over the step list (#80): the refs let ↑/↓/Home/End move
  // focus (and selection) without adding a Tab stop per step.
  const stepListRefs = useRef<(HTMLButtonElement | null)[]>([]);
  const handleStepListKeyDown = (e: ReactKeyboardEvent, idx: number) => {
    if (e.key !== "ArrowDown" && e.key !== "ArrowUp" && e.key !== "Home" && e.key !== "End") return;
    e.preventDefault();
    const count = sessionRef.current?.steps.length ?? 0;
    if (count === 0) return;
    const next =
      e.key === "ArrowDown"
        ? (idx + 1) % count
        : e.key === "ArrowUp"
          ? (idx - 1 + count) % count
          : e.key === "Home"
            ? 0
            : count - 1;
    setSelectedStepIndex(next);
    // Focus works on tabIndex=-1 nodes too; the re-render only flips the
    // attribute on this same element.
    stepListRefs.current[next]?.focus();
  };

  useEffect(() => {
    // Unmount with a live session (e.g. parent removed the modal): abort.
    return () => abortIfInteractive(sessionRef.current);
  }, []);

  const handleClose = () => {
    // Exactly one close per press, whatever handler sees the key first (#83).
    // Read the session through sessionRef: the window-level Escape listener
    // below is attached once at mount, so a state-closure here would stay
    // null forever and aborting would silently skip the live session (#24).
    if (closingRef.current) return;
    closingRef.current = true;
    abortIfInteractive(sessionRef.current);
    onClose();
  };

  /** Re-run the workflow from scratch with identical props (#79). */
  const handleRestart = () => {
    setSession(null);
    setError(null);
    setSessionGone(false);
    setSelectedStepIndex(null);
    closingRef.current = false;
    setRestartNonce((n) => n + 1);
  };

  // Focus trap / initial focus / restore (issue #62); initial focus lands on
  // the primary action button, not the close X (#81). Escape has two
  // focus-dependent entry points, but exactly one can fire per press:
  // - focus inside the dialog → hook handler (its stopPropagation keeps the
  //   key from reaching the window listener below),
  // - focus outside (body/backdrop) → only the window listener sees it.
  // A single close per press is additionally enforced by closingRef (#83).
  const handleDialogKeyDown = useModalA11y({
    isOpen,
    onClose: handleClose,
    dialogRef,
    initialFocusRef: primaryActionRef,
  });

  useEffect(() => {
    if (!isOpen) return;
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        e.preventDefault();
        handleClose();
        return;
      }
      // Gate keyboard answers: Y/S/N on an ask gate, Enter = the gate's
      // primary action (yes / ack). Only while the interactive panel is
      // visible, never while a respond is in flight, never with modifiers.
      const s = sessionRef.current;
      if (!s) return;
      if (isSessionTerminal(s.status)) {
        // Finished: Enter closes the runner (#82). Native activation usually
        // covers this (the #81 focus sits on Close), so — same as the gates
        // below — stay out of the way while a button holds focus.
        if (
          e.key === "Enter" &&
          !e.repeat &&
          !e.ctrlKey &&
          !e.metaKey &&
          !e.altKey &&
          !respondingRef.current &&
          (e.target as HTMLElement | null)?.tagName !== "BUTTON" &&
          document.activeElement?.tagName !== "BUTTON"
        ) {
          e.preventDefault();
          handleClose();
        }
        return;
      }
      if (respondingRef.current) return;
      if (e.repeat || e.ctrlKey || e.metaKey || e.altKey) return;
      // Never answer a gate while typing into a text field (#82) — none
      // exist in this modal today, but the guard keeps future inputs safe.
      const active = e.target as HTMLElement | null;
      if (active?.tagName === "INPUT" || active?.tagName === "TEXTAREA" || active?.isContentEditable) {
        return;
      }
      const inspected = inspectedRef.current;
      const interactiveVisible = inspected === null || inspected === s.current_index;
      const primaryAction =
        s.status === "waiting_ask"
          ? "yes"
          : s.status === "waiting_notify" || s.status === "waiting_notice"
            ? "ack"
            : null;
      if (!interactiveVisible || primaryAction === null) return;

      if (e.key === "Enter") {
        // A focused button activates natively on Enter, and #81 keeps the
        // primary action focused: stay out of the way there or the gate
        // would answer twice (#83 lesson).
        const target = e.target as HTMLElement | null;
        if (target?.tagName === "BUTTON" || document.activeElement?.tagName === "BUTTON") {
          return;
        }
        e.preventDefault();
        void respondRef.current(primaryAction);
        return;
      }
      if (s.status !== "waiting_ask") return;
      const key = e.key.toLowerCase();
      if (key === "y") {
        e.preventDefault();
        void respondRef.current("yes");
      } else if (key === "s") {
        e.preventDefault();
        void respondRef.current("skip");
      } else if (key === "n") {
        e.preventDefault();
        void respondRef.current("no");
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, [isOpen, onClose]);

  // Keep focus on the new primary action when the session moves on (respond
  // → next status / termination), not on a just-unmounted button (#81).
  useEffect(() => {
    if (!isOpen || !session) return;
    const frame = requestAnimationFrame(() => primaryActionRef.current?.focus());
    return () => cancelAnimationFrame(frame);
  }, [isOpen, session?.status]);

  if (!isOpen) return null;

  const activeStep: WorkflowStepRecord | undefined =
    selectedStepIndex !== null
      ? session?.steps[selectedStepIndex]
      : session?.steps[session.current_index];

  const isFinished =
    session?.status === "completed" || session?.status === "aborted" || session?.status === "failed";

  // Bypass reaches different points depending on the phase the session is
  // parked in: pre gate → launch now; post gate → the launch already
  // happened, only the remaining post steps are skipped.
  const bypassActive =
    !!session &&
    !isFinished &&
    !sessionGone &&
    (session.status?.startsWith("waiting") ?? false);
  const bypassInPost =
    (session?.steps[session?.current_index ?? -1]?.phase ?? "pre") === "post";

  // Command box for the interactive (waiting_*) panels: the generic detail
  // panel below is suppressed while the session waits on the current step,
  // so the command must be surfaced here as well — after the human-readable
  // message, per the message-first ordering.
  const showInteractivePanels =
    !sessionGone &&
    (selectedStepIndex === null || selectedStepIndex === session?.current_index);
  const interactiveCommandBox =
    showInteractivePanels &&
    activeStep?.command &&
    (session?.status === "waiting_notify" ||
      session?.status === "waiting_notice" ||
      session?.status === "waiting_ask") ? (
      <div className="space-y-2">
        <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Command:</p>
        <div className="relative rounded-lg border border-line bg-surface-strong p-4 pr-10 font-mono text-xs text-ink leading-relaxed">
          <CopyButton text={activeStep.command} />
          {activeStep.command}
        </div>
      </div>
    ) : null;

  return (
    <div
      ref={dialogRef}
      role="dialog"
      aria-modal="true"
      aria-labelledby="workflow-runner-title"
      onKeyDown={handleDialogKeyDown}
      className="animate-overlay-in fixed inset-0 z-[var(--z-modal)] flex items-center justify-center bg-black/60 p-4 backdrop-blur-xs"
    >
      <div className="animate-modal-in flex h-[80vh] w-full max-w-5xl flex-col rounded-xl border border-frame-line glass-panel overflow-hidden">
        {/* Header */}
        <div className="flex items-center justify-between border-b border-line px-5 py-3.5 bg-surface-strong/30 shrink-0">
          <div className="flex items-center gap-2.5">
            <span className="flex h-8 w-8 items-center justify-center rounded-lg bg-chip-indigo-bg text-chip-indigo-text">
              <Webhook className="h-4 w-4" />
            </span>
            <div>
              <h2 id="workflow-runner-title" className="text-sm font-semibold text-ink">
                Launch Workflow Engine
              </h2>
              <p className="text-xs text-ink-muted">
                {filename} {session?.pattern ? `• Pattern: ${session.pattern}` : ""}
              </p>
            </div>
          </div>
          <div className="flex items-center gap-1.5">
            {session && !isFinished && !sessionGone && (
              <button
                type="button"
                disabled={!bypassActive || loading}
                onClick={() => handleRespond("bypass")}
                title={
                  bypassInPost
                    ? "Skip the remaining post-launch steps"
                    : "Skip the remaining steps and launch with the OS default app"
                }
                className="btn inline-flex items-center gap-1.5 rounded-md border border-line bg-surface px-3 py-1.5 text-xs font-medium text-status-warning-text hover:bg-status-warning-bg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500 disabled:cursor-not-allowed disabled:opacity-40"
              >
                <Rocket className="h-3.5 w-3.5" />
                {bypassInPost ? "Skip rest" : "Launch now"}
              </button>
            )}
            <button
              type="button"
              onClick={handleClose}
              className="rounded-md p-1.5 text-ink-muted hover:bg-elevated hover:text-ink focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-indigo-500"
            >
              <X className="h-4 w-4" />
            </button>
          </div>
        </div>

        {/* Main Split Layout: Left Sidebar (Steps) + Right Content */}
        <div className="flex flex-1 overflow-hidden">
          {/* Left Sidebar: Steps */}
          <div className="w-72 border-r border-line bg-surface-strong/20 p-4 overflow-y-auto flex flex-col gap-2 shrink-0">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-ink-muted px-1 mb-1">
              Workflow Steps (Click to inspect)
            </h3>
            {session && session.steps.length > 0 ? (
              <ul role="list" className="flex flex-col gap-2">
                {session.steps.map((st, idx) => {
                  const isCurrentExecuting = session.current_index === idx && !isFinished;
                  const isInspected = selectedStepIndex === idx || (selectedStepIndex === null && isCurrentExecuting);
                  const statusWord = STATUS_WORDS[st.status];
                  return (
                    <li key={st.index}>
                      <button
                        ref={(el) => {
                          stepListRefs.current[idx] = el;
                        }}
                        type="button"
                        // Roving tabindex (#80): one Tab stop for the whole
                        // sidebar; ↑/↓/Home/End move between steps.
                        tabIndex={isInspected ? 0 : -1}
                        aria-current={isInspected ? "step" : undefined}
                        onKeyDown={(e) => handleStepListKeyDown(e, idx)}
                        onClick={() => setSelectedStepIndex(idx)}
                        className={`flex items-start text-left gap-2.5 rounded-lg border px-3 py-2.5 transition-colors cursor-pointer w-full ${
                          isInspected
                            ? "border-chip-indigo-border bg-chip-indigo-bg shadow-xs ring-1 ring-chip-indigo-border/40"
                            : "border-line/60 bg-surface/60 hover:bg-elevated/80"
                        }`}
                      >
                        <div className="mt-0.5 shrink-0">
                          {st.status === "running" && (
                            <Loader2 className="h-4 w-4 animate-spin text-chip-indigo-text" />
                          )}
                          {st.status === "completed" && (
                            <CheckCircle2 className="h-4 w-4 text-status-success-text" />
                          )}
                          {st.status === "skipped" && (
                            <FastForward className="h-4 w-4 text-status-warning-text" />
                          )}
                          {st.status === "failed" && (
                            <AlertCircle className="h-4 w-4 text-status-danger-text" />
                          )}
                          {st.status === "pending" && (
                            <div className="h-4 w-4 rounded-full border border-line-strong flex items-center justify-center text-[10px] text-ink-faint font-mono">
                              {st.index}
                            </div>
                          )}
                        </div>
                        <div className="min-w-0 flex-1">
                          <div className="flex items-center justify-between">
                            <span className="font-mono text-[11px] font-bold uppercase text-chip-indigo-text">
                              {st.action}
                            </span>
                            <span className="text-[10px] font-mono text-ink-faint">
                              #{st.index} · {statusWord}
                            </span>
                          </div>
                          <p
                            className="truncate font-mono text-[11px] text-ink-secondary mt-0.5"
                            title={st.command}
                          >
                            {st.message ? st.message.split("\n")[0] : st.command}
                          </p>
                          {st.note && (
                            <p className="mt-1 text-[10px] text-ink-faint italic">{st.note}</p>
                          )}
                        </div>
                      </button>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <div className="p-4 text-center text-xs text-ink-faint">
                {error || sessionGone
                  ? "Session unavailable — see the error panel."
                  : "Loading steps..."}
              </div>
            )}
          </div>

          {/* Right Content Area */}
          {/* Scroll wrapper wraps the content only, so the action footer
              stays anchored to the modal bottom whatever the content height
              (#75). The footer carries the horizontal padding (p-6 moved to
              the wrapper) and `shrink-0`/bg-app. */}
          <div className="flex-1 flex flex-col bg-app">
            <div className="flex-1 min-h-0 overflow-y-auto p-6">
              <div className="space-y-6">

              {/* Active / Inspected Step Details */}
              <div className="rounded-xl border border-line bg-surface p-5 shadow-xs space-y-4">
                <div className="flex items-center justify-between border-b border-line pb-3">
                  <div className="flex items-center gap-2">
                    <span className="rounded bg-chip-indigo-bg px-2 py-0.5 font-mono text-xs font-semibold uppercase text-chip-indigo-text">
                      {activeStep?.action || session?.status}
                    </span>
                    <span className="text-xs text-ink-muted">
                      {activeStep ? `Step ${activeStep.index} of ${session?.steps.length}` : "Status"}
                    </span>
                    {(selectedStepIndex !== null && selectedStepIndex !== session?.current_index) && (
                      <button
                        type="button"
                        onClick={() => setSelectedStepIndex(null)}
                        className="text-[11px] text-chip-indigo-text hover:underline ml-2"
                      >
                        (Return to active step)
                      </button>
                    )}
                  </div>
                  {loading && <Loader2 className="h-4 w-4 animate-spin text-chip-indigo-text" />}
                </div>

                {/* Content Body / Rendered Markdown */}
                <div className="space-y-3 text-xs text-ink font-sans leading-relaxed">
                  {/* Priority 1: Interactive Prompts (only if on CURRENT executing step) */}
                  {(selectedStepIndex === null || selectedStepIndex === session?.current_index) && session?.status === "waiting_notify" && session.notify_message && (
                    <div className="space-y-2">
                      <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Notification Message:</p>
                      <div className="rounded-lg border border-line bg-surface-strong p-4 text-ink">
                        <MarkdownMessage text={session.notify_message} />
                      </div>
                      {interactiveCommandBox}
                    </div>
                  )}

                  {(selectedStepIndex === null || selectedStepIndex === session?.current_index) && session?.status === "waiting_notice" && session.notice_message && (
                    <div className="space-y-2">
                      <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Notice:</p>
                      <div className="rounded-lg border border-line bg-surface-strong p-4 text-ink">
                        <MarkdownMessage text={session.notice_message} />
                      </div>
                      {interactiveCommandBox}
                      <p className="text-[11px] text-ink-faint">The command will run when you continue.</p>
                    </div>
                  )}

                  {(selectedStepIndex === null || selectedStepIndex === session?.current_index) && session?.status === "waiting_ask" && session.ask_prompt && (
                    <div className="space-y-2">
                      {session.ask_message && (
                        <div className="rounded-lg border border-line bg-surface-strong p-4 text-ink">
                          <MarkdownMessage text={session.ask_message} />
                        </div>
                      )}
                      <p className="text-[11px] font-medium uppercase tracking-wider text-status-warning-text">Confirmation Prompt:</p>
                      <div className="rounded-lg border border-status-warning-border bg-status-warning-bg p-4 text-sm font-medium text-ink">
                        {session.ask_prompt}
                      </div>
                      {interactiveCommandBox}
                    </div>
                  )}

                  {/* Priority 2: Full-screen completion banner (only if NO step is specifically being inspected) */}
                  {isFinished && selectedStepIndex === null && (
                    <div className={`rounded-xl border p-8 text-center space-y-4 ${
                      session?.status === "completed"
                        ? "border-status-success-border bg-status-success-bg text-status-success-text"
                        : "border-status-danger-border bg-status-danger-bg text-status-danger-text"
                    }`}>
                      <div className="inline-flex h-12 w-12 items-center justify-center rounded-full bg-surface/50 mx-auto">
                        {session?.status === "completed" ? (
                          <CheckCircle2 className="h-6 w-6 text-status-success-text" />
                        ) : (
                          <AlertCircle className="h-6 w-6 text-status-danger-text" />
                        )}
                      </div>
                      <div className="space-y-1">
                        <h3 className="text-base font-bold">
                          {session?.status === "completed" ? "Workflow Finished" : "Workflow Terminated"}
                        </h3>
                        <p className="text-xs text-ink-secondary max-w-md mx-auto">
                          {session?.final_message || "The launch sequence has ended."}
                        </p>
                      </div>
                      <div className="pt-2">
                        <button
                          type="button"
                          onClick={onClose}
                          className="btn btn-primary px-8 py-2.5 font-bold shadow-lg"
                        >
                          Close Engine Runner
                        </button>
                      </div>
                    </div>
                  )}

                  {/* Command output of the last executed step, below the banner */}
                  {isFinished && selectedStepIndex === null && session?.last_output && (
                    <div className="space-y-2">
                      <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">
                        Command Output:
                      </p>
                      <div className="relative">
                        <CopyButton text={session.last_output} />
                        <pre className="max-h-48 overflow-y-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-surface-strong p-4 font-mono text-xs text-ink">
                          {session.last_output}
                        </pre>
                      </div>
                    </div>
                  )}

                  {/* Priority 3: General content display for inspected or non-prompting current step */}
                  {!sessionGone &&
                   !(isFinished && selectedStepIndex === null) &&
                   !((selectedStepIndex === null || selectedStepIndex === session?.current_index) && (session?.status === "waiting_notify" || session?.status === "waiting_ask" || session?.status === "waiting_notice")) && (
                    <div className="space-y-4">
                      {activeStep?.message && (
                        <div className="space-y-2">
                          <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Message:</p>
                          <div className="rounded-lg border border-line bg-surface-strong p-4 text-xs text-ink">
                            <MarkdownMessage text={activeStep.message} />
                          </div>
                        </div>
                      )}

                      <div className="space-y-2">
                        <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Command:</p>
                        <div className="relative rounded-lg border border-line bg-surface-strong p-4 font-mono text-xs text-ink leading-relaxed">
                          {activeStep?.command ? (
                            <>
                              <CopyButton text={activeStep.command} />
                              <span className="block pr-8">{activeStep.command}</span>
                            </>
                          ) : (
                            "Waiting..."
                          )}
                        </div>
                      </div>

                      {activeStep?.output && (
                        <div className="space-y-2">
                          <p className="text-[11px] font-medium uppercase tracking-wider text-ink-muted">Output:</p>
                          <div className="relative">
                            <CopyButton text={activeStep.output} />
                            <pre className="max-h-48 overflow-y-auto whitespace-pre-wrap break-words rounded-lg border border-line bg-surface-strong p-4 font-mono text-xs text-ink">
                              {activeStep.output}
                            </pre>
                          </div>
                        </div>
                      )}

                      {activeStep?.ask && (
                        <div className="rounded-lg border border-status-warning-border bg-status-warning-bg p-3 text-xs text-status-warning-text">
                          <span className="font-semibold">Workflow Guard:</span> {activeStep.ask}
                        </div>
                      )}

                      {activeStep?.note && (
                        <div className="rounded-lg border border-line bg-surface-strong p-3 text-xs text-ink-muted italic">
                          <span className="font-semibold text-ink-secondary not-italic uppercase text-[10px]">Log:</span> {activeStep.note}
                        </div>
                      )}
                    </div>
                  )}
                </div>
              </div>
              </div>
            </div>

            {/* Error / recovery strip: pinned above the footer so errors are
                visible without scrolling (#75 layout, #79 acceptance). */}
            {(error || sessionGone) && (
              <div className="shrink-0 px-6 pt-3">
                <div className="flex items-start gap-2 rounded-lg border border-status-danger-border bg-status-danger-bg p-3 text-xs text-status-danger-text">
                  <AlertCircle className="mt-0.5 h-4 w-4 shrink-0" />
                  <div className="min-w-0 flex-1 space-y-1.5">
                    <p>
                      {sessionGone
                        ? "Workflow session on the server has expired or ended."
                        : error}
                    </p>
                    {sessionGone ? (
                      <div className="space-y-2">
                        {error && (
                          <details className="text-ink-muted">
                            <summary className="cursor-pointer select-none text-[11px] underline">
                              Raw error (for bug reports)
                            </summary>
                            <pre className="mt-1 overflow-x-auto whitespace-pre-wrap break-words font-mono text-[11px]">
                              {error}
                            </pre>
                          </details>
                        )}
                        <div className="flex items-center gap-2">
                          <button
                            type="button"
                            onClick={handleRestart}
                            className="btn btn-primary px-4 py-1.5 text-xs font-semibold"
                          >
                            Restart workflow
                          </button>
                          <button
                            type="button"
                            onClick={handleClose}
                            className="btn rounded-md border-line bg-surface px-4 py-1.5 text-xs"
                          >
                            Close
                          </button>
                        </div>
                      </div>
                    ) : null}
                  </div>
                </div>
              </div>
            )}

            {/* Bottom Action Area (Ask Callbacks / Dismiss) */}
            <div className="shrink-0 px-6 pt-4 pb-4 border-t border-line flex items-center justify-between bg-app">
              {/* Live region (#80): status / prompt transitions are announced
                  without moving focus. */}
              <div className="text-xs text-ink-muted" aria-live="polite">
                {sessionGone
                  ? "Session unavailable — restart or close above."
                  : session?.status === "waiting_ask" && (selectedStepIndex === null || selectedStepIndex === session.current_index)
                  ? "Action required to proceed:"
                  : session?.status === "waiting_notify" && (selectedStepIndex === null || selectedStepIndex === session.current_index)
                  ? "Acknowledge message to proceed:"
                  : session?.status === "waiting_notice" && (selectedStepIndex === null || selectedStepIndex === session.current_index)
                  ? "Continue to run the command:"
                  : isFinished
                  ? "Session terminated."
                  : "Step in progress..."}
              </div>

              <div className="flex items-center gap-2">
                {!sessionGone && session?.status === "waiting_notice" && (selectedStepIndex === null || selectedStepIndex === session.current_index) && (
                  <button
                    type="button"
                    ref={primaryActionRef}
                    disabled={loading}
                    onClick={() => handleRespond("ack")}
                    className="btn btn-primary px-5 py-2 font-semibold shadow-sm"
                  >
                    Run Command
                    <KeyHint label="↵" />
                  </button>
                )}

                {!sessionGone && session?.status === "waiting_notify" && (selectedStepIndex === null || selectedStepIndex === session.current_index) && (
                  <button
                    type="button"
                    ref={primaryActionRef}
                    disabled={loading}
                    onClick={() => handleRespond("ack")}
                    className="btn btn-primary px-5 py-2 font-semibold shadow-sm"
                  >
                    Continue Workflow
                    <KeyHint label="↵" />
                  </button>
                )}

                {!sessionGone && session?.status === "waiting_ask" && (selectedStepIndex === null || selectedStepIndex === session.current_index) && (
                  <>
                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => handleRespond("no")}
                      className="btn rounded-md border-line bg-surface px-4 py-2 text-status-danger-text hover:bg-status-danger-bg"
                    >
                      Abort Launch
                      <KeyHint label="N" />
                    </button>
                    <button
                      type="button"
                      disabled={loading}
                      onClick={() => handleRespond("skip")}
                      className="btn rounded-md border-line bg-surface px-4 py-2 text-status-warning-text hover:bg-status-warning-bg"
                    >
                      Skip Step
                      <KeyHint label="S" />
                    </button>
                    <button
                      type="button"
                      ref={primaryActionRef}
                      disabled={loading}
                      onClick={() => handleRespond("yes")}
                      className="btn btn-primary px-5 py-2 font-semibold shadow-sm"
                    >
                      Execute Step
                      <KeyHint label="Y" />
                    </button>
                  </>
                )}

                {isFinished && (
                  <button
                    type="button"
                    ref={primaryActionRef}
                    onClick={onClose}
                    className="btn btn-primary px-5 py-2 font-semibold shadow-sm"
                  >
                    Close Runner
                  </button>
                )}
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
