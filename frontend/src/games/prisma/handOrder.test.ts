import { describe, expect, it } from "vitest";
import { sortHand } from "./handOrder";
import type { Card } from "./types";

let next = 1;
const card = (kind: Card["kind"], color: Card["color"], number: number | null = null): Card => ({
  id: next++,
  kind,
  color,
  number,
});

describe("orden de la mano", () => {
  it("agrupa por palo, con números de menor a mayor, luego acciones y los comodines al final", () => {
    const hand = [
      card("camaleon4", null),
      card("number", "halo", 7),
      card("carga", "panal"),
      card("number", "panal", 9),
      card("camaleon", null),
      card("number", "panal", 2),
      card("pausa", "halo"),
    ];
    const order = sortHand(hand).map((item) => `${item.color ?? "comodín"} ${item.kind} ${item.number ?? ""}`.trim());
    expect(order).toEqual([
      "panal number 2",
      "panal number 9",
      "panal carga",
      "halo number 7",
      "halo pausa",
      "comodín camaleon",
      "comodín camaleon4",
    ]);
  });

  it("los palos de sombra van después de los de luz y no pierde ni repite cartas", () => {
    const hand = [card("number", "brasa", 3), card("number", "astro", 3), card("number", "cumbre", 3), card("number", "brasa", 3)];
    const sorted = sortHand(hand);
    expect(sorted.map((item) => item.color)).toEqual(["cumbre", "astro", "brasa", "brasa"]);
    expect(sorted.map((item) => item.id).sort()).toEqual(hand.map((item) => item.id).sort());
    // Las dos iguales, como llegaron.
    expect(sorted[2].id).toBe(hand[0].id);
  });

  it("no cambia la mano original", () => {
    const hand = [card("number", "halo", 5), card("number", "panal", 1)];
    const copy = [...hand];
    sortHand(hand);
    expect(hand).toEqual(copy);
  });
});
