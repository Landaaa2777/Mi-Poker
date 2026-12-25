// Estadísticas de los juegos en el perfil (blackjack, Prisma y los que vengan;
// el poker tiene las suyas aparte). El servidor manda, para cada juego, sus
// cifras ya juntadas y cómo enseñarlas (ver backend/core/stats.py): aquí solo se
// les da formato. Así un juego nuevo con estadísticas sale en el perfil sin
// tocar nada de la web.

import { formatChips } from "./format";

/** "count": un número; "chips": fichas; "signed": fichas con signo, como un balance. */
export type StatFormat = "count" | "chips" | "signed";

/** Una cifra y cómo se enseña. */
export interface StatField {
  key: string;
  label: string; // "Rondas ganadas"
  note: string; // texto pequeño de debajo
  format: StatFormat;
  share: string; // si no va vacío: esta cifra es una parte de esa otra ("45 % de las jugadas")
  out_of: string; // si no va vacío: se compara con esa otra ("de 12 dobladas")
  column: string; // si no va vacío: título de su columna en las tablas de los desgloses
  tile: boolean; // sale como recuadro en el total
}

export type StatValues = Record<string, number>;

/** Una fila de un desglose: un nivel de los rivales, las salas con amigos, un modo… */
export interface StatRowEntry {
  id: string;
  name: string;
  stats: StatValues;
}

export interface StatBreakdown {
  title: string; // "Según el nivel de los rivales"
  heading: string; // título de la primera columna: "Nivel", "Modo"…
  rows: StatRowEntry[]; // solo lo jugado
}

/** Las estadísticas de un juego, tal como llegan en el perfil. */
export interface GameStatsSection {
  id: string;
  name: string; // nombre del juego, para su pestaña
  played: string; // la cifra que dice si se ha jugado algo
  empty: string; // qué decir si todavía no hay nada
  fields: StatField[];
  total: StatValues;
  breakdowns: StatBreakdown[];
}

/** Qué parte es `part` de `whole`, en tanto por ciento redondeado; 0 si no hay nada. */
export function percent(part: number, whole: number): number {
  return whole > 0 ? Math.round((100 * part) / whole) : 0;
}

const MINUS = "−"; // el signo menos de verdad, no el guion

/** Una cifra con su formato: "1.200", "+1.200", "−300". */
export function formatStat(value: number, format: StatFormat): string {
  if (format === "signed" && value > 0) return `+${formatChips(value)}`;
  if (value < 0) return `${MINUS}${formatChips(-value)}`;
  return formatChips(value);
}

/** Si un balance va a favor o en contra (para darle color); null si no es un balance o es 0. */
export function trend(value: number, format: StatFormat): "gain" | "loss" | null {
  if (format !== "signed" || value === 0) return null;
  return value > 0 ? "gain" : "loss";
}

function value(stats: StatValues, key: string): number {
  return stats[key] ?? 0;
}

/** El texto de debajo de un recuadro: "45 % de las jugadas", "de 12 dobladas" o la nota tal cual. */
export function statNote(field: StatField, stats: StatValues): string {
  if (field.share) return `${percent(value(stats, field.key), value(stats, field.share))} % ${field.note}`.trim();
  if (field.out_of) return `de ${formatChips(value(stats, field.out_of))} ${field.note}`.trim();
  return field.note;
}

/** Lo que acompaña a una cifra en una celda de tabla: "(45 %)", "de 12" o nada. */
export function cellNote(field: StatField, stats: StatValues): string | null {
  if (field.share) return `(${percent(value(stats, field.key), value(stats, field.share))} %)`;
  if (field.out_of) return `de ${formatChips(value(stats, field.out_of))}`;
  return null;
}

/** Las cifras que salen como recuadros del total, en su orden. */
export function tiles(section: GameStatsSection): StatField[] {
  return section.fields.filter((field) => field.tile);
}

/** Las cifras que salen como columnas de las tablas de los desgloses. */
export function columns(section: GameStatsSection): StatField[] {
  return section.fields.filter((field) => field.column);
}

/** ¿Ha terminado algo en este juego? Si no, el perfil dice que todavía no hay nada. */
export function hasPlayed(section: GameStatsSection): boolean {
  return value(section.total, section.played) > 0;
}

function isSection(item: unknown): item is GameStatsSection {
  if (typeof item !== "object" || item === null) return false;
  const section = item as Partial<GameStatsSection>;
  return (
    typeof section.id === "string" &&
    typeof section.name === "string" &&
    Array.isArray(section.fields) &&
    typeof section.total === "object" &&
    section.total !== null &&
    Array.isArray(section.breakdowns)
  );
}

/** Las secciones de los juegos que vienen bien formadas (lo demás se descarta sin romper el perfil). */
export function readSections(data: unknown): GameStatsSection[] {
  return Array.isArray(data) ? data.filter(isSection) : [];
}
