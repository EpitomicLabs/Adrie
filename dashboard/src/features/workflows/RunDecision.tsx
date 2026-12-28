// What a waiting run asks a person (DESIGN §8.4): the evidence, then the decision.
import { Check } from "lucide-react";
import { useId, useState } from "react";

import type { WorkflowSummary } from "@/api/control-plane";
import { Button } from "@/components/ui/button";
import { PlainButton } from "@/components/ui/plain";
import { useLocale } from "@/lib/locale";

/** The parts of a source report the decision counts. */
export type SourceReport = {
  post?: { owner_handle?: string };
  media?: unknown[];
  comments?: { card?: unknown }[];
};

export function RunDecision({ approval, report, cardSrc, busy, onDecide }: {
  approval: NonNullable<WorkflowSummary["approval"]>;
  report: SourceReport | null;
  /** The real post card, or null when the run did not capture one. */
  cardSrc: string | null;
  busy: boolean;
  onDecide: (decision: "approve" | "reject", choices?: string[]) => void;
}) {
  const { t } = useLocale();
  const id = useId();
  const [selected, setSelected] = useState<string[]>([]);
  const subject = approval.kind === "choose_subject";
  const facts: [string, string | number | undefined][] = [
    [t("approval.media"), report?.media?.length],
    [t("approval.comments"), report?.comments?.length],
    [t("approval.commentCards"), report?.comments?.filter((comment) => comment.card).length],
    [t("approval.creator"), report?.post?.owner_handle ? `@${report.post.owner_handle}` : undefined],
  ];
  return (
    <section aria-labelledby={id} className="flex min-w-0 flex-col gap-4">
      <h3 id={id} className="text-sm/5 font-semibold text-ink">{t(subject ? "approval.subjectTitle" : "approval.title")}</h3>
      {subject && <p>{t("approval.subjectHint")}</p>}
      {subject ? (
        <ul className="flex flex-wrap gap-2">
          {(approval.choices ?? []).map((choice) => (
            <li key={choice.choice_id}>
              <PlainButton
                type="button"
                disabled={busy}
                aria-label={t("approval.subjectSeconds", { n: choice.seconds })}
                aria-pressed={selected.includes(choice.choice_id)}
                onClick={() => setSelected((ids) => ids.includes(choice.choice_id)
                  ? ids.filter((id) => id !== choice.choice_id)
                  : [...ids, choice.choice_id])}
                className="relative flex flex-col items-center gap-1.5 rounded-lg border border-hairline bg-surface p-2 hover:bg-raised disabled:opacity-50 aria-pressed:border-copper aria-pressed:bg-raised"
              >
                {selected.includes(choice.choice_id) && (
                  <span aria-hidden="true" className="absolute top-3 right-3 rounded-full bg-primary p-1 text-primary-foreground"><Check className="size-3.5" /></span>
                )}
                <img src={choice.image} alt="" className="size-24 rounded-md bg-well object-cover" />
                <span>{t("approval.subjectSeconds", { n: choice.seconds })}</span>
              </PlainButton>
            </li>
          ))}
        </ul>
      ) : (
        <div className="grid items-start gap-4 sm:grid-cols-[minmax(0,15rem)_minmax(0,20rem)] sm:gap-6">
          {cardSrc ? (
            <img src={cardSrc} alt={t("results.card.post")} className="max-h-72 max-w-full max-sm:max-h-44 rounded-lg border border-hairline bg-well object-contain" />
          ) : (
            <div className="grid h-32 place-items-center rounded-lg border border-dashed border-hairline bg-well text-faint">{t("results.notCaptured")}</div>
          )}
          <dl className="text-[13px]/5">
            {facts.map(([label, value]) => (
              <div key={label} className="flex justify-between gap-4 border-hairline py-2 not-last:border-b">
                <dt>{label}</dt>
                <dd className="min-w-0 truncate text-ink tabular-nums">{value ?? "–"}</dd>
              </div>
            ))}
          </dl>
        </div>
      )}
      <div className="flex flex-wrap items-center gap-2">
        {subject ? (
          <Button disabled={busy || !selected.length} onClick={() => onDecide("approve", selected)}>
            {t("approval.subjectUse")}
          </Button>
        ) : (
          <Button disabled={busy} onClick={() => onDecide("approve")}>{t("approval.approve")}</Button>
        )}
        {(subject || approval.allowed_decisions.includes("reject")) && (
          <Button variant="outline" disabled={busy} onClick={() => onDecide("reject")}>{t(subject ? "approval.subjectNone" : "approval.stop")}</Button>
        )}
        {!subject && <span className="max-sm:basis-full sm:ml-1">{t("approval.kept")}</span>}
      </div>
    </section>
  );
}
