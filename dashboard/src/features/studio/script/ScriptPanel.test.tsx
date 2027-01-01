/// <reference types="bun-types" />

import { afterEach, expect, mock, test } from "bun:test";
import { act, cleanup, fireEvent, screen } from "@testing-library/react";

import type { NarrationState } from "@/api/control-plane";
import { StudioImportRequestError } from "@/api/control-plane";
import { render } from "@/test-render";

import { revoiceCost } from "./RevoiceConfirm";
import { ScriptPanel } from "./ScriptPanel";

afterEach(cleanup);

const awaiting: NarrationState = {
  document_id: "edoc_1",
  workflow_id: "narration/edoc_1/1",
  status: "awaiting_approval",
  script: {
    beats: [
      { beat: "hook", text: "Kucing ini bikin heboh." },
      { beat: "main", text: "Kata Andi, ikan diambil." },
    ],
    sfx_cues: [{ sfx_id: "whoosh", beat: "main", moment: "comment_appear", word_index: null }],
  },
  estimate: { characters: 48, provider: "elevenlabs", voice_id: "plgK", usd: null },
  unsupported: { main: ["Andi"] },
  stale_beats: [],
  failure_code: null,
};

function client(overrides: Record<string, unknown> = {}) {
  return {
    startNarration: mock(async () => ({ ...awaiting, status: "transcribing", script: null }) as NarrationState),
    decideNarration: mock(async () => awaiting),
    editNarrationBeat: mock(async () => awaiting.script!),
    revoiceNarrationBeat: mock(async () => awaiting),
    cancelNarration: mock(async () => ({ ...awaiting, status: "cancelled" }) as NarrationState),
    restartNarration: mock(async () => ({ ...awaiting, status: "transcribing", script: null }) as NarrationState),
    ...overrides,
  };
}

test("the approval shows the script read-only with the estimate and the unsupported words", async () => {
  const api = client();
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={awaiting} onChange={() => {}} />);

  expect(screen.queryByText("Who is who?")).toBeNull();
  expect(screen.queryByRole("textbox", { name: /Hook/ })).toBeNull();
  expect(screen.getByText("About 48 characters · ElevenLabs")).toBeTruthy();
  expect(screen.getByText("No price set yet")).toBeTruthy();
  expect(screen.queryByText(/plgK/)).toBeNull();
  expect(screen.getByTitle("Not found in the evidence").textContent).toBe("Andi");
  expect(screen.getByText(/whoosh/)).toBeTruthy();

  fireEvent.change(screen.getByLabelText("Note for the next script (optional)"), { target: { value: "Hook kurang tajam" } });
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Reject" })));
  expect(api.decideNarration).toHaveBeenCalledWith("p", "edoc_1", { decision: "reject", note: "Hook kurang tajam" });
});

test("the decision stays in view: the beats scroll, the buttons sit below them", () => {
  // Stage1, 2026-11-05: on a four-beat script Approve lay under the fold of one scrolling column.
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={awaiting} onChange={() => {}} />);

  const beats = screen.getByTestId("script-beats");
  expect(beats.textContent).toContain("Kucing ini bikin heboh.");
  expect(beats.contains(screen.getByRole("button", { name: "Approve and voice" }))).toBe(false);
});

test("a finished script recreates from below its beats", () => {
  const completed: NarrationState = { ...awaiting, status: "completed" };
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={completed} onChange={() => {}} />);

  expect(screen.getByTestId("script-beats").contains(screen.getByRole("button", { name: "Recreate narration" }))).toBe(false);
});

test("approving sends one decision", async () => {
  const api = client();
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={awaiting} onChange={() => {}} />);
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Approve and voice" })));
  expect(api.decideNarration).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null });
});

