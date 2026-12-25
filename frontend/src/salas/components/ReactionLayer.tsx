import { useEffect, useLayoutEffect, useRef, useState, type RefObject } from "react";
import { createPortal } from "react-dom";
import { describeReaction, reactionKind, type ShownReaction } from "../reactions";

interface Props {
  reactions: ShownReaction[];
  /** Donde se buscan las placas: la página de la sala (no la cabecera). */
  root: RefObject<HTMLElement | null>;
}

const GAP = 6; // px entre el bocadillo y el avatar
const MARGIN = 6; // px que deja libres al borde de la ventana

/**
 * El avatar de quien reacciona: el primero que se vea dentro de la sala. La
 * mesa va antes que las listas de la sala, así que gana su placa; quien no
 * está en la mesa sale en la lista de la sala de espera o de la partida.
 */
function findAnchor(root: HTMLElement, name: string): HTMLElement | null {
  for (const element of root.querySelectorAll<HTMLElement>("[data-reaction-anchor]")) {
    if (element.dataset.reactionAnchor !== name) continue;
    const rect = element.getBoundingClientRect();
    if (rect.width > 0 && rect.height > 0) return element;
  }
  return null;
}

interface Place {
  left: number; // centro del bocadillo, en coordenadas de la página
  top: number;
  below: boolean; // no cabe encima: va debajo del avatar
}

/** Un bocadillo sobre el avatar de quien reacciona. */
function Bubble({ reaction, root }: { reaction: ShownReaction; root: RefObject<HTMLElement | null> }) {
  const bubble = useRef<HTMLDivElement>(null);
  const [place, setPlace] = useState<Place | null>(null);
  const [tick, setTick] = useState(0);

  // Si la ventana cambia de tamaño, se vuelve a colocar.
  useEffect(() => {
    const onResize = () => setTick((value) => value + 1);
    window.addEventListener("resize", onResize);
    return () => window.removeEventListener("resize", onResize);
  }, []);

  // Se coloca antes de pintarse: primero se mide oculto y luego se pone en su sitio.
  useLayoutEffect(() => {
    const anchor = root.current ? findAnchor(root.current, reaction.name) : null;
    const element = bubble.current;
    if (!anchor || !element) {
      setPlace(null);
      return;
    }
    const rect = anchor.getBoundingClientRect();
    const width = element.offsetWidth;
    const height = element.offsetHeight;
    const viewport = document.documentElement.clientWidth;
    const half = width / 2;
    const center = Math.min(Math.max(rect.left + rect.width / 2, MARGIN + half), viewport - MARGIN - half);
    const below = rect.top - GAP - height < MARGIN;
    setPlace({
      left: center + window.scrollX,
      top: (below ? rect.bottom + GAP : rect.top - GAP) + window.scrollY,
      below,
    });
  }, [reaction, root, tick]);

  const kind = reactionKind(reaction.id);
  return (
    <div
      className="pointer-events-none absolute z-40"
      style={{
        left: place?.left ?? 0,
        top: place?.top ?? 0,
        transform: `translate(-50%, ${place?.below ? "0" : "-100%"})`,
        visibility: place ? "visible" : "hidden",
      }}
    >
      <div
        ref={bubble}
        className={`reaction-bubble whitespace-nowrap ${place?.below ? "below" : ""} ${kind.text ? "text-sm font-black text-amber-200" : "text-[1.75rem] leading-none"}`}
        aria-hidden
      >
        {kind.symbol}
      </div>
    </div>
  );
}

/**
 * Los bocadillos de reacción de la sala. Van en una capa plana por encima de
 * todo (también de la mesa en 3D), colocados sobre el avatar de quien los
 * manda. Con las animaciones desactivadas aparecen y desaparecen sin moverse.
 */
export function ReactionLayer({ reactions, root }: Props) {
  const latest = reactions.length > 0 ? reactions[reactions.length - 1] : null;
  return createPortal(
    <>
      {reactions.map((reaction) => (
        <Bubble key={reaction.key} reaction={reaction} root={root} />
      ))}
      {/* Para los lectores de pantalla: "Ana: Aplausos". */}
      <div className="sr-only" aria-live="polite">
        {latest ? describeReaction(latest) : ""}
      </div>
    </>,
    document.body,
  );
}
