import { expect, test } from "bun:test";

import { titleBuildFontSize } from "./title_build";

// Line counts were read off rendered frames on 2026-12-29: at 84 px these took 3, 5 and 6 lines.
test("a title is as large as three lines allow", () => {
  expect(titleBuildFontSize("Bawa barang dagangan banyak di KRL itu dilarang?", 1080)).toBe(84);
  const medium = titleBuildFontSize("Mahasiswa kedokteran ditangkap karena menyamar petugas.", 1080);
  expect(medium).toBeLessThan(84);
  expect(medium).toBeGreaterThanOrEqual(64);
  const longest = titleBuildFontSize("Penumpang KRL protes pedagang bawa barang dagangan sebanyak itu di gerbo", 1080);
  expect(longest).toBeLessThan(60);
  expect(longest).toBeGreaterThanOrEqual(44);
});

test("a word wider than the line makes the whole title smaller", () => {
  expect(titleBuildFontSize("MEMPERTANGGUNGJAWABKAN", 1080)).toBeLessThan(64);
  expect(titleBuildFontSize("M".repeat(72), 1080)).toBe(40);
});