test("a completed script is editable and a stale beat can be re-voiced", async () => {
  const api = client();
  const completed: NarrationState = { ...awaiting, status: "completed", stale_beats: ["main"] };
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={completed} onChange={() => {}} />);

  expect(screen.getByText("1 beat out of date")).toBeTruthy();
  fireEvent.change(screen.getByRole("textbox", { name: "Hook" }), { target: { value: "Baru" } });
  await act(async () => fireEvent.click(screen.getAllByRole("button", { name: "Save line" })[0]!));
  expect(api.editNarrationBeat).toHaveBeenCalledWith("p", "edoc_1", "hook", "Baru");
  fireEvent.click(screen.getByRole("button", { name: "Re-voice" }));
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Yes, re-voice 1 beats" })));
  expect(api.revoiceNarrationBeat).toHaveBeenCalledWith("p", "edoc_1", "main");
});

test("re-voicing one beat shows its characters and price first, and spends nothing until confirmed", () => {
  // Every re-voice is a paid ElevenLabs call (operator, 2026-11-01): the cost shows before any voice.
  const api = client();
  const priced: NarrationState = {
    ...awaiting,
    status: "completed",
    stale_beats: ["main"],
    estimate: { characters: 48, provider: "elevenlabs", voice_id: "plgK", usd: 0.48 },
  };
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={priced} onChange={() => {}} />);

  fireEvent.click(screen.getByRole("button", { name: "Re-voice" }));
  // "Kata Andi, ikan diambil." is 24 of the script's 48 characters: half of $0.48.
  expect(screen.getByText("1 beats · 24 characters · about $0.24")).toBeDefined();
  expect(api.revoiceNarrationBeat).toHaveBeenCalledTimes(0);
  fireEvent.click(screen.getByRole("button", { name: "Not now" }));
  expect(screen.queryByRole("button", { name: "Yes, re-voice 1 beats" })).toBeNull();
  expect(api.revoiceNarrationBeat).toHaveBeenCalledTimes(0);
});

test("a running narration shows its step and the Indonesian strings exist", () => {
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={{ ...awaiting, status: "voicing" }} onChange={() => {}} />, { locale: "id" });
  expect(screen.getByText("Membuat suara tiap beat")).toBeTruthy();
});

test("useNarration polls while the narration runs and reports when it completes", async () => {
  const { renderHook, waitFor } = await import("@testing-library/react");
  const { useNarration } = await import("./useNarration");
  const states: NarrationState[] = [
    { ...awaiting, status: "writing" },
    { ...awaiting, status: "completed" },
  ];
  const getNarration = mock(async () => states.shift() ?? { ...awaiting, status: "completed" });
  const onCompleted = mock(() => {});
  const { result } = renderHook(() =>
    useNarration({ getNarration } as never, "p", "edoc_1", true, onCompleted, 5),
  );
  await waitFor(() => expect(result.current[0]?.status).toBe("completed"));
  expect(onCompleted).toHaveBeenCalledTimes(1);
});


test("a running or waiting narration can be cancelled", async () => {
  const api = client();
  const onChange = mock((_state: NarrationState) => {});
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={awaiting} onChange={onChange} />);
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Cancel narration" })));
  expect(api.cancelNarration).toHaveBeenCalledWith("p", "edoc_1");
  expect(onChange.mock.calls[0]![0].status).toBe("cancelled");
});

test("adopting the narrated revision drops the edits queued during the lock", async () => {
  const { adoptNarratedRevision } = await import("./useNarration");
  const actions: unknown[] = [];
  const latest = { revision: 7 } as never;
  adoptNarratedRevision((action) => actions.push(action), latest);
  expect(actions).toEqual([{ type: "save_conflicted", latest }, { type: "reload_latest" }]);
});

test("polling keeps going after a failed read", async () => {
  const { renderHook, waitFor } = await import("@testing-library/react");
  const { useNarration } = await import("./useNarration");
  let calls = 0;
  const getNarration = mock(async () => {
    calls += 1;
    if (calls === 1) return { ...awaiting, status: "writing" } as NarrationState;
    if (calls === 2) throw new Error("503");
    return { ...awaiting, status: "completed" } as NarrationState;
  });
  const { result } = renderHook(() => useNarration({ getNarration } as never, "p", "edoc_1", true, () => {}, 5));
  await waitFor(() => expect(result.current[0]?.status).toBe("completed"));
});


