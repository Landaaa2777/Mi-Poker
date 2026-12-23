import { useEffect, useId, useRef, useState, type CSSProperties } from "react";
import { CardFaceArt } from "../cardArt";
import { GUIDES } from "../guide";
import type { Mode } from "../types";

/**
 * El botón "Cartas" y su ventana: qué hace cada carta del modo en juego, para
 * consultarlo sin salir de la partida. Se cierra con Escape, con el botón o
 * pulsando fuera.
 */
export function CardGuideButton({ mode, className = "" }: { mode: Mode; className?: string }) {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  return (
    <>
      <button
        ref={button}
        type="button"
        aria-haspopup="dialog"
        className={`rounded-full border border-white/15 px-2.5 py-0.5 text-[11px] font-semibold text-stone-300 hover:bg-white/5 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 ${className}`}
        onClick={() => setOpen(true)}
      >
        Cartas
      </button>
      {open && (
        <CardGuide
          mode={mode}
          onClose={() => {
            setOpen(false);
            button.current?.focus();
          }}
        />
      )}
    </>
  );
}

function CardGuide({ mode, onClose }: { mode: Mode; onClose: () => void }) {
  const titleId = useId();
  const close = useRef<HTMLButtonElement>(null);
  const guide = GUIDES[mode];

  useEffect(() => {
    close.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-[80] flex items-center justify-center bg-black/70 p-4"
      onPointerDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className="panel pop-in flex max-h-[88vh] w-full max-w-2xl flex-col p-5"
      >
        <div className="flex items-start justify-between gap-3">
          <h2 id={titleId} className="gold-text text-xl font-black">
            Las cartas de {guide.title}
          </h2>
          <button ref={close} type="button" className="btn-dark h-9 px-3 text-sm" onClick={onClose}>
            Cerrar
          </button>
        </div>
        <ul className="quiet-scroll mt-4 grid gap-3 overflow-y-auto pr-1 sm:grid-cols-2">
          {guide.entries.map(({ card, dark, name, text }) => (
            <li key={name} className="flex items-center gap-3 rounded-xl bg-black/25 p-2">
              <span
                className="block shrink-0 overflow-hidden rounded-md shadow-md"
                style={{ width: 44, height: 62 } as CSSProperties}
                aria-hidden
              >
                <CardFaceArt card={card} dark={dark} />
              </span>
              <span className="text-sm leading-snug">
                <span className="block font-bold text-amber-200">{name}</span>
                <span className="text-stone-300">{text}</span>
              </span>
            </li>
          ))}
        </ul>
        <ul className="mt-4 list-disc space-y-1 pl-5 text-sm text-stone-300">
          {guide.notes.map((note) => (
            <li key={note}>{note}</li>
          ))}
        </ul>
      </div>
    </div>
  );
}
