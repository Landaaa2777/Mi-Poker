// La guía de cartas de cada modo: qué hace cada una, para consultarla en
// mitad de la partida (el botón "Cartas" de la mano).

import type { Card, Mode } from "./types";

export interface GuideEntry {
  card: Card; // una carta de muestra, solo para dibujarla
  dark?: boolean; // Doble cara: comodín de la cara de sombra
  name: string;
  text: string;
}

export interface Guide {
  title: string;
  entries: GuideEntry[];
  notes: string[]; // reglas que no son de una carta
}

let id = 0;
const sample = (kind: Card["kind"], color: Card["color"], number: number | null = null): Card => ({
  id: id++,
  kind,
  color,
  number,
});

export const GUIDES: Record<Mode, Guide> = {
  clasico: {
    title: "Clásico",
    entries: [
      { card: sample("number", "halo", 7), name: "Números del 0 al 9", text: "Sobre el mismo color o el mismo número." },
      { card: sample("pausa", "panal"), name: "Pausa", text: "El siguiente pierde el turno." },
      { card: sample("remolino", "cumbre"), name: "Remolino", text: "Cambia el sentido. Con dos jugadores, vuelves a jugar." },
      { card: sample("carga", "astro"), name: "Carga +2", text: "El siguiente roba 2 y pierde el turno." },
      { card: sample("camaleon", null), name: "Camaleón", text: "Comodín: eliges el color." },
      {
        card: sample("camaleon4", null),
        name: "Camaleón +4",
        text: "Eliges el color y el siguiente roba 4 y pierde el turno. Solo sin cartas del color de la mesa: si es un farol, se puede desafiar.",
      },
    ],
    notes: [
      "En lugar de jugar puedes robar; si la robada sirve, puedes soltarla en ese turno.",
      "Al quedarte con una carta, pulsa «¡Última!»: si te pillan antes, robas 2.",
    ],
  },
  doble_cara: {
    title: "Doble cara",
    entries: [
      { card: sample("number", "astro", 4), name: "Números del 1 al 9", text: "No hay 0. Sobre el mismo color o el mismo número." },
      { card: sample("carga1", "halo"), name: "Carga +1", text: "Luz. El siguiente roba 1 y pierde el turno." },
      { card: sample("pausa", "panal"), name: "Pausa", text: "Luz. El siguiente pierde el turno." },
      { card: sample("remolino", "cumbre"), name: "Remolino", text: "Cambia el sentido. Con dos jugadores, vuelves a jugar." },
      {
        card: sample("eclipse", "jade"),
        name: "Eclipse",
        text: "Da la vuelta a todo: el descarte, el mazo y todas las manos pasan a la otra cara.",
      },
      { card: sample("camaleon2", null), name: "Camaleón +2", text: "Luz. Eliges el color y el siguiente roba 2. Solo sin cartas del color de la mesa." },
      { card: sample("carga5", "brasa"), name: "Carga +5", text: "Sombra. El siguiente roba 5 y pierde el turno." },
      { card: sample("pausa_total", "ambar"), name: "Pausa total", text: "Sombra. Todos pierden el turno: vuelves a jugar tú." },
      { card: sample("camaleon", null), dark: true, name: "Camaleón", text: "Comodín de las dos caras: eliges el color." },
      {
        card: sample("sabueso", null),
        name: "Camaleón Sabueso",
        text: "Sombra. Eliges el color y el siguiente roba hasta sacar una carta de ese color. Solo sin cartas del color de la mesa.",
      },
    ],
    notes: [
      "De tu mano ves la cara en juego; de las de los demás, la otra cara. Ellos ven la otra cara de las tuyas.",
      "Los comodines que hacen robar se pueden jugar de farol y desafiar, como el +4 del Clásico.",
    ],
  },
  sin_tregua: {
    title: "Sin tregua",
    entries: [
      { card: sample("number", "halo", 7), name: "El 7", text: "Cambias tu mano por la de quien elijas." },
      { card: sample("number", "panal", 0), name: "El 0", text: "Todos pasan su mano al siguiente, en el sentido del juego." },
      { card: sample("pausa", "cumbre"), name: "Pausa", text: "El siguiente pierde el turno." },
      { card: sample("remolino", "astro"), name: "Remolino", text: "Cambia el sentido. Con dos jugadores, vuelves a jugar." },
      { card: sample("pausa_total", "halo"), name: "Pausa total", text: "Todos pierden el turno: vuelves a jugar tú." },
      { card: sample("barrido", "panal"), name: "Barrido", text: "Además de él, sueltas todas tus cartas de su color." },
      {
        card: sample("carga4", "cumbre"),
        name: "Carga +2 y +4",
        text: "Se acumulan: respondes con otra carga igual o mayor, de cualquier color, o robas toda la cuenta.",
      },
      {
        card: sample("camaleon_remolino4", null),
        name: "Camaleón Remolino +4",
        text: "Eliges el color, cambia el sentido y el siguiente en el nuevo sentido roba 4.",
      },
      { card: sample("camaleon10", null), name: "Camaleón +6 y +10", text: "Eliges el color y el siguiente roba 6 o 10 (se acumulan)." },
      {
        card: sample("ruleta", null),
        name: "Camaleón Ruleta",
        text: "El siguiente elige un color y destapa cartas hasta que sale; se las queda todas.",
      },
    ],
    notes: [
      "Si robas, robas hasta sacar una carta que puedas jugar.",
      "Quien llega a 25 cartas queda fuera de la ronda. Gana quien se vacía la mano o el último que queda.",
      "Los comodines se juegan siempre: aquí no hay desafío.",
    ],
  },
};
