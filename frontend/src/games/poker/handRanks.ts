// La tabla de manos del poker, de la mejor a la peor, para consultarla en la
// mesa (botón "Manos"). Los nombres son los mismos que usa el servidor.

export interface HandRank {
  category: number; // de 10 (escalera real) a 1 (carta alta), como en el evaluador del servidor
  name: string;
  example: string[]; // cinco cartas de ejemplo
  uses: number; // cuántas de ellas, desde la primera, forman la jugada (el resto acompañan)
  text: string; // una línea de explicación
}

export const HAND_RANKS: HandRank[] = [
  {
    category: 10,
    name: "Escalera real",
    example: ["As", "Ks", "Qs", "Js", "Ts"],
    uses: 5,
    text: "As, rey, dama, jota y diez del mismo palo. No hay nada mejor.",
  },
  {
    category: 9,
    name: "Escalera de color",
    example: ["9h", "8h", "7h", "6h", "5h"],
    uses: 5,
    text: "Cinco cartas seguidas del mismo palo.",
  },
  {
    category: 8,
    name: "Póker",
    example: ["Qs", "Qh", "Qd", "Qc", "7s"],
    uses: 4,
    text: "Cuatro cartas del mismo valor.",
  },
  {
    category: 7,
    name: "Full",
    example: ["Kh", "Kd", "Ks", "8c", "8d"],
    uses: 5,
    text: "Un trío y una pareja a la vez.",
  },
  {
    category: 6,
    name: "Color",
    example: ["Ad", "Jd", "8d", "6d", "2d"],
    uses: 5,
    text: "Cinco cartas del mismo palo, sin ir seguidas.",
  },
  {
    category: 5,
    name: "Escalera",
    example: ["Th", "9c", "8d", "7s", "6h"],
    uses: 5,
    text: "Cinco cartas seguidas de cualquier palo. El as vale arriba (A-K-Q-J-10) o abajo (5-4-3-2-A).",
  },
  {
    category: 4,
    name: "Trío",
    example: ["7h", "7c", "7d", "Ks", "2h"],
    uses: 3,
    text: "Tres cartas del mismo valor.",
  },
  {
    category: 3,
    name: "Doble pareja",
    example: ["Jh", "Jc", "4d", "4s", "Ah"],
    uses: 4,
    text: "Dos parejas de valores distintos.",
  },
  {
    category: 2,
    name: "Pareja",
    example: ["Ah", "Ac", "9d", "6s", "3h"],
    uses: 2,
    text: "Dos cartas del mismo valor.",
  },
  {
    category: 1,
    name: "Carta alta",
    example: ["Ah", "Qc", "8d", "5s", "3h"],
    uses: 1,
    text: "Ninguna de las anteriores: cuenta la carta más alta.",
  },
];

export const HAND_RANK_NOTES = [
  "Cada uno forma la mejor mano de cinco cartas con sus dos cartas y las cinco comunitarias.",
  "Con la misma jugada gana la de cartas más altas y, si empatan, la de mejores cartas sueltas. Los palos no desempatan: si todo es igual, el bote se reparte.",
];
