// La meta habitual de cada modo, cuando se juega a puntos. La usan la pantalla
// de inicio (contra bots) y las opciones del anfitrión en una sala.

import type { Mode } from "./types";

export const USUAL_TARGET: Record<Mode, number> = { clasico: 500, doble_cara: 500, sin_tregua: 1000 };

type Options = { mode?: unknown; target?: unknown };

function asMode(value: unknown): Mode {
  return value === "doble_cara" || value === "sin_tregua" ? value : "clasico";
}

/**
 * Aplica unos cambios a las opciones. Si cambia el modo y la meta era la
 * habitual del modo anterior, pasa a la habitual del nuevo (de 500 a 1000 al
 * elegir Sin tregua). Una meta elegida a mano no se toca.
 */
export function withUsualTarget<T extends Options>(current: T, changes: Partial<T>): T {
  const next = { ...current, ...changes };
  if (changes.mode !== undefined && changes.mode !== current.mode && current.target === USUAL_TARGET[asMode(current.mode)]) {
    next.target = USUAL_TARGET[asMode(changes.mode)];
  }
  return next;
}
