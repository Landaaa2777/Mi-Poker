import { describe, expect, it } from "vitest";
import { GUIDES } from "./guide";
import { SUIT_ORDER, DARK_ORDER } from "./shapes";

describe("guía de cartas", () => {
  it("cada modo explica sus cartas, sin repetir nombres", () => {
    for (const guide of Object.values(GUIDES)) {
      expect(guide.entries.length).toBeGreaterThan(4);
      const names = guide.entries.map((entry) => entry.name);
      expect(new Set(names).size).toBe(names.length);
      for (const entry of guide.entries) expect(entry.text.length).toBeGreaterThan(10);
    }
  });

  it("las cartas de muestra son de los palos de su modo", () => {
    const light = new Set<string>(SUIT_ORDER);
    const all = new Set<string>([...SUIT_ORDER, ...DARK_ORDER]);
    for (const mode of ["clasico", "sin_tregua"] as const) {
      for (const { card } of GUIDES[mode].entries) if (card.color) expect(light.has(card.color)).toBe(true);
    }
    for (const { card } of GUIDES.doble_cara.entries) if (card.color) expect(all.has(card.color)).toBe(true);
  });

  it("usa el vocabulario propio de Prisma, nunca el del juego clásico", () => {
    const text = JSON.stringify(GUIDES).toLowerCase();
    for (const word of ["uno", "skip", "reverse", "draw two", "wild", "flip", "no mercy"]) {
      expect(text).not.toMatch(new RegExp(`\\b${word}\\b`));
    }
  });
});
