// El orden de mi mano en pantalla. Es solo cómo se enseña: el servidor guarda
// la mano en el orden en que llegan las cartas y la jugada es la misma.

import { DARK_ORDER, SUIT_ORDER, type PrismaColor } from "./shapes";
import type { Card, Kind } from "./types";

// Los palos de luz y luego los de sombra; los comodines, al final.
const COLOR_RANK: PrismaColor[] = [...SUIT_ORDER, ...DARK_ORDER];

// Dentro de un palo: primero los números (de menor a mayor) y luego las
// acciones, de la más suave a la que más castiga. Los comodines, igual.
const KIND_RANK: Kind[] = [
  "number",
  "pausa",
  "pausa_total",
  "remolino",
  "eclipse",
  "barrido",
  "carga1",
  "carga",
  "carga4",
  "carga5",
  "camaleon",
  "ruleta",
  "camaleon2",
  "camaleon4",
  "camaleon_remolino4",
  "sabueso",
  "camaleon6",
  "camaleon10",
];

function rank(card: Card): [number, number, number] {
  const color = card.color === null ? COLOR_RANK.length : COLOR_RANK.indexOf(card.color);
  return [color, KIND_RANK.indexOf(card.kind), card.number ?? 0];
}

/**
 * Ordena la mano por palo y, dentro de cada palo, números y luego acciones,
 * con los comodines al final. Las cartas iguales quedan como llegaron.
 */
export function sortHand(cards: Card[]): Card[] {
  return cards
    .map((card, index) => ({ card, index, key: rank(card) }))
    .sort((a, b) => a.key[0] - b.key[0] || a.key[1] - b.key[1] || a.key[2] - b.key[2] || a.index - b.index)
    .map(({ card }) => card);
}
