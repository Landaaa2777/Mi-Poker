// Reacciones rápidas de las salas, sin React: la lista cerrada, cómo se leen
// los avisos del servidor y qué bocadillos se ven en cada momento. No es un
// chat: solo se manda el id de una reacción de la lista (ver
// backend/server/salas.py, REACTIONS), nunca texto libre.

/** Los ids que entiende el servidor. */
export type ReactionId = "aplauso" | "sorpresa" | "risa" | "uf" | "fuego" | "buena-mano";

export interface ReactionKind {
  id: ReactionId;
  symbol: string; // lo que se ve en el bocadillo y en el menú
  label: string; // cómo se lee (lectores de pantalla y descripción del botón)
  text: boolean; // es un texto corto, no un emoji: se dibuja con letras
}

/** La lista cerrada, en el orden del menú. */
export const REACTIONS: readonly ReactionKind[] = [
  { id: "aplauso", symbol: "👏", label: "Aplausos", text: false },
  { id: "sorpresa", symbol: "😮", label: "Sorpresa", text: false },
  { id: "risa", symbol: "😂", label: "Risa", text: false },
  { id: "uf", symbol: "😅", label: "Uf, por poco", text: false },
  { id: "fuego", symbol: "🔥", label: "¡Qué racha!", text: false },
  { id: "buena-mano", symbol: "¡Buena mano!", label: "¡Buena mano!", text: true },
];

export const REACTION_MS = 2500; // cuánto se ve un bocadillo
export const REACTION_EVERY_MS = 2000; // como mucho una reacción cada tanto (el servidor ignora las de más)

/** Una reacción que llega del servidor: quién la manda y cuál es. */
export interface Reaction {
  name: string;
  id: ReactionId;
}

/** Un bocadillo en pantalla. */
export interface ShownReaction extends Reaction {
  key: number; // único: cada bocadillo nuevo se dibuja (y se anima) desde cero
  until: number; // hasta cuándo se ve (milisegundos, como `Date.now()`)
}

export function reactionKind(id: ReactionId): ReactionKind {
  return REACTIONS.find((kind) => kind.id === id)!;
}

/** Lee el aviso del servidor; null si no es una reacción de la lista. */
export function parseReaction(data: unknown): Reaction | null {
  if (typeof data !== "object" || data === null) return null;
  const { name, id } = data as Record<string, unknown>;
  if (typeof name !== "string" || !name) return null;
  const kind = REACTIONS.find((candidate) => candidate.id === id);
  return kind ? { name, id: kind.id } : null;
}

/**
 * Los bocadillos tras llegar una reacción: cada persona tiene como mucho uno,
 * así que el suyo anterior se cambia por el nuevo. Los caducados se quitan.
 */
export function showReaction(
  shown: readonly ShownReaction[],
  reaction: Reaction,
  now: number,
  key: number,
): ShownReaction[] {
  return [
    ...dropExpired(shown, now).filter((bubble) => bubble.name !== reaction.name),
    { ...reaction, key, until: now + REACTION_MS },
  ];
}

/** Quita los bocadillos que ya han cumplido su tiempo. */
export function dropExpired(shown: readonly ShownReaction[], now: number): ShownReaction[] {
  return shown.filter((bubble) => bubble.until > now);
}

/** ¿Hay que esperar para mandar otra? (`last`: cuándo se mandó la anterior, o null). */
export function coolingDown(last: number | null, now: number): boolean {
  return last !== null && now - last < REACTION_EVERY_MS;
}

/** Lo que oye un lector de pantalla: "Ana: Aplausos". */
export function describeReaction(reaction: Reaction): string {
  return `${reaction.name}: ${reactionKind(reaction.id).label}`;
}
