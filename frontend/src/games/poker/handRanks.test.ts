import { describe, expect, it } from "vitest";
import { HAND_RANKS } from "./handRanks";

const RANKS = "23456789TJQKA";

/** Categoría de cinco cartas (de 1 a 10), para comprobar los ejemplos de la tabla. */
function category(cards: string[]): number {
  const values = cards.map((card) => RANKS.indexOf(card[0]) + 2).sort((a, b) => b - a);
  const flush = new Set(cards.map((card) => card[1])).size === 1;
  const unique = [...new Set(values)];
  const wheel = unique.join() === "14,5,4,3,2";
  const straight = unique.length === 5 && (values[0] - values[4] === 4 || wheel);
  const counts = unique.map((value) => values.filter((other) => other === value).length).sort((a, b) => b - a);
  if (straight && flush) return values[0] === 14 && !wheel ? 10 : 9;
  if (counts[0] === 4) return 8;
  if (counts[0] === 3 && counts[1] === 2) return 7;
  if (flush) return 6;
  if (straight) return 5;
  if (counts[0] === 3) return 4;
  if (counts[0] === 2 && counts[1] === 2) return 3;
  if (counts[0] === 2) return 2;
  return 1;
}

describe("tabla de manos", () => {
  it("tiene las 10 categorías, de la mejor a la peor, con los nombres del servidor", () => {
    expect(HAND_RANKS.map((rank) => rank.category)).toEqual([10, 9, 8, 7, 6, 5, 4, 3, 2, 1]);
    expect(HAND_RANKS.map((rank) => rank.name)).toEqual([
      "Escalera real",
      "Escalera de color",
      "Póker",
      "Full",
      "Color",
      "Escalera",
      "Trío",
      "Doble pareja",
      "Pareja",
      "Carta alta",
    ]);
  });

  it("cada ejemplo son cinco cartas distintas que forman de verdad su jugada", () => {
    for (const rank of HAND_RANKS) {
      expect(rank.example).toHaveLength(5);
      expect(new Set(rank.example).size).toBe(5);
      for (const card of rank.example) expect(card).toMatch(/^[2-9TJQKA][cdhs]$/);
      expect(category(rank.example)).toBe(rank.category);
      expect(rank.uses).toBeGreaterThanOrEqual(1);
      expect(rank.uses).toBeLessThanOrEqual(5);
      expect(rank.text.length).toBeGreaterThan(10);
    }
  });

  it("el comprobador distingue la escalera baja con as", () => {
    expect(category(["5h", "4c", "3d", "2s", "Ah"])).toBe(5);
    expect(category(["5h", "4h", "3h", "2h", "Ah"])).toBe(9);
  });
});
