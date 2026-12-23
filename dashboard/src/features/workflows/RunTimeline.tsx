// The run's plan as a pipeline: every stage with its state and time, opening to its steps
// (DESIGN §7.1-7.4). Composition: ReUI c-timeline-6 (pipeline steps).
import { Check, ChevronRight, Circle, Hourglass, Minus, TriangleAlert, X } from "lucide-react";
import { useEffect, useRef, useState, type ReactNode } from "react";

import type { WorkflowStep, WorkflowSummary } from "@/api/control-plane";
import { Badge, type BadgeProps } from "@/components/reui/badge";
import { Frame, FrameHeader, FramePanel } from "@/components/reui/frame";
import {
  Timeline,
  TimelineContent,
  TimelineHeader,
  TimelineIndicator,
  TimelineItem,
  TimelineSeparator,
  TimelineTitle,
} from "@/components/reui/timeline";
import { stageLabel, stageLine, stageTime, StepRow } from "@/components/RunProgress";
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible";
import { Spinner } from "@/components/ui/spinner";
import { useLocale } from "@/lib/locale";
import { runProblems } from "@/lib/steps";
import { cn } from "@/lib/utils";

type Stage = WorkflowSummary["stages"][number];

const BADGE: Record<Stage["status"], BadgeProps["variant"]> = {
  completed: "success-light",
  running: "info-light",
  waiting: "warning-light",
  failed: "destructive-light",
  queued: "outline",
  skipped: "outline",
  cancelled: "outline",
};

function StatusIcon({ status }: { status: Stage["status"] }) {
  if (status === "completed") return <Check className="size-3.5" />;
  if (status === "running") return <Spinner className="size-3.5" />;
  if (status === "waiting") return <Hourglass className="size-3.5" />;
  if (status === "failed") return <X className="size-3.5" />;
  if (status === "skipped" || status === "cancelled") return <Minus className="size-3.5" />;
  return <Circle className="size-3.5" />;
}

export function RunTimeline({ stages, steps, now, live, slot }: {
  stages: Stage[];
  steps: WorkflowStep[];
  now: Date;
  /** The run is still working: its last step is the current one. */
  live: boolean;
  /** What opens inside one stage: the decision a waiting stage holds. */
  slot?: { stageId: string; content: ReactNode };
}) {
  const { locale, t, plural, duration } = useLocale();
  // A stage opens by itself while it runs, waits or has failed; what a person opened or closed wins.
  const [toggled, setToggled] = useState<Record<string, boolean>>({});
  const last = steps.at(-1);
  return (
    <Timeline className="ps-2" render={<ol aria-label={t("stage.progress")} />}>
      {stages.map((stage, index) => {
        const own = steps.filter((step) => step.stage === stage.id);
        const problems = runProblems(own).length;
        const decision = slot?.stageId === stage.id ? slot.content : null;
        const active = stage.status === "running" || stage.status === "waiting";
        const open = toggled[stage.id] ?? (active || stage.status === "failed");
        return (
          <TimelineItem
            key={stage.id}
            step={index + 1}
            // Each node fills from its own stage: a run can skip one and still finish the next.
            data-completed={stage.status === "completed" || undefined}
            render={<li />}
            className="ms-10 pb-10 last:pb-0"
          >
            <TimelineHeader>
              <TimelineSeparator className="group-data-[orientation=vertical]/timeline:-left-7 group-data-[orientation=vertical]/timeline:h-[calc(100%-1.5rem-0.25rem)] group-data-[orientation=vertical]/timeline:translate-y-7" />
              <div className="flex flex-wrap items-center gap-2">
                <TimelineTitle className="text-sm font-semibold text-foreground">{stageLabel(t, stage)}</TimelineTitle>
                <Badge variant={BADGE[stage.status]} size="sm">{stageTime(t, duration, stage, now) ?? t(`status.${stage.status === "completed" ? "succeeded" : stage.status}`)}</Badge>
                {problems > 0 && (
                  <Badge variant="warning-light" size="sm">
                    <TriangleAlert aria-hidden="true" />
                    {plural("outcome.problems", problems)}
                  </Badge>
                )}
              </div>
              <TimelineIndicator
                className={cn(
                  "flex size-6 items-center justify-center border-none bg-muted text-muted-foreground group-data-completed/timeline-item:bg-primary group-data-completed/timeline-item:text-primary-foreground group-data-[orientation=vertical]/timeline:-left-7",
                  active && "ring-2 ring-primary/20",
                )}
              >
                <StatusIcon status={stage.status} />
              </TimelineIndicator>
            </TimelineHeader>
            <TimelineContent className="mt-2">
              {own.length === 0 && !decision && stage.status !== "running" ? (
                stageLine(locale, t, stage)
              ) : (
                <Frame stacked dense spacing="sm">
                  <Collapsible open={open} onOpenChange={(next) => setToggled((current) => ({ ...current, [stage.id]: next }))} className="group/collapsible">
                    <CollapsibleTrigger className="flex w-full">
                      <FrameHeader className="flex grow flex-row items-center justify-between gap-2">
                        <span className="text-xs font-medium text-muted-foreground">
                          {own.length > 0 ? plural("detail.steps", own.length) : stageLine(locale, t, stage)}
                        </span>
                        <ChevronRight aria-hidden="true" className="size-4 text-muted-foreground transition-transform duration-200 group-data-open/collapsible:rotate-90" />
                      </FrameHeader>
                    </CollapsibleTrigger>
                    <CollapsibleContent>
                      {decision && <FramePanel>{decision}</FramePanel>}
                      {(own.length > 0 || !decision) && (
                        <FramePanel className="overflow-hidden p-0!">
                          <StageSteps label={stageLabel(t, stage)} steps={own} now={now} current={live ? last?.seq : undefined} />
                        </FramePanel>
                      )}
                    </CollapsibleContent>
                  </Collapsible>
                </Frame>
              )}
            </TimelineContent>
          </TimelineItem>
        );
      })}
    </Timeline>
  );
}

/** One stage's steps in order. The list is capped, so it keeps the newest in view until the person scrolls away from it. */
function StageSteps({ label, steps, now, current }: { label: string; steps: WorkflowStep[]; now: Date; current?: number }) {
  const { t } = useLocale();
  const log = useRef<HTMLDivElement>(null);
  const following = useRef(true);
  useEffect(() => {
    if (following.current && log.current) log.current.scrollTop = log.current.scrollHeight;
  }, [steps.length]);
  return (
    <div
      ref={log}
      tabIndex={0}
      role="group"
      aria-label={label}
      onScroll={({ currentTarget: box }) => { following.current = box.scrollHeight - box.scrollTop - box.clientHeight < 24; }}
      className="max-h-[440px] overflow-y-auto py-1 focus-visible:-outline-offset-2"
    >
      {steps.length === 0 ? (
        <p className="px-4 py-1.5 text-[13px]">{t("detail.emptyLog")}</p>
      ) : (
        <ul>{steps.map((step) => <StepRow key={step.seq} step={step} now={now} current={step.seq === current} />)}</ul>
      )}
    </div>
  );
}
