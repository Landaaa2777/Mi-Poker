import { describe, expect, it } from "vitest";
import type { GameState, HandName } from "../types";
import { transitions } from "./fixtures/sessions";
import { frameFromState, handNameAt } from "./frame";
import { buildSteps } from "./steps";

// Las partidas grabadas no traen "my_hand": se le pone a cada estado una
// entrada por calle ya repartida, con un nombre que dice de qué calle es.
const STREET_NAMES: Record<number, string> = { 0: "antes del flop", 3: "flop", 4: "turn", 5: "river" };

function withNames(state: GameState): GameState {
  const my_hand: HandName[] = [0, 3, 4, 5]
    .filter((board) => board <= state.board.length)
    .map((board) => ({ board, category: 2, name: STREET_NAMES[board] }));
  return { ...state, my_hand };
}

const all = transitions().map(({ previous, next }) => {
  const named = withNames(next);
  return { next: named, steps: buildSteps(previous && withNames(previous), named) };
});

describe("qué mano llevo", () => {
  it("nunca adelanta una comunitaria que todavía no se ha dibujado", () => {
    let checked = 0;
    for (const { steps } of all) {
      for (const { frame } of steps) {
        if (frame.myHand === null) continue;
        checked += 1;
        expect(frame.myHand.board).toBeLessThanOrEqual(frame.board.length);
        // Y es la de la última calle que ya se ve entera.
        const street = frame.board.length >= 5 ? 5 : frame.board.length >= 4 ? 4 : frame.board.length >= 3 ? 3 : 0;
        expect(frame.myHand.name).toBe(STREET_NAMES[street]);
      }
    }
    expect(checked).toBeGreaterThan(100);
  });

  it("cuando llegan varias calles de golpe, cada paso enseña la suya", () => {
    const burst = all.find(({ steps }) => {
      const streets = new Set(steps.flatMap((step) => (step.kind === "board" ? [step.street] : [])));
      return streets.size >= 2 && steps.some((step) => step.frame.myHand !== null);
    });
    expect(burst).toBeDefined();
    const names = burst!.steps.flatMap((step) => (step.frame.myHand ? [step.frame.myHand.name] : []));
    expect(new Set(names).size).toBeGreaterThanOrEqual(2);
  });

  it("sin mis dos cartas a la vista o retirado, no hay rótulo", () => {
    for (const { steps } of all) {
      for (const { frame } of steps) {
        const me = frame.seats.find((seat) => seat.isHuman)!;
        const visible = me.cards.length === 2 && !me.cards.includes(null);
        if (!visible || me.status === "folded") expect(frame.myHand).toBeNull();
      }
    }
    // El reparto: con mi primera carta todavía no hay nada que decir.
    const deal = all.flatMap(({ steps }) => steps).find((step) => step.kind === "deal");
    expect(deal).toBeDefined();
  });

  it("al final de la reproducción es lo que dice el servidor", () => {
    for (const { next, steps } of all) {
      expect(steps.at(-1)!.frame.myHand).toEqual(frameFromState(next).myHand);
    }
  });

  it("sin datos del servidor (estados antiguos) no se enseña nada", () => {
    const { next } = all.find(({ next }) => next.hole_cards.length === 2)!;
    const old: GameState = { ...next, my_hand: undefined };
    expect(handNameAt(frameFromState(old), old)).toBeNull();
  });
});
