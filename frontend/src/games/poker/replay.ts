// La repetición de la última mano: sus pasos, uno detrás de otro, para verla
// otra vez con calma (botón "Ver la última mano").
//
// Se rehace con lo mismo que reproduce la mesa (`timeline/steps.ts`): el
// registro de la mano (`events`) y el estado final que mandó el servidor. Solo
// hay lo que ya fue público más mis cartas: las de quien se retiró no llegan
// nunca al navegador, así que tampoco salen aquí.

import { cardLabel, describeEvent, isOpeningBet, streetName } from "./format";
import type { Frame } from "./timeline/frame";
import { buildSteps, type Step } from "./timeline/steps";
import type { GameState } from "./types";

export interface ReplayStep {
  frame: Frame; // la mesa tal como quedó tras este paso
  text: string; // qué pasó, en una línea
  tone: "deal" | "board" | "action" | "show" | "win"; // para destacar unos pasos más que otros
}

/** ¿Este estado es una mano terminada que se puede repetir? */
export function isFinishedHand(state: GameState | null): state is GameState {
  return state !== null && !state.hand_in_progress && state.result !== null && state.events.length > 0;
}

/** Quién protagoniza un suceso: su nombre, o null si soy yo (se cuenta en segunda persona). */
function actorName(frame: Frame, seat: number | null): string | null {
  const actor = frame.seats.find((candidate) => candidate.seat === seat);
  return actor === undefined || actor.isHuman ? null : actor.name;
}

function eventStep(step: Extract<Step, { kind: "event" }>): ReplayStep {
  const { event, frame } = step;
  const name = actorName(frame, event.seat);
  let text = describeEvent(event, name, isOpeningBet(frame.events, frame.events.length - 1));
  if (event.kind === "show") {
    // Con lo que enseña, la jugada que forma.
    const seat = frame.seats.find((candidate) => candidate.seat === event.seat);
    if (seat?.handName) text += `: ${seat.handName}`;
  }
  const tone = event.kind === "show" ? "show" : event.kind === "win" ? "win" : "action";
  return { frame, text, tone };
}

/**
 * Los pasos de una mano terminada. El reparto cuenta como un solo paso, y cada
 * calle (flop, turn, river) también; el resto, un paso por suceso: ciegas,
 * jugadas, cartas enseñadas y botes ganados.
 */
export function replaySteps(final: GameState): ReplayStep[] {
  const replay: ReplayStep[] = [];
  for (const step of buildSteps(null, final)) {
    const previous = replay.at(-1);
    switch (step.kind) {
      case "new_hand":
      case "settle":
        break; // la mesa vacía del principio y la copia final no son pasos de la mano
      case "deal":
        if (previous?.tone === "deal") previous.frame = step.frame;
        else replay.push({ frame: step.frame, text: "Se reparten las cartas", tone: "deal" });
        break;
      case "board": {
        const cards = step.frame.board.slice(step.street === "flop" ? -3 : -1).map(cardLabel);
        const text = `${streetName(step.street)}: ${cards.join(" ")}`;
        if (previous?.tone === "board" && previous.frame.phase === step.street) {
          previous.frame = step.frame;
          previous.text = text;
        } else {
          replay.push({ frame: step.frame, text, tone: "board" });
        }
        break;
      }
      case "event":
        replay.push(eventStep(step));
        break;
    }
  }
  return replay;
}