test("a finished narration is recreated only after a confirmation", async () => {
  const api = client();
  const onChange = mock((_state: NarrationState) => {});
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={{ ...awaiting, status: "completed" }} onChange={onChange} />);

  fireEvent.click(screen.getByRole("button", { name: "Recreate narration" }));
  expect(api.restartNarration).not.toHaveBeenCalled();
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Yes, write a new script" })));
  expect(api.restartNarration).toHaveBeenCalledWith("p", "edoc_1");
  expect(onChange.mock.calls[0]![0].status).toBe("transcribing");
});

test("a re-voice that failed says so, and the beat keeps its earlier voice", () => {
  // Final review, minor 8: a failed re-voice ends "completed" with a failure code.
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={{ ...awaiting, status: "completed", stale_beats: ["main"], failure_code: "revoice_failed" }} onChange={() => {}} />);

  expect(screen.getByRole("status").textContent).toContain("revoice_failed");
});

test("a draft's narration is known only once a read has answered", async () => {
  // e2e audit 2026-11-02: while the read ran, a narrated draft offered Create narration.
  const { renderHook, waitFor, act: actHook } = await import("@testing-library/react");
  const { useNarration } = await import("./useNarration");
  const { StudioImportRequestError } = await import("@/api/control-plane");
  let refuse!: (error: unknown) => void;
  const getNarration = mock(() => new Promise<NarrationState>((_, reject) => (refuse = reject)));
  const { result } = renderHook(() => useNarration({ getNarration } as never, "p", "edoc_1", true, () => {}, 5));

  expect(result.current[2]).toBe(false);
  await actHook(async () => refuse(new StudioImportRequestError(404)));
  await waitFor(() => expect(result.current[2]).toBe(true));
  expect(result.current[0]).toBeNull();
});

test("a read that could not be answered is asked again, never taken as no narration", async () => {
  const { renderHook, waitFor } = await import("@testing-library/react");
  const { useNarration } = await import("./useNarration");
  const { StudioImportRequestError } = await import("@/api/control-plane");
  let calls = 0;
  const seen: boolean[] = [];
  const getNarration = mock(async () => {
    calls += 1;
    if (calls === 1) throw new StudioImportRequestError(null);
    if (calls === 2) throw new StudioImportRequestError(503);
    return { ...awaiting, status: "completed" } as NarrationState;
  });
  const { result } = renderHook(() => {
    const narration = useNarration({ getNarration } as never, "p", "edoc_1", true, () => {}, 5);
    seen.push(narration[2] && narration[0] === null);
    return narration;
  });

  await waitFor(() => expect(result.current[0]?.status).toBe("completed"));
  expect(result.current[2]).toBe(true);
  expect(seen).not.toContain(true);
});

test("audio tags render subtly in approval without unsupported underlines and stay editable when completed", () => {
  const text = "[curious] Kata Andi, [clears throat] ikan diambil.";
  const tagged: NarrationState = {
    ...awaiting,
    script: { ...awaiting.script!, beats: [awaiting.script!.beats[0]!, { beat: "main", text }] },
  };
  const { container } = render(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={tagged} onChange={() => {}} />,
  );
  const tags = [...container.querySelectorAll('[data-audio-tag="true"]')].map((node) => node.textContent);
  expect(tags).toEqual(["[curious]", "[clears throat]"]);
  for (const mark of container.querySelectorAll("mark")) expect(mark.textContent).not.toContain("[");
  expect(screen.getByTitle("Not found in the evidence").textContent).toBe("Andi");
  cleanup();

  render(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={{ ...tagged, status: "completed" }} onChange={() => {}} />,
  );
  expect((screen.getByRole("textbox", { name: "Main" }) as HTMLTextAreaElement).value).toBe(text);
});

