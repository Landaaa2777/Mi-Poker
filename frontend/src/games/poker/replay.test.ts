import { describe, expect, it } from "vitest";
import { isFinishedHand, replaySteps } from "./replay";
import { sessions } from "./timeline/fixtures/sessions";
import type { GameState } from "./types";

// Las manos terminadas de las partidas grabadas.
const finished = sessions.flatMap((session) => session.states.filter(isFinishedHand));

/** Todas las cartas que se ven en la repetición. */
function cardsShown(state: GameState): Set<string> {
  const cards = new Set<string>();
  for (const step of replaySteps(state)) {
    for (const card of step.frame.board) cards.add(card);
    for (const seat of step.frame.seats) for (const card of seat.cards) if (card) cards.add(card);
  }
  return cards;
}

describe("repetición de la última mano", () => {
  it("hay manos terminadas de todo tipo en las grabaciones", () => {
    expect(finished.length).toBeGreaterThanOrEqual(10);
    expect(finished.some((state) => state.result!.showdown)).toBe(true);
    expect(finished.some((state) => !state.result!.showdown)).toBe(true);
  });

  it("solo se repiten manos terminadas", () => {
    const live = sessions[0].states.find((state) => state.hand_in_progress)!;
    expect(isFinishedHand(live)).toBe(false);
    expect(isFinishedHand(null)).toBe(false);
  });

  it("cuenta cada suceso del registro, con un paso para el reparto y otro por calle", () => {
    for (const state of finished) {
      const steps = replaySteps(state);
      const streets = state.events.filter((event) => event.kind === "board").length;
      const others = state.events.filter((event) => event.kind !== "board").length;
      expect(steps.filter((step) => step.tone === "deal")).toHaveLength(1);
      expect(steps.filter((step) => step.tone === "board")).toHaveLength(streets);
      expect(steps.length).toBe(1 + streets + others);
      for (const step of steps) expect(step.text.length).toBeGreaterThan(3);
      // Al final, la mesa como acabó: el bote repartido y lo que cobró cada uno.
      const last = steps.at(-1)!.frame;
      expect(last.board).toEqual(state.board);
      expect(last.pot).toBe(0);
      for (const seat of last.seats) expect(seat.won).toBe(state.result!.payouts[String(seat.seat)] ?? 0);
    }
  });

  it("solo enseña lo que fue público y mis cartas: nunca las de quien se retiró", () => {
    for (const state of finished) {
      const allowed = new Set([...state.board, ...state.hole_cards, ...Object.values(state.result!.shown_hands).flat()]);
      for (const card of cardsShown(state)) expect(allowed).toContain(card);
    }
  });

  it("las calles se nombran con sus cartas y las manos enseñadas con su jugada", () => {
    const showdown = finished.find((state) => state.result!.showdown && state.board.length === 5)!;
    const texts = replaySteps(showdown).map((step) => step.text);
    expect(texts.some((text) => /^Flop: \S+ \S+ \S+$/.test(text))).toBe(true);
    expect(texts.some((text) => /^Turn: \S+$/.test(text))).toBe(true);
    expect(texts.some((text) => /^River: \S+$/.test(text))).toBe(true);
    const shows = replaySteps(showdown).filter((step) => step.tone === "show");
    expect(shows.length).toBeGreaterThan(0);
    for (const step of shows) expect(step.text).toMatch(/: .+$/);
  });
});
