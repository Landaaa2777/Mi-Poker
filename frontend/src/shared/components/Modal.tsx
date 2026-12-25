import { useEffect, useId, useRef, useState, type ReactNode } from "react";

// Lo que se puede enfocar con Tab dentro de la ventana.
const FOCUSABLE = 'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])';

interface Props {
  title: ReactNode;
  onClose: () => void;
  children: ReactNode;
  /** Clases de ancho de la ventana. */
  width?: string;
  /** Algo más en la cabecera, junto al botón Cerrar. */
  extra?: ReactNode;
}

/**
 * Ventana sobre la mesa, con el mismo patrón que la guía de cartas de Prisma:
 * al abrirla el foco va a "Cerrar" y, con Tab, no sale de ella; se cierra con
 * Escape, con el botón o pulsando fuera. Quien la abre devuelve el foco a su
 * botón al cerrarla (ver `useDialogButton`).
 */
export function Modal({ title, onClose, children, width = "max-w-2xl", extra }: Props) {
  const titleId = useId();
  const box = useRef<HTMLDivElement>(null);
  const close = useRef<HTMLButtonElement>(null);
  // La función de cerrar puede cambiar en cada dibujo; el teclado usa siempre la última.
  const onCloseRef = useRef(onClose);
  onCloseRef.current = onClose;
  const pressedOutside = useRef(false); // se empezó a pulsar fuera de la ventana

  useEffect(() => {
    close.current?.focus();
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        event.preventDefault();
        onCloseRef.current();
        return;
      }
      if (event.key !== "Tab" || !box.current) return;
      // Foco atrapado: de la última pieza se vuelve a la primera, y al revés.
      const pieces = [...box.current.querySelectorAll<HTMLElement>(FOCUSABLE)].filter(
        (piece) => !piece.hasAttribute("disabled") && piece.getClientRects().length > 0,
      );
      if (pieces.length === 0) return;
      const first = pieces[0];
      const last = pieces[pieces.length - 1];
      const inside = box.current.contains(document.activeElement);
      if (event.shiftKey && (document.activeElement === first || !inside)) {
        event.preventDefault();
        last.focus();
      } else if (!event.shiftKey && (document.activeElement === last || !inside)) {
        event.preventDefault();
        first.focus();
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, []);

  return (
    <div
      className="fixed inset-0 z-[80] flex items-center justify-center bg-black/70 p-3 sm:p-4"
      // Pulsar fuera cierra, al soltar: así el clic no cae en lo que hay debajo
      // (por ejemplo, un botón de la mesa). Solo si también se empezó a pulsar
      // fuera, para que arrastrar desde dentro no la cierre.
      onPointerDown={(event) => {
        pressedOutside.current = event.target === event.currentTarget;
      }}
      onMouseDown={(event) => {
        // El foco no se va a la página: al cerrar, vuelve al botón que la abrió.
        if (event.target === event.currentTarget) event.preventDefault();
      }}
      onClick={(event) => {
        if (pressedOutside.current && event.target === event.currentTarget) onClose();
        pressedOutside.current = false;
      }}
    >
      <div
        ref={box}
        role="dialog"
        aria-modal="true"
        aria-labelledby={titleId}
        className={`panel pop-in flex max-h-[92vh] w-full flex-col p-4 sm:p-5 ${width}`}
      >
        <div className="flex items-start justify-between gap-3">
          <h2 id={titleId} className="gold-text text-xl font-black">
            {title}
          </h2>
          <div className="flex shrink-0 items-center gap-2">
            {extra}
            <button ref={close} type="button" className="btn-dark h-9 px-3 text-sm" onClick={onClose}>
              Cerrar
            </button>
          </div>
        </div>
        {children}
      </div>
    </div>
  );
}

/** El estado de un botón que abre una ventana y recupera el foco al cerrarla. */
export function useDialogButton() {
  const [open, setOpen] = useState(false);
  const button = useRef<HTMLButtonElement>(null);
  return {
    open,
    button,
    show: () => setOpen(true),
    hide: () => {
      setOpen(false);
      button.current?.focus();
    },
  };
}
