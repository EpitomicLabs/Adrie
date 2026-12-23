// The two answers a run owes at a glance: did it work, and did anything go wrong on the way.
// Composition: ReUI c-alert-17 (service status, stacked in a frame).
import { CircleCheck, CircleMinus, CircleX, Hourglass, LoaderCircle, TriangleAlert, type LucideIcon } from "lucide-react";
import type { ReactNode } from "react";

import type { WorkflowStep, WorkflowSummary } from "@/api/control-plane";
import { Alert, AlertAction, AlertDescription, AlertTitle } from "@/components/reui/alert";
import { Frame, FramePanel } from "@/components/reui/frame";
import { stageLabel } from "@/components/RunProgress";
import { useLocale } from "@/lib/locale";
import { runProblems, stepText } from "@/lib/steps";

type Row = { variant: "success" | "info" | "warning" | "destructive" | "default"; Icon: LucideIcon; title: string; text?: ReactNode; spin?: boolean };

export function RunOutcome({ summary, steps, detail, action }: {
  summary: WorkflowSummary;
  steps: WorkflowStep[];
  /** What the run made or kept, in one line. */
  detail?: string | null;
  /** The one thing to do about the run now: cancel it, or retry it. */
  action?: ReactNode;
}) {
  const { locale, t, plural } = useLocale();
  const { status, stages } = summary;
  const named = (state: string) => {
    const stage = stages.find((item) => item.status === state);
    return stage && stageLabel(t, stage);
  };

  // Why it stopped belongs under the headline, not in the list of things it met on the way.
  const reason = status === "failed" ? steps.findLast((step) => step.kind === "error") : undefined;
  const problems = runProblems(steps).filter((step) => step !== reason);

  let result: Row;
  if (status === "succeeded") {
    // An expired run lost its artifacts list, so a missing content set says nothing there.
    const made = summary.history_expired || summary.artifacts?.some((item) => item.kind === "content_set");
    result = made
      ? { variant: "success", Icon: CircleCheck, title: t("outcome.succeeded"), text: detail }
      : { variant: "warning", Icon: TriangleAlert, title: t("outcome.empty"), text: detail };
  } else if (status === "failed" && summary.failure?.code === "approval_rejected") {
    result = { variant: "default", Icon: CircleMinus, title: t("skip.approval_rejected"), text: detail };
  } else if (status === "failed") {
    const stage = named("failed");
    result = { variant: "destructive", Icon: CircleX, title: stage ? t("detail.failedStep", { stage }) : t("outcome.failed"), text: (
      <>
        {reason && <p>{stepText(locale, reason)}</p>}
        {!reason && problems.length === 0 && <p>{t("outcome.noReason")}</p>}
        {detail && <p>{detail}</p>}
      </>
    ) };
  } else if (status === "cancelled") {
    result = { variant: "default", Icon: CircleMinus, title: t("outcome.cancelled"), text: detail };
  } else if (status === "awaiting_approval") {
    result = { variant: "warning", Icon: Hourglass, title: t("outcome.waiting"), text: t("outcome.waitingText") };
  } else {
    const stage = named("running");
    const last = steps.at(-1);
    result = { variant: "info", Icon: LoaderCircle, spin: true, title: stage ? t("outcome.running", { stage }) : t("status.queued"), text: last && stepText(locale, last) };
  }

  const rows: Row[] = [result];
  // A failed run, or one without recorded steps, is no evidence of a clean one: say nothing then.
  if (problems.length > 0) {
    rows.push({
      variant: "warning",
      Icon: TriangleAlert,
      title: plural("outcome.problems", problems.length),
      text: (
        <ul className="list-disc ps-4">
          {problems.map((step) => (
            <li key={step.seq}>
              <span className="font-medium text-foreground">{stageLabel(t, { id: step.stage, label: step.stage })}</span>: {stepText(locale, step)}
            </li>
          ))}
        </ul>
      ),
    });
  } else if (steps.length > 0 && status !== "failed") {
    rows.push({ variant: "success", Icon: CircleCheck, title: t("outcome.noProblems") });
  }

  return (
    <section aria-label={t("outcome.label")}>
      <Frame stacked>
        {rows.map(({ variant, Icon, title, text, spin }, index) => (
          <FramePanel key={index} className="overflow-hidden p-0!">
            {/* Only a failure interrupts a screen reader; the page announces stage changes itself. */}
            <Alert variant={variant} role={variant === "destructive" ? "alert" : undefined} className="border-0 bg-transparent shadow-none">
              <Icon aria-hidden="true" className={spin ? "motion-safe:animate-spin" : undefined} />
              <AlertTitle>{title}</AlertTitle>
              {text && <AlertDescription>{text}</AlertDescription>}
              {index === 0 && action && <AlertAction>{action}</AlertAction>}
            </Alert>
          </FramePanel>
        ))}
      </Frame>
    </section>
  );
}