test("a re-voice on an older v2 draft is priced on the words the voice is sent, without tags", () => {
  const beats = [{ beat: "main" as const, text: "[curious] Halo" }];
  const base = { ...awaiting, script: { ...awaiting.script!, beats }, estimate: { characters: 10, provider: "elevenlabs", voice_id: "plgK", usd: 1 } };
  expect(revoiceCost({ ...base, estimate: { ...base.estimate, voice_model: "eleven_multilingual_v2" } }, ["main"])).toEqual({ characters: 4, usd: 0.4 });
  expect(revoiceCost({ ...base, estimate: { ...base.estimate, voice_model: null } }, ["main"]).characters).toBe(4);
  expect(revoiceCost({ ...base, estimate: { ...base.estimate, voice_model: "eleven_v4" } }, ["main"]).characters).toBe(14);
});

const withOpening: NarrationState = {
  ...awaiting,
  script: {
    opening: "Polisi tahan terduga pelaku di Pasar Senen",
    accent: "terduga",
    opening_choices: [
      {
        text: "Polisi tahan terduga pelaku di Pasar Senen",
        accent: "terduga",
        basis: ["Polisi menahan terduga pelaku di Pasar Senen"],
        checked: true,
      },
      {
        text: "Terduga pelaku ditahan di Pasar Senen",
        accent: "ditahan",
        basis: [],
        checked: false,
      },
    ],
    beats: [
      { beat: "hook", text: "Polisi tahan terduga pelaku di Pasar Senen. Warga langsung berkerumun." },
      { beat: "main", text: "Kata Andi, kejadian bermula pagi tadi." },
    ],
    sfx_cues: [],
  },
};

test("approval with opening shows choices with basis above beats, strips opening from beat 1, and sends opening only when changed", async () => {
  const api = client();
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />);

  const group = screen.getByRole("group", { name: "Opening sentence, also the title" });
  const beats = screen.getByTestId("script-beats");
  expect(beats.firstElementChild).toBe(group);

  const first = screen.getByRole("radio", { name: "Polisi tahan terduga pelaku di Pasar Senen" }) as HTMLInputElement;
  const second = screen.getByRole("radio", { name: "Terduga pelaku ditahan di Pasar Senen" }) as HTMLInputElement;
  const custom = screen.getByRole("radio", { name: "Write my own" }) as HTMLInputElement;
  expect(first.checked).toBe(true);
  expect(second.checked).toBe(false);
  expect(custom.checked).toBe(false);

  expect(screen.getByText("From the source: Polisi menahan terduga pelaku di Pasar Senen")).toBeTruthy();
  expect(screen.getByText("Not checked against the source")).toBeTruthy();

  // First beat shows only the remainder after the opening sentence so nothing is read twice.
  const hookHeading = screen.getByRole("heading", { name: "Hook" });
  expect(hookHeading.parentElement!.textContent).toContain("Warga langsung berkerumun.");
  expect(hookHeading.parentElement!.textContent).not.toContain("Polisi tahan terduga pelaku di Pasar Senen");

  // Approving the original opening sends today's exact payload (no `opening` key).
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Approve and voice" })));
  expect(api.decideNarration).toHaveBeenLastCalledWith("p", "edoc_1", { decision: "approve", note: null });

  // Picking the second wording sends `opening`.
  fireEvent.click(second);
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Approve and voice" })));
  expect(api.decideNarration).toHaveBeenLastCalledWith("p", "edoc_1", {
    decision: "approve",
    note: null,
    opening: "Terduga pelaku ditahan di Pasar Senen",
  });
});

