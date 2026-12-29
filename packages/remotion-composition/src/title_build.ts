/** The spoken title's letter size (spec 2026-12-29): as large as three lines allow. */

/** Poppins Bold's advance widths for the characters 32 to 126, in hundredths of the letter size. */
const WIDTHS = [
  21, 39, 41, 90, 66, 87, 80, 22, 48, 48, 53, 63, 29, 58, 28, 45, 65, 38, 57,
  60, 68, 65, 64, 54, 65, 62, 28, 35, 55, 70, 54, 54, 108, 74, 66, 76, 73, 54,
  55, 76, 73, 30, 58, 70, 48, 92, 75, 79, 62, 79, 65, 62, 59, 70, 73, 105, 72,
  67, 60, 51, 80, 51, 71, 78, 29, 68, 68, 60, 68, 62, 36, 68, 67, 30, 29, 62,
  30, 106, 67, 64, 68, 68, 43, 56, 41, 67, 63, 87, 59, 63, 50, 50, 29, 50, 64,
];
/** Any other character: about as wide as a capital, so a title never comes out too large. */
const OTHER_WIDTH = 75;

export const TITLE_BUILD_WIDTH = 0.84;
/** What a word's box adds beside it: its padding less the overlap with its neighbour. */
const WORD_BOX = 16;
const LARGEST = 84;
const SMALLEST = 40;
const LINES = 3;

const em = (text: string): number =>
  Array.from(text).reduce((sum, char) => sum + (WIDTHS[char.codePointAt(0)! - 32] ?? OTHER_WIDTH), 0) / 100;

/** How many lines the words take at this size, wrapped as the browser wraps them. */
function lineCount(words: readonly string[], size: number, width: number): number {
  let lines = 1;
  let used = 0;
  for (const word of words) {
    const box = em(word) * size + WORD_BOX;
    if (box > width) return Number.POSITIVE_INFINITY;
    if (used > 0 && used + box > width) {
      lines += 1;
      used = 0;
    }
    used += box + em(" ") * size;
  }
  return lines;
}

export function titleBuildFontSize(sentence: string, canvasWidth: number): number {
  const words = sentence.split(/\s+/).filter(Boolean);
  for (let size = LARGEST; size > SMALLEST; size -= 2) {
    if (lineCount(words, size, canvasWidth * TITLE_BUILD_WIDTH) <= LINES) return size;
  }
  return SMALLEST;
}
