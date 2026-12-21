import { afterEach, beforeEach, expect, test } from "bun:test";
import { moveOldStorageKeys } from "./storage-names";

beforeEach(() => localStorage.clear());
afterEach(() => localStorage.clear());

const stored = () => Object.fromEntries(Object.entries(localStorage));

test("every old key moves to its new name, whatever follows the prefix", () => {
  localStorage.setItem("thoth.locale", "id");
  localStorage.setItem("thoth.studioImport.p1.wf_1", '{"key":"k"}');
  localStorage.setItem("other.app", "kept");
  moveOldStorageKeys();
  expect(stored()).toEqual({
    "adrie.locale": "id",
    "adrie.studioImport.p1.wf_1": '{"key":"k"}',
    "other.app": "kept",
  });
});

test("a new value wins and the old key still goes", () => {
  localStorage.setItem("thoth.locale", "id");
  localStorage.setItem("adrie.locale", "en");
  moveOldStorageKeys();
  expect(stored()).toEqual({ "adrie.locale": "en" });
});

test("a value removed later does not come back on the next start", () => {
  localStorage.setItem("thoth.activeProject", "deleted");
  moveOldStorageKeys();
  localStorage.removeItem("adrie.activeProject");
  moveOldStorageKeys();
  expect(localStorage.getItem("adrie.activeProject")).toBeNull();
});

test("blocked storage never stops the dashboard", () => {
  const real = Object.getOwnPropertyDescriptor(globalThis, "localStorage")!;
  Object.defineProperty(globalThis, "localStorage", {
    configurable: true,
    get() {
      throw new DOMException("denied", "SecurityError");
    },
  });
  try {
    expect(moveOldStorageKeys).not.toThrow();
  } finally {
    Object.defineProperty(globalThis, "localStorage", real);
  }
});