test("write my own disables approve while empty, caps at 72 characters, and sends the typed opening", async () => {
  const api = client();
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />);

  const approve = screen.getByRole("button", { name: "Approve and voice" }) as HTMLButtonElement;
  fireEvent.click(screen.getByRole("radio", { name: "Write my own" }));
  expect(approve.disabled).toBe(true);

  const input = screen.getByRole("textbox", { name: "Write my own" }) as HTMLInputElement;
  expect(input.maxLength).toBe(72);

  fireEvent.change(input, { target: { value: "   " } });
  expect(approve.disabled).toBe(true);

  fireEvent.change(input, { target: { value: "Kasus Pasar Senen memanas" } });
  expect(approve.disabled).toBe(false);
  await act(async () => fireEvent.click(approve));
  expect(api.decideNarration).toHaveBeenCalledWith("p", "edoc_1", {
    decision: "approve",
    note: null,
    opening: "Kasus Pasar Senen memanas",
  });

  // Reject remains unchanged.
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Reject" })));
  expect(api.decideNarration).toHaveBeenLastCalledWith("p", "edoc_1", { decision: "reject", note: null });
});

test("approval warns above the beats even without an opening", () => {
  const state = { ...awaiting, script: { ...awaiting.script!, disputed: ["ZZ5570 / ZZ55470"] } };
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={state} onChange={() => {}} />);
  const note = screen.getByText(/caption.*photo.*ZZ5570 \/ ZZ55470/i);
  expect(Boolean(note.compareDocumentPosition(screen.getAllByRole("article")[0]!) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
});

test("accusation note appears above choices with an icon when accusation is true", () => {
  const { rerender } = render(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />,
  );
  expect(screen.queryByText(/accusation/i)).toBeNull();

  const accused: NarrationState = {
    ...withOpening,
    script: { ...withOpening.script!, accusation: true },
  };
  rerender(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={accused} onChange={() => {}} />);
  const note = screen.getByText(/accusation/i);
  expect(note.closest("div")?.parentElement?.querySelector("svg")).not.toBeNull();
  const radios = screen.getByRole("radiogroup", { name: "Opening sentence, also the title" });
  expect(Boolean(note.compareDocumentPosition(radios) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
});

test("empty opening_choices shows script.opening alone and resets when a new script arrives after reject", () => {
  const alone: NarrationState = {
    ...awaiting,
    script: {
      opening: "Kucing ini bikin heboh",
      opening_choices: [],
      beats: [{ beat: "hook", text: "Kucing ini bikin heboh." }],
    },
  };
  const { rerender } = render(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={alone} onChange={() => {}} />,
  );
  expect((screen.getByRole("radio", { name: "Kucing ini bikin heboh" }) as HTMLInputElement).checked).toBe(true);
  expect(screen.queryByText("Not checked against the source")).toBeNull();

  // Select custom and type something, then simulate a poll returning the same script: choice stays.
  fireEvent.click(screen.getByRole("radio", { name: "Write my own" }));
  fireEvent.change(screen.getByRole("textbox", { name: "Write my own" }), { target: { value: "Versi sendiri" } });
  rerender(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={structuredClone(alone)} onChange={() => {}} />,
  );
  expect((screen.getByRole("radio", { name: "Write my own" }) as HTMLInputElement).checked).toBe(true);
  expect((screen.getByRole("textbox", { name: "Write my own" }) as HTMLInputElement).value).toBe("Versi sendiri");

  // A new script after reject resets the choice to the first option and clears custom input.
  rerender(
    <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />,
  );
  expect(
    (screen.getByRole("radio", { name: "Polisi tahan terduga pelaku di Pasar Senen" }) as HTMLInputElement).checked,
  ).toBe(true);
  expect((screen.getByRole("textbox", { name: "Write my own" }) as HTMLInputElement).value).toBe("");
});

test("approval opening controls speak Indonesian", () => {
  const disputed = ["ZZ5570 / ZZ55470"];
  const accused: NarrationState = {
    ...withOpening,
    script: { ...withOpening.script!, accusation: true, disputed },
  };
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={accused} onChange={() => {}} />, { locale: "id" });
  expect(screen.getByText("Nomor di keterangan dan di foto berbeda: ZZ5570 / ZZ55470. Periksa mana yang benar sebelum suara dibuat.")).toBeTruthy();
  expect(screen.getByRole("group", { name: "Kalimat pembuka, sekaligus judul" })).toBeTruthy();
  expect(screen.getByText(/Dari sumber:/)).toBeTruthy();
  expect(screen.getByText("Belum dicek terhadap sumber")).toBeTruthy();
  expect(screen.getByRole("radio", { name: "Tulis sendiri" })).toBeTruthy();
  expect(screen.getByText(/tuduhan/i)).toBeTruthy();
});

test("passing through the empty field by keyboard keeps the chosen opening", async () => {
  const api = client();
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />);
  fireEvent.click(screen.getByRole("radio", { name: "Terduga pelaku ditahan di Pasar Senen" }));
  fireEvent.focus(screen.getByRole("textbox", { name: "Write my own" }));
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Approve and voice" })));
  expect(api.decideNarration).toHaveBeenCalledWith("p", "edoc_1", {
    decision: "approve", note: null, opening: "Terduga pelaku ditahan di Pasar Senen",
  });
});

test("a refused script takes the typed opening with it, even when the same script comes back", async () => {
  const props = { client: client() as never, projectId: "p", documentId: "edoc_1", onChange: () => {} };
  const { rerender } = render(<ScriptPanel {...props} state={withOpening} />);
  fireEvent.change(screen.getByRole("textbox", { name: "Write my own" }), { target: { value: "Versi sendiri" } });
  expect((screen.getByRole("radio", { name: "Write my own" }) as HTMLInputElement).checked).toBe(true);
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Reject" })));
  rerender(<ScriptPanel {...props} state={structuredClone(withOpening)} />);
  expect((screen.getByRole("textbox", { name: "Write my own" }) as HTMLInputElement).value).toBe("");
  expect((screen.getByRole("radio", { name: "Write my own" }) as HTMLInputElement).checked).toBe(false);
});

test("the estimate follows the chosen opening", () => {
  const priced = { ...withOpening, estimate: { ...withOpening.estimate!, characters: 100, usd: 0.1 } };
  render(<ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={priced} onChange={() => {}} />);
  expect(screen.getByText("About 100 characters · ElevenLabs")).toBeTruthy();
  // The script's own opening has 42 characters.
  fireEvent.change(screen.getByRole("textbox", { name: "Write my own" }), { target: { value: "a".repeat(52) } });
  expect(screen.getByText("About 110 characters · ElevenLabs")).toBeTruthy();
  expect(screen.getByText(/0\.1100/)).toBeTruthy();
});

test("a refused approval says why above the buttons and clears on the next try", async () => {
  const api = client();
  api.decideNarration = mock(async () => {
    throw new StudioImportRequestError(409, "earlier_incident_gone");
  }) as never;
  render(<ScriptPanel client={api as never} projectId="p" documentId="edoc_1" state={withOpening} onChange={() => {}} />);
  const approve = screen.getByRole("button", { name: "Approve and voice" });
  await act(async () => fireEvent.click(approve));
  expect(screen.getByRole("alert").textContent).toContain("earlier incident");
  expect((approve as HTMLButtonElement).disabled).toBe(false);

  api.decideNarration = mock(async () => withOpening) as never;
  await act(async () => fireEvent.click(approve));
  expect(screen.queryByRole("alert")).toBeNull();
});

const namedScript = {
  ...awaiting,
  people: { names: ["Andi"], faces: [{ face_id: 7, seconds: 12, image: "/face.jpg" }] },
};

function showPeople(api = client()) {
  const props = { client: api, projectId: "p", documentId: "edoc_1", onChange: () => {} };
  const { rerender } = render(<ScriptPanel {...props} state={namedScript} />);
  return {
    decide: api.decideNarration,
    poll: (state: NarrationState) => rerender(<ScriptPanel {...props} state={state} />),
    choose: () => fireEvent.click(screen.getByRole("radio", { name: /12 s on screen/ })),
    submit: (name = "Approve and voice") => act(async () => fireEvent.click(screen.getByRole("button", { name }))),
  };
}

test("no picture leaves people out of approval and sits between the beats and note", async () => {
  const panel = showPeople();
  const group = screen.getByRole("group", { name: "Who is who?" });
  const lastBeat = screen.getAllByRole("article").at(-1)!;
  const noteField = screen.getByLabelText("Note for the next script (optional)");
  expect(Boolean(lastBeat.compareDocumentPosition(group) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
  expect(Boolean(group.compareDocumentPosition(noteField) & Node.DOCUMENT_POSITION_FOLLOWING)).toBe(true);
  expect(screen.getByRole("radio", { name: "No picture", checked: true })).toBeTruthy();
  await panel.submit();
  expect(panel.decide).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null });
});

test("polling keeps a chosen face for approval", async () => {
  const panel = showPeople();
  panel.choose();
  panel.poll(structuredClone(namedScript));
  await panel.submit();
  expect(panel.decide).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null, people: { Andi: 7 } });
});

