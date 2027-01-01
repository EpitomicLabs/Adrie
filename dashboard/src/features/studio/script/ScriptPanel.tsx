import { Button } from "@/components/ui/button";
import { PlainInput, PlainTextarea } from "@/components/ui/plain";
import { Note } from "@/components/Note";
// Script mode (DESIGN §13.1, spec 2026-10-31): the narration's steps, the read-only approval
// with its TTS estimate, then the editable script with per-beat re-voice.
import { useId, useState } from "react";

import { StudioImportRequestError, type BeatName, type ControlPlaneClient, type NarrationDecision, type NarrationState } from "@/api/control-plane";
import { useLocale } from "@/lib/locale";
import type { MessageKey } from "@/lib/i18n";
import { cn } from "@/lib/utils";

import { EXPLAINED_REFUSALS } from "./NarrationStatus";
import { PeopleChoice } from "./PeopleChoice";
import { RevoiceConfirm } from "./RevoiceConfirm";

type Client = Pick<
  ControlPlaneClient,
  "decideNarration" | "editNarrationBeat" | "revoiceNarrationBeat" | "cancelNarration" | "restartNarration"
>;
type Props = {
  client: Client;
  projectId: string;
  documentId: string;
  state: NarrationState;
  onChange: (state: NarrationState) => void;
};

const STEPS = ["transcribing", "scripting", "awaiting_approval", "voicing", "writing"] as const;
const PROVIDER_NAMES: Record<string, string> = { elevenlabs: "ElevenLabs" };
// The beats scroll between a fixed header and footer, so the decision never leaves the screen.
const PANEL = "flex h-full min-h-0 flex-col text-sm";
const HEADER = "flex min-h-10 shrink-0 items-center border-b border-hairline px-4";
const BEATS = "flex min-h-0 flex-1 flex-col gap-4 overflow-y-auto p-4";
const FOOTER = "flex shrink-0 flex-col gap-3 border-t border-hairline p-4";

// An Eleven v4 audio tag such as [curious]: delivery, not a spoken word (spec 2026-11-24).
const AUDIO_TAG = /(\[[A-Za-z][A-Za-z ]{0,39}\])/;
const OPENING_MAX = 72;

/** Drop the opening sentence from the start of the first beat so it is not read twice. */
function stripOpening(text: string, opening: string): string {
  const trimmed = text.trimStart();
  const said = /[.!?…]$/.test(opening) ? opening : `${opening}.`;
  if (trimmed.startsWith(said)) return trimmed.slice(said.length).trimStart();
  if (trimmed.startsWith(opening)) return trimmed.slice(opening.length).trimStart();
  return text;
}

