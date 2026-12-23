import { useLayoutEffect, useRef, useState, type CSSProperties } from "react";
import { usePlatformSettings } from "../../../shared/SettingsContext";
import { cardName } from "../cardArt";
import { sortHand } from "../handOrder";
import { PrismaCard } from "../PrismaCard";
import type { Card, Mode } from "../types";
import { CardGuideButton } from "./CardGuide";

interface Props {
  cards: Card[];
  playable: number[]; // ids de las que puedo jugar ahora
  drawn: number | null; // la que acabo de robar (se resalta)
  disabled: boolean;
  /** No es mi turno: las cartas se ven enteras (se apagan solo las que no puedo jugar en mi turno). */
  idle?: boolean;
  onPlay: (card: Card) => void;
  night?: boolean; // Doble cara: se juega por la cara de sombra
  from?: string; // de dónde llegan las cartas nuevas, si no es el mazo (un 7 o un 0)
  mode?: Mode; // para la guía de cartas del modo (botón "Cartas")
}

const MAX_GAP = 8; // separación entre cartas cuando caben todas sin solaparse

/**
 * Mi mano, en grande y debajo de la mesa. Si no caben, las cartas se solapan.
 * En mi turno, las que se pueden jugar se levantan un poco y las demás se
 * oscurecen (sin transparencia: solapadas, se veían unas a través de otras).
 * Cada carta es un botón: se juega con un clic, o con el teclado (Tab y Enter).
 * Por defecto se enseña ordenada por palo; el botón de arriba lo cambia y se
 * guarda en las preferencias.
 */
export function Hand({ cards, playable, drawn, disabled, idle = false, onPlay, night = false, from, mode }: Props) {
  const { view, settings, update } = usePlatformSettings();
  const shown = settings.sortHand ? sortHand(cards) : cards;
  const box = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(800);

  useLayoutEffect(() => {
    const element = box.current;
    if (!element) return;
    const update = () => setWidth(element.clientWidth);
    update();
    const observer = new ResizeObserver(update);
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const card = width < 520 ? 62 : 84; // ancho de cada carta
  const space = width - 24;
  const step = cards.length > 1 ? Math.min(card + MAX_GAP, (space - card) / (cards.length - 1)) : 0;

  return (
    // En 3D las cartas se sostienen inclinadas, con su canto, su brillo y su sombra.
    <section className="panel relative px-3 pb-3 pt-7" aria-label="Tus cartas" data-view={view}>
      {mode && <CardGuideButton mode={mode} className="absolute left-3 top-1.5 z-[70]" />}
      {cards.length > 1 && (
        <button
          type="button"
          aria-pressed={settings.sortHand}
          title={settings.sortHand ? "Enseñar las cartas en el orden en que llegan" : "Ordenar las cartas por palo"}
          className={`absolute right-3 top-1.5 z-[70] rounded-full border px-2.5 py-0.5 text-[11px] font-semibold ${settings.sortHand ? "border-amber-400/60 text-amber-200" : "border-white/15 text-stone-300"} hover:bg-white/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300`}
          onClick={() => update({ sortHand: !settings.sortHand })}
        >
          {settings.sortHand ? "Ordenadas por palo" : "Ordenar por palo"}
        </button>
      )}
      <div
        ref={box}
        data-zone="prisma-hand"
        className="hand-row flex justify-center"
        style={{ "--card-w": `${card}px`, minHeight: card * 1.4 + 8 } as CSSProperties}
      >
        {shown.map((item, index) => {
          const canPlay = !disabled && playable.includes(item.id);
          const dim = !canPlay && !idle;
          return (
            <button
              key={item.id}
              type="button"
              disabled={!canPlay}
              onClick={() => onPlay(item)}
              className={`hand-card relative rounded-lg outline-none focus-visible:ring-4 focus-visible:ring-amber-300 ${canPlay ? "playable" : dim ? "brightness-[0.55] saturate-50" : ""} ${item.id === drawn ? "just-drawn" : ""}`}
              style={{ marginLeft: index === 0 ? 0 : step - card, zIndex: index }}
              aria-label={canPlay ? `Jugar ${cardName(item)}` : `${cardName(item)} (ahora no se puede jugar)`}
            >
              <PrismaCard card={item} enter="deal" from={from} night={night} />
            </button>
          );
        })}
        {cards.length === 0 && <p className="self-center text-sm text-stone-400">Sin cartas</p>}
      </div>
    </section>
  );
}