test("a new script clears the face", async () => {
  const panel = showPeople();
  panel.choose();
  panel.poll({ ...namedScript, script: { ...awaiting.script!, beats: [{ beat: "main", text: "Andi pulang." }] } });
  expect(screen.getByRole("radio", { name: "No picture", checked: true })).toBeTruthy();
  await panel.submit();
  expect(panel.decide).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null });
});

test("a poll whose offered faces change drops a stale face pick", async () => {
  const panel = showPeople();
  panel.choose();
  panel.poll({
    ...namedScript,
    people: { names: ["Andi"], faces: [{ face_id: 9, seconds: 5, image: "/other.jpg" }] },
  });
  expect(screen.getByRole("radio", { name: "No picture", checked: true })).toBeTruthy();
  await panel.submit();
  expect(panel.decide).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null });
});

test("approving while faces are still loading shows the waiting line and sends no people", async () => {
  const api = client();
  render(
    <ScriptPanel
      client={api as never}
      projectId="p"
      documentId="edoc_1"
      state={{ ...awaiting, people: { names: ["Andi"], faces: null } }}
      onChange={() => {}}
    />,
  );
  expect(screen.getByRole("status").textContent).toMatch(/looking for faces/i);
  await act(async () => fireEvent.click(screen.getByRole("button", { name: "Approve and voice" })));
  expect(api.decideNarration).toHaveBeenCalledWith("p", "edoc_1", { decision: "approve", note: null });
});

