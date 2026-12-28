// The sentence a run-progress step reads as (run-progress spec §5, restyle R1).
import type { components } from "@/api/generated/control-plane";

import { messages, translate, type Locale, type MessageKey } from "./i18n";
import { PLATFORM_NAMES } from "./platforms";

type WorkflowStep = components["schemas"]["WorkflowStep"];
type Step = Pick<WorkflowStep, "code" | "stage" | "total" | "params">;

function known(key: string): key is MessageKey {
  return key in messages.en;
}

/** Something a person should know about, even when the run went on: a warning, an error, or a stage that came back empty. */
export function isProblem(step: Pick<WorkflowStep, "kind" | "code" | "params">): boolean {
  return (
    step.kind === "warning" ||
    step.kind === "error" ||
    (step.code === "attribution.verdict" && step.params?.verdict === "unresolved") ||
    (step.code === "footage.keep_clips" && step.params?.count === 0)
  );
}

/** A run's problems, each once: a retry that did better clears the empty result before it. */
export function runProblems(steps: WorkflowStep[]): WorkflowStep[] {
  const found = new Map<string, WorkflowStep>();
  for (const step of steps) {
    const key = `${step.code} ${step.params?.platform ?? step.params?.reason ?? ""}`;
    if (isProblem(step)) found.set(key, step);
    else found.delete(key);
  }
  return [...found.values()];
}

/**
 * The step's sentence in this language: ongoing for the step a stage is on, or `done` in the
 * past tense once the log has moved past it. The verdict picks its own sentence, and so does the
 * reason the post's own videos were left out for, when it has one; a code this
 * dashboard does not know yet reads as its stage's label, so a newer backend never breaks it.
 */
export function stepText(locale: Locale, step: Step, done = false): string {
  const params = step.params ?? {};
  const verdict = step.code === "attribution.verdict" ? `.${params.verdict}` : "";
  const none = step.code === "footage.keep_clips" && params.count === 0 ? ".none" : "";
  const reasoned = `step.${step.code}.${params.reason}`;
  const base = known(reasoned) ? reasoned : `step.${step.code}${verdict}${none}`;
  const key = done && known(`${base}.done`) ? `${base}.done` : base;
  if (known(key)) {
    const platform = String(params.platform ?? "");
    return translate(locale, key, {
      ...params,
      platform: PLATFORM_NAMES[platform] ?? platform,
      total: step.total ?? "",
    });
  }
  const stage = `stage.${step.stage}`;
  return known(stage) ? translate(locale, stage) : step.stage;
}