/** The beat's text with every word the evidence lacks underlined and its audio tags muted. */
function Marked({ text, unsupported }: { text: string; unsupported: string[] }) {
  const { t } = useLocale();
  const missing = new Set(unsupported);
  const parts = text.split(AUDIO_TAG).flatMap((segment) => (AUDIO_TAG.test(segment) ? [segment] : segment.split(/(\s+)/)));
  return (
    <>
      {parts.map((part, index) => {
        if (AUDIO_TAG.test(part)) {
          return (
            <span key={index} data-audio-tag="true" className="mx-0.5 rounded bg-well px-1 py-0.5 font-mono text-xs text-muted-ink">
              {part}
            </span>
          );
        }
        const bare = part.replace(/^[("'“‘]+|[)"'”’.,!?;:]+$/g, "");
        return bare && missing.has(bare) ? (
          <span key={index}>
            {part.slice(0, part.indexOf(bare))}
            <mark title={t("studio.narration.unsupported")} className="bg-transparent text-status-failed underline decoration-wavy">
              {bare}
            </mark>
            {part.slice(part.indexOf(bare) + bare.length)}
          </span>
        ) : (
          <span key={index}>{part}</span>
        );
      })}
    </>
  );
}

export function ScriptPanel({ client, projectId, documentId, state, onChange }: Props) {
  const { t, plural } = useLocale();
  const openingGroupId = useId();
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);
  const [lines, setLines] = useState<Record<string, string>>({});
  const [confirmRestart, setConfirmRestart] = useState(false);
  const [confirmRevoice, setConfirmRevoice] = useState<BeatName | null>(null);
  const [refusal, setRefusal] = useState<string | null>(null);
  const beatLabel = (beat: BeatName) => t(`studio.story.beat.${beat}` as MessageKey);
  const script = state.script;
  // Keyed on script content, not object identity: polling the same waiting script keeps the choice,
  // while a fresh script after reject resets it.
  const scriptKey = script
    ? `${state.workflow_id}:${script.opening ?? ""}:${(script.opening_choices ?? []).map((c) => c.text).join("\0")}:${script.beats.map((b) => b.text).join("\0")}`
    : state.workflow_id;
  const [openingState, setOpeningState] = useState<{ key: string; pick: number | "custom"; custom: string }>({
    key: scriptKey,
    pick: 0,
    custom: "",
  });
  const [facesState, setFacesState] = useState<{ key: string; picks: Record<string, number> }>({
    key: scriptKey,
    picks: {},
  });
  const activeOpening =
    openingState.key === scriptKey ? openingState : { key: scriptKey, pick: 0 as const, custom: "" };
  const activeFaces = facesState.key === scriptKey ? facesState.picks : {};

  const act = async (work: () => Promise<NarrationState | void>) => {
    setBusy(true);
    setRefusal(null);
    try {
      const next = await work();
      if (next) onChange(next);
    } catch (error) {
      setRefusal((error instanceof StudioImportRequestError && error.code) || "other");
    } finally {
      setBusy(false);
    }
  };

  if (state.status === "failed" || state.status === "cancelled") {
    return (
      <p role="status" className="p-4 text-sm text-muted-ink">
        {state.status === "failed"
          ? t("studio.narration.failed", { code: state.failure_code ?? "narration_failed" })
          : t("studio.narration.cancelled")}
      </p>
    );
  }

  const refusalNote = refusal ? (
    <Note tone="warning" role="alert" className="text-xs">
      {t(EXPLAINED_REFUSALS.has(refusal) ? (`studio.narration.refused.${refusal}` as MessageKey) : "studio.narration.refused.other")}
    </Note>
  ) : null;

  const cancel = (
    <Button
      variant="outline"
      size="sm"
      className="flex-1 self-start"
      disabled={busy}
      onClick={() => act(() => client.cancelNarration(projectId, documentId))}
    >
      {t("studio.narration.cancel")}
    </Button>
  );

  if (state.status !== "awaiting_approval" && state.status !== "completed") {
    return (
      <div className="flex flex-col gap-3 p-4">
      <ol aria-label={t("studio.narration.script")} className="flex flex-col gap-1 text-sm">
        {STEPS.map((step) => (
          <li key={step} aria-current={step === state.status ? "step" : undefined} className="text-muted-ink aria-[current=step]:font-semibold aria-[current=step]:text-ink">
            {t(`studio.narration.step.${step}` as MessageKey)}
          </li>
        ))}
      </ol>
      {cancel}
      </div>
    );
  }

  if (state.status === "awaiting_approval" && script) {
    const estimate = state.estimate;
    const opening = script.opening ?? null;
    const choices: { text: string; basis?: string[]; checked?: boolean }[] = opening
      ? script.opening_choices?.length
        ? script.opening_choices
        : [{ text: opening }]
      : [];
    const chosenOpening = opening
      ? activeOpening.pick === "custom"
        ? activeOpening.custom.trim()
        : (choices[activeOpening.pick]?.text ?? opening)
      : null;
    // The estimate was made with the script's own opening; the voice is paid per character.
    const characters = estimate ? estimate.characters + (chosenOpening || opening || "").length - (opening ?? "").length : 0;
    const customEmpty = Boolean(opening && activeOpening.pick === "custom" && !chosenOpening);
    const offeredFaces = state.people?.faces ? new Set(state.people.faces.map((face) => face.face_id)) : null;
    const offeredNames = state.people ? new Set(state.people.names) : null;
    const chosenPeople =
      offeredFaces && offeredNames
        ? Object.fromEntries(
            Object.entries(activeFaces).filter(([name, faceId]) => offeredNames.has(name) && offeredFaces.has(faceId)),
          )
        : {};
    const approveBody: NarrationDecision =
      opening && chosenOpening && chosenOpening !== opening
        ? { decision: "approve", note: null, opening: chosenOpening }
        : { decision: "approve", note: null };
    if (Object.keys(chosenPeople).length) approveBody.people = chosenPeople;
    return (
      <section aria-label={t("studio.narration.step.awaiting_approval")} className={PANEL}>
        <header className={HEADER}>
          <h2 className="font-semibold text-ink">{t("studio.narration.step.awaiting_approval")}</h2>
        </header>
        <div data-testid="script-beats" className={BEATS}>
          {opening ? (
            <fieldset className="flex flex-col gap-2">
              <legend id={openingGroupId} className="mb-1 text-xs font-medium text-muted-ink">
                {t("studio.narration.opening.title")}
              </legend>
              {script.accusation ? (
                <Note tone="warning" className="text-xs">
                  {t("studio.narration.opening.accusation")}
                </Note>
              ) : null}
              <div role="radiogroup" aria-labelledby={openingGroupId} className="flex flex-col gap-1.5">
                {choices.map((choice, index) => {
                  const selected = activeOpening.pick === index;
                  const noteId = `${openingGroupId}-basis-${index}`;
                  const subline =
                    choice.checked === false
                      ? t("studio.narration.opening.unchecked")
                      : choice.basis?.length
                        ? t("studio.narration.opening.basis", { basis: choice.basis.join(" · ") })
                        : null;
                  return (
                    <div
                      key={index}
                      className={cn(
                        "flex flex-col gap-1 rounded-lg border border-transparent px-2.5 py-2 hover:bg-raised has-focus-visible:outline-2 has-focus-visible:outline-copper",
                        selected && "border-hairline bg-raised",
                      )}
                    >
                      <label className="flex cursor-pointer items-start gap-2.5 text-sm text-ink">
                        <PlainInput
                          type="radio"
                          name={openingGroupId}
                          value={String(index)}
                          checked={selected}
                          aria-describedby={subline ? noteId : undefined}
                          onChange={() =>
                            setOpeningState({ key: scriptKey, pick: index, custom: activeOpening.custom })
                          }
                          className="mt-0.5 size-4 shrink-0 accent-[var(--copper)]"
                        />
                        <span className="min-w-0 flex-1">{choice.text}</span>
                      </label>
                      {subline ? (
                        <p id={noteId} className="pl-6.5 text-xs text-muted-ink">
                          {subline}
                        </p>
                      ) : null}
                    </div>
                  );
                })}
                <div
                  className={cn(
                    "flex flex-col gap-1.5 rounded-lg border border-transparent px-2.5 py-2 hover:bg-raised has-focus-visible:outline-2 has-focus-visible:outline-copper",
                    activeOpening.pick === "custom" && "border-hairline bg-raised",
                  )}
                >
                  <label className="flex cursor-pointer items-center gap-2.5 text-sm text-ink">
                    <PlainInput
                      type="radio"
                      name={openingGroupId}
                      value="custom"
                      checked={activeOpening.pick === "custom"}
                      onChange={() =>
                        setOpeningState({ key: scriptKey, pick: "custom", custom: activeOpening.custom })
                      }
                      className="size-4 shrink-0 accent-[var(--copper)]"
                    />
                    <span>{t("studio.narration.opening.custom")}</span>
                  </label>
                  <PlainInput
                    type="text"
                    aria-label={t("studio.narration.opening.custom")}
                    placeholder={t("studio.narration.opening.customPlaceholder")}
                    maxLength={OPENING_MAX}
                    value={activeOpening.custom}
                    onChange={(event) =>
                      setOpeningState({ key: scriptKey, pick: "custom", custom: event.target.value })
                    }
                    className="ml-6.5 rounded-md bg-well px-2.5 py-1.5 text-sm text-ink"
                  />
                </div>
              </div>
            </fieldset>
          ) : null}
          {script.disputed?.length ? (
            <Note tone="warning" className="text-xs">
              {t("studio.narration.disputed", { numbers: script.disputed.join(", ") })}
            </Note>
          ) : null}
          {script.beats.map((beat, index) => {
            const text = index === 0 && opening ? stripOpening(beat.text, opening) : beat.text;
            return (
              <article key={beat.beat} className="flex flex-col gap-1">
                <h3 className="text-xs font-medium text-muted-ink">{beatLabel(beat.beat)}</h3>
                {text ? (
                  <p className="text-ink">
                    <Marked text={text} unsupported={state.unsupported?.[beat.beat] ?? []} />
                  </p>
                ) : null}
                {(script.sfx_cues ?? [])
                  .filter((cue) => cue.beat === beat.beat)
                  .map((cue, cueIndex) => (
                    <p key={cueIndex} className="text-xs text-muted-ink">
                      {t("studio.narration.sfx")}: {cue.sfx_id} · {cue.moment}
                    </p>
                  ))}
              </article>
            );
          })}
          {state.people ? (
            <PeopleChoice
              people={state.people}
              value={chosenPeople}
              onChange={(picks) => setFacesState({ key: scriptKey, picks })}
            />
          ) : null}
          <label className="flex flex-col gap-1 text-xs text-muted-ink">
            {t("studio.narration.note")}
            <PlainTextarea value={note} maxLength={500} onChange={(event) => setNote(event.target.value)} className="rounded-md bg-well p-2 text-sm text-ink" />
          </label>
        </div>
        <div className={FOOTER}>
          {estimate ? (
            <p className="flex flex-col gap-0.5 text-xs text-muted-ink">
              <span>{t("studio.narration.estimate", { characters, provider: PROVIDER_NAMES[estimate.provider] ?? estimate.provider })}</span>
              <span className="text-faint">{estimate.usd == null ? t("studio.narration.unpriced") : t("studio.narration.price", { usd: ((estimate.usd * characters) / (estimate.characters || 1)).toFixed(4) })}</span>
            </p>
          ) : null}
          {state.people?.faces?.length ? (
            <p className="text-xs text-muted-ink">
              {t("studio.narration.people.count", { n: Object.keys(chosenPeople).length, total: state.people.names.length })}
            </p>
          ) : null}
          {refusalNote}
          <Button type="button" disabled={busy || customEmpty} size="sm"
            onClick={() => act(() => client.decideNarration(projectId, documentId, approveBody))}>
            {t("studio.narration.approve")}
          </Button>
          <div className="flex gap-2">
            <Button type="button" disabled={busy} variant="outline" size="sm" className="flex-1"
              onClick={() => act(async () => {
                const next = await client.decideNarration(projectId, documentId, { decision: "reject", note: note.trim() || null });
                setFacesState({ key: "", picks: {} });
                setOpeningState({ key: "", pick: 0, custom: "" });
                return next;
              })}>
              {t("studio.narration.reject")}
            </Button>
            {cancel}
          </div>
        </div>
      </section>
    );
  }

  // Completed: every line is editable; an edited line's voice is out of date until re-voiced.
  const stale = new Set(state.stale_beats ?? []);
  return (
    <section aria-label={t("studio.narration.script")} className={PANEL}>
      <div data-testid="script-beats" className={BEATS}>
      {stale.size > 0 ? <p className="text-xs text-copper">{plural("studio.narration.staleCount", stale.size)}</p> : null}
      {state.status === "completed" && state.failure_code ? (
        <p role="status" className="text-xs text-status-failed">{t("studio.narration.revoiceFailed", { code: state.failure_code })}</p>
      ) : null}
      {(script?.beats ?? []).map((beat) => (
        <article key={beat.beat} className="flex flex-col gap-1">
          <label className="flex flex-col gap-1 text-xs font-medium text-muted-ink">
            {beatLabel(beat.beat)}
            <PlainTextarea
              value={lines[beat.beat] ?? beat.text}
              maxLength={2000}
              onChange={(event) => setLines((current) => ({ ...current, [beat.beat]: event.target.value }))}
              // The whole line reads without scrolling inside its field.
              className="rounded-md bg-well p-2 text-sm font-normal text-ink [field-sizing:content]"
            />
          </label>
          <div className="flex flex-wrap items-center gap-2">
            <Button type="button" disabled={busy || !(lines[beat.beat] ?? "").trim()} variant="outline" size="sm"
              onClick={() => act(async () => {
                const updated = await client.editNarrationBeat(projectId, documentId, beat.beat, lines[beat.beat]!.trim());
                onChange({ ...state, script: updated, stale_beats: [...new Set([...stale, beat.beat])] });
              })}>
              {t("studio.narration.saveLine")}
            </Button>
            {stale.has(beat.beat) ? (
              <>
                <span className="text-xs text-copper">{t("studio.narration.stale")}</span>
                <Button type="button" disabled={busy} size="sm"
                  onClick={() => setConfirmRevoice(beat.beat)}>
                  {t("studio.narration.revoice")}
                </Button>
              </>
            ) : null}
          </div>
          {confirmRevoice === beat.beat ? (
            <RevoiceConfirm
              state={state}
              beats={[beat.beat]}
              busy={busy}
              onConfirm={() => {
                setConfirmRevoice(null);
                void act(() => client.revoiceNarrationBeat(projectId, documentId, beat.beat));
              }}
              onCancel={() => setConfirmRevoice(null)}
            />
          ) : null}
        </article>
      ))}
      </div>
      <div className={FOOTER}>
        {refusalNote}
        {/* A whole new script, approved again before any voice (operator, 2026-10-31). */}
        {confirmRestart ? (
          <div role="alert" className="flex flex-col gap-2 rounded-md bg-surface p-3 text-xs text-muted-ink">
            {t("studio.narration.restartWarning")}
            <div className="flex gap-2">
              <Button type="button" disabled={busy} size="sm"
                onClick={() => act(() => client.restartNarration(projectId, documentId))}>
                {t("studio.narration.restartConfirm")}
              </Button>
              <Button type="button" variant="outline" size="sm" onClick={() => setConfirmRestart(false)}>
                {t("common.cancel")}
              </Button>
            </div>
          </div>
        ) : (
          <Button type="button" variant="outline" size="sm"
            onClick={() => setConfirmRestart(true)}>
            {t("studio.narration.restart")}
          </Button>
        )}
      </div>
    </section>
  );
}