test("rejecting never sends a chosen face and clears it even if the same script returns", async () => {
  const panel = showPeople();
  panel.choose();
  await panel.submit("Reject");
  expect(panel.decide).toHaveBeenCalledWith("p", "edoc_1", { decision: "reject", note: null });
  panel.poll(structuredClone(namedScript));
  expect(screen.getByRole("radio", { name: "No picture", checked: true })).toBeTruthy();
});

test("an unavailable face has a specific refusal", async () => {
  const panel = showPeople(client({ decideNarration: async () => { throw new StudioImportRequestError(409, "unknown_face"); } }));
  panel.choose();
  await panel.submit();
  expect(screen.getByRole("alert").textContent).toContain("face");
});

test("beside the approval stands how many people have a picture", () => {
  // The faces lie below the script, so a long one hides them until the operator scrolls.
  const people = { names: ["Andi", "Budi"], faces: [{ face_id: 7, seconds: 12, image: "/face.jpg" }] };
  const panel = (state: NarrationState) => <ScriptPanel client={client() as never} projectId="p" documentId="edoc_1" state={state} onChange={() => {}} />;
  const view = render(panel({ ...awaiting, people }));

  expect(screen.getByText("Pictures chosen: 0 of 2 people")).toBeTruthy();
  fireEvent.click(screen.getAllByRole("radio", { name: /Face 1/ })[0]);
  expect(screen.getByText("Pictures chosen: 1 of 2 people")).toBeTruthy();

  view.rerender(panel({ ...awaiting, people: { ...people, faces: [] } }));
  expect(screen.queryByText(/Pictures chosen/)).toBeNull();
});
