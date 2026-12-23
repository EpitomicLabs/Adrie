// The run's stages as a pipeline, each opening to its steps (ReUI c-timeline-6).
import { afterEach, expect, test } from "bun:test";
import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ComponentProps } from "react";

import type { WorkflowStep, WorkflowSummary } from "@/api/control-plane";
import { LocaleProvider } from "@/lib/locale";

import { RunTimeline } from "./RunTimeline";

afterEach(cleanup);

const step = (seq: number, code: string, over: Partial<WorkflowStep> = {}): WorkflowStep => ({
  seq,
  stage: code.split(".")[0],
  attempt: 1,
  at: "2026-10-25T14:05:10Z",
  kind: "info",
  code,
  ...over,
});
const at = (seconds: number) => new Date(Date.parse("2026-10-25T14:05:12Z") + seconds * 1_000);
const stages: WorkflowSummary["stages"] = [
  { id: "source", label: "Fetch the source", status: "completed", started_at: "2026-10-25T14:01:00Z", finished_at: "2026-10-25T14:03:24Z" },
  { id: "approval", label: "Your review", status: "skipped", skip_reason: "not_in_this_version" },
  { id: "footage", label: "Collect footage", status: "running", started_at: "2026-10-25T14:04:00Z" },
  { id: "assembly", label: "Build the content set", status: "queued" },
];
const timeline = (props: Partial<ComponentProps<typeof RunTimeline>>) => (
  <LocaleProvider serverLocale="en">
    <RunTimeline stages={stages} steps={[]} live now={at(0)} {...props} />
  </LocaleProvider>
);
const fetched = step(1, "source.fetch_post", { params: { platform: "x" } });
const screened = step(2, "footage.screen_clips", { kind: "progress", n: 6, total: 12 });
const stage = (name: string) => screen.getByRole("heading", { name }).closest("li")!;

test("each stage says its state and time, and the running one opens to its steps", async () => {
  render(timeline({ steps: [fetched, screened] }));
  expect(stage("Fetch the source").textContent).toContain("2m 24s");
  expect(stage("Your review").textContent).toContain("Not part of this run's version");
  expect(stage("Collect footage").textContent).toContain("1m 12s elapsed");
  expect(stage("Build the content set").textContent).toContain("Not started");

  expect(within(stage("Collect footage")).getByText("Screening the clips")).toBeDefined();
  expect(screen.queryByText("Fetched the post from X")).toBeNull();
  await userEvent.setup().click(within(stage("Fetch the source")).getByRole("button", { name: /1 step/ }));
  expect(within(stage("Fetch the source")).getByText("Fetched the post from X")).toBeDefined();
});

test("a finished stage that met a problem says so, and shows it when opened", async () => {
  render(timeline({ steps: [fetched, step(2, "source.login_wall", { kind: "warning" })], live: false }));
  expect(within(stage("Fetch the source")).getByText("1 problem")).toBeDefined();
  // The page's summary already names it; an open list would push the running stage out of view.
  expect(screen.queryByText(/asked for a sign-in/)).toBeNull();
  await userEvent.setup().click(within(stage("Fetch the source")).getByRole("button", { name: /2 steps/ }));
  expect(within(stage("Fetch the source")).getByText(/asked for a sign-in/)).toBeDefined();
  expect(within(stage("Collect footage")).queryByText(/problem/)).toBeNull();
});

test("what a person opened or closed stays that way when new steps arrive", async () => {
  const view = render(timeline({ steps: [screened] }));
  await userEvent.setup().click(within(stage("Collect footage")).getByRole("button", { name: /1 step/ }));
  view.rerender(timeline({ steps: [screened, step(3, "footage.screen_clips")] }));
  expect(screen.queryByText("Screening the clips")).toBeNull();
});

test("only the last step of a live run spins", () => {
  const steps = [step(1, "footage.plan_queries", { params: { count: 2 } }), screened];
  const view = render(timeline({ steps }));
  const spinning = () => [...stage("Collect footage").querySelectorAll("ul li")].map((row) => Boolean(row.querySelector("[class*='animate-spin']")));
  expect(spinning()).toEqual([false, true]);
  view.rerender(timeline({ steps, live: false }));
  expect(spinning()).toEqual([false, false]);
});

test("a wait shows its countdown and drops it at zero", () => {
  const running = [{ ...stages[0], status: "running" as const, finished_at: null }];
  const wait = step(1, "source.page_gap", { kind: "wait", wait_until: "2026-10-25T14:05:42Z" });
  const view = render(timeline({ stages: running, steps: [wait] }));
  expect(screen.getByText("next in 30s")).toBeDefined();
  view.rerender(timeline({ stages: running, steps: [wait], now: at(30) }));
  expect(screen.queryByText(/next in/)).toBeNull();
});

test("the steps follow the newest until the person scrolls up", () => {
  const view = render(timeline({ steps: [screened] }));
  const log = screen.getByRole("group", { name: "Collect footage" });
  Object.defineProperty(log, "clientHeight", { value: 100, configurable: true });
  Object.defineProperty(log, "scrollHeight", { value: 500, configurable: true });
  view.rerender(timeline({ steps: [screened, step(3, "footage.screen_clips")] }));
  expect(log.scrollTop).toBe(500);

  log.scrollTop = 40;
  log.dispatchEvent(new Event("scroll"));
  view.rerender(timeline({ steps: [screened, step(3, "footage.screen_clips"), step(4, "footage.screen_clips")] }));
  expect(log.scrollTop).toBe(40);
});

test("a step that failed is not told as done", () => {
  render(timeline({ steps: [step(1, "footage.search_platforms", { kind: "error", params: { platform: "instagram" } })], live: false }));
  expect(screen.getByText("Searching Instagram")).toBeDefined();
  expect(screen.queryByText("Searched Instagram")).toBeNull();
});
