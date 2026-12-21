const OLD = "thoth.";
const NEW = "adrie.";

/**
 * Give this browser's stored choices their Adrie names (rename PR 2b), before the first render.
 * Moved, not copied: a kept old key would bring back a value the dashboard has since removed.
 */
export function moveOldStorageKeys(): void {
  try {
    const old = Array.from({ length: localStorage.length }, (_, index) => localStorage.key(index));
    for (const key of old) {
      if (!key?.startsWith(OLD)) continue;
      const name = NEW + key.slice(OLD.length);
      const value = localStorage.getItem(key);
      if (value !== null && localStorage.getItem(name) === null) localStorage.setItem(name, value);
      localStorage.removeItem(key);
    }
  } catch {
    // Blocked or full storage: the choices wait for the next start.
  }
}
