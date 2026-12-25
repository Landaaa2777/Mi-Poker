import type { CSSProperties } from "react";
import { cardLabel } from "../format";
import { CardFace, CompactFace } from "./CardFace";

const FULL_ART_FROM = 56; // ancho (px) desde el que se dibuja la carta entera; más pequeña, valor y palo

/**
 * Una carta quieta de la baraja clásica, para tablas y repeticiones: sin
 * vuelos ni giros. `null` es una carta boca abajo. `dim` la apaga un poco (por
 * ejemplo, las cartas sueltas que no forman la jugada).
 */
export function MiniCard({ card, width = 34, dim = false }: { card: string | null; width?: number; dim?: boolean }) {
  const style = { "--card-w": `${width}px` } as CSSProperties;
  if (card === null) {
    return <span className="card card-back relative inline-block shrink-0" style={style} role="img" aria-label="Carta boca abajo" />;
  }
  return (
    <span
      className={`card card-face relative inline-block shrink-0 select-none overflow-hidden ${dim ? "opacity-45" : ""}`}
      style={style}
      role="img"
      aria-label={cardLabel(card)}
    >
      {width >= FULL_ART_FROM ? <CardFace card={card} /> : <CompactFace card={card} />}
    </span>
  );
}
