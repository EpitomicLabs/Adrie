// Did the run succeed, and did anything go wrong on the way (ReUI c-alert-17)?
import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen, within } from "@testing-library/react";

import type { WorkflowStep, WorkflowSummary } from "@/api/control-plane";
import { LocaleProvider } from "@/lib/locale";

import { RunOutcome } from "./RunOutcome";

afterEach(cleanup);

const step = (seq: number, code: string, over: Partial<WorkflowStep> = {}): WorkflowStep => ({
  seq, stage: code.split(".")[0], attempt: 1, at: "2026-10-25T14:05:10Z", kind: "info", code, ...over,
});
const clean = [step(1, "source.read_link"), step(2, "footage.keep_clips", { params: { count: 2 } })];
const xDown = step(3, "footage.search_failed", { kind: "warning", n: 3, total: 3, params: { platform: "x" } });

function outcome(over: Partial<WorkflowSummary>, steps: WorkflowStep[], locale: "en" | "id" = "en") {
  const summary: WorkflowSummary = {
    workflow_id: "wf_1", status: "succeeded", created_at: "2026-10-25T14:00:00Z", updated_at: "2026-10-25T14:08:12Z",
    source: { display_url: "https://x.com/a/status/1", platform: "x" },
    stages: [{ id: "footage", label: "Collect footage", status: "completed" }],
    artifacts: [{ artifact_id: "a", kind: "content_set", label: "Content set", media_type: "application/json", location: "reports/wf_1/c.json" }],
    ...over,
  };
  render(<LocaleProvider serverLocale={locale}><RunOutcome summary={summary} steps={steps} /></LocaleProvider>);
  return within(screen.getByRole("region", { name: locale === "en" ? "Run outcome" : "Hasil run" }));
}

test("a clean run says it succeeded and met no problems", () => {
  const view = outcome({}, clean);
  expect(view.getByText("The run succeeded")).toBeDefined();
  expect(view.getByText("No problems")).toBeDefined();
});

test("a run that succeeded without one platform says both, and names the platform", () => {
  const view = outcome({}, [...clean, { ...xDown, seq: 3 }, { ...xDown, seq: 9 }], "id");
  expect(view.getByText("Run berhasil")).toBeDefined();
  expect(view.getByText("1 kendala")).toBeDefined();  // X failed in both search rounds
  expect(view.getByText(/Kumpulkan footage/).closest("li")?.textContent).toContain("X tidak menjawab");
});

test("no footage and no original count as problems, until a retry finds some", () => {
  const none = step(3, "footage.keep_clips", { params: { count: 0 } });
  expect(outcome({}, [none, step(4, "attribution.verdict", { params: { verdict: "unresolved" } })]).getByText("2 problems")).toBeDefined();
  cleanup();
  expect(outcome({}, [none, step(5, "footage.keep_clips", { params: { count: 2 } })]).getByText("No problems")).toBeDefined();
});

test("each reason the post's own videos were left out for is its own problem", () => {
  const unused = (seq: number, reason: string, count: number) => step(seq, "footage.own_video_unused", { kind: "warning", params: { reason, count } });
  const view = outcome({}, [...clean, unused(3, "subtitle", 2), unused(4, "unchecked", 1), unused(5, "unchecked", 1)], "id");
  expect(view.getByText("2 kendala")).toBeDefined();
  expect(view.getByText(/bersubtitle, jadi tidak dipakai: 2/)).toBeDefined();
  expect(view.getByText(/belum sempat diperiksa.*: 1/)).toBeDefined();
});

test("a story too vague to match any clip says so", () => {
  const view = outcome({}, [...clean, step(3, "footage.story_vague", { kind: "warning", params: { count: 37 } })], "id");
  expect(view.getByText("1 kendala")).toBeDefined();
  expect(view.getByText(/terlalu umum.*ditolak: 37/)).toBeDefined();
});

test("a running run names what it is doing and the problems so far", () => {
  const view = outcome({ status: "running", stages: [{ id: "footage", label: "Collect footage", status: "running" }] }, [...clean, xDown]);
  expect(view.getByText("Running: Collect footage")).toBeDefined();
  expect(view.getByText("1 problem")).toBeDefined();
});

test("a failed run says where, a stopped one says who stopped it, a cancelled one that it was", () => {
  const failed = [{ id: "assembly", label: "Build the content set", status: "failed" as const }];
  expect(outcome({ status: "failed", stages: failed }, clean).getByText("Build the content set failed")).toBeDefined();
  cleanup();
  const failure = { code: "approval_rejected", message: "Acquisition approval was rejected", retryable: false };
  expect(outcome({ status: "failed", failure }, clean).getByText("Stopped at your review")).toBeDefined();
  cleanup();
  expect(outcome({ status: "cancelled" }, clean).getByText("The run was cancelled")).toBeDefined();
});

test("a failed run says why, and never that it met no problems", () => {
  const failed = { status: "failed" as const, stages: [{ id: "attribution", label: "Find the original", status: "failed" as const }], failure: { code: "source_attribution_failed", message: "x", retryable: true } };
  const why = step(9, "attribution.vision_failed", { kind: "error" });
  let view = outcome(failed, [...clean, why], "id");
  expect(view.getByText("Cari yang asli gagal")).toBeDefined();
  expect(view.getByText("Model AI tidak memberi jawaban yang bisa dibaca")).toBeDefined();
  expect(view.queryByText(/kendala/)).toBeNull();  // the reason is already the headline's
  cleanup();
  view = outcome(failed, [...clean, xDown, why]);
  expect(view.getByText("1 problem")).toBeDefined();
  cleanup();
  view = outcome(failed, clean);  // a run from before the reason was recorded
  expect(view.getByText("This run did not record why it failed.")).toBeDefined();
  expect(view.queryByText("No problems")).toBeNull();
  cleanup();
  view = outcome(failed, [...clean, xDown]);  // the problem below may be the reason
  expect(view.queryByText("This run did not record why it failed.")).toBeNull();
  cleanup();
  view = outcome(failed, [step(1, "source.video_too_large", { kind: "error" })], "id");
  expect(view.getByText("Video terlalu panjang untuk diunduh. Pakai yang lebih pendek.")).toBeDefined();
});

test("a run that made nothing does not claim success", () => {
  const view = outcome({ artifacts: [] }, clean);
  expect(view.getByText("Finished without a content set")).toBeDefined();
  expect(view.queryByText("The run succeeded")).toBeNull();
});

test("a run whose steps are gone does not claim it met no problems", () => {
  expect(outcome({ history_expired: true }, []).queryByText("No problems")).toBeNull();
  cleanup();
  expect(outcome({}, []).queryByText("No problems")).toBeNull();
});
