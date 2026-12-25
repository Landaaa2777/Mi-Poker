import { useEffect, useRef, useState, type KeyboardEvent } from "react";
import { REACTION_EVERY_MS, REACTIONS, type ReactionId } from "../reactions";

interface Props {
  /** Manda la reacción; devuelve false si aún hay que esperar. */
  onReact: (id: ReactionId) => boolean;
}

const MENU_WIDTH = 268; // px: lo que ocupa el menú abierto (para que no se salga de la pantalla)

/** Bocadillo con una cara sonriente, dibujado por código. */
function ReactIcon() {
  return (
    <svg viewBox="0 0 24 24" className="h-5 w-5" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round" aria-hidden>
      <path d="M4.5 5.5h15a1.5 1.5 0 0 1 1.5 1.5v9a1.5 1.5 0 0 1-1.5 1.5H11l-4.5 3.5V17.5h-2A1.5 1.5 0 0 1 3 16V7a1.5 1.5 0 0 1 1.5-1.5z" />
      <path d="M9 13.2c1.6 1.4 4.4 1.4 6 0" />
      <circle cx="9.4" cy="9.9" r="0.9" fill="currentColor" stroke="none" />
      <circle cx="14.6" cy="9.9" r="0.9" fill="currentColor" stroke="none" />
    </svg>
  );
}

/**
 * Botón pequeño de las salas que abre las reacciones rápidas: una lista
 * cerrada, sin texto libre. Con el teclado: Intro abre, las flechas se mueven
 * por el menú y Escape lo cierra.
 */
export function ReactionPicker({ onReact }: Props) {
  const [open, setOpen] = useState(false);
  const [alignLeft, setAlignLeft] = useState(false);
  const [cooling, setCooling] = useState(false);
  const container = useRef<HTMLDivElement>(null);
  const trigger = useRef<HTMLButtonElement>(null);
  const items = useRef<(HTMLButtonElement | null)[]>([]);
  const coolTimer = useRef<number | undefined>(undefined);

  useEffect(() => () => window.clearTimeout(coolTimer.current), []);

  // Al abrirse, el foco va a la primera reacción; se cierra al pulsar fuera.
  useEffect(() => {
    if (!open) return;
    items.current[0]?.focus();
    const onPointer = (event: PointerEvent) => {
      if (!container.current?.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("pointerdown", onPointer);
    return () => document.removeEventListener("pointerdown", onPointer);
  }, [open]);

  function toggle() {
    if (!open) {
      // En pantallas estrechas el botón puede quedar a la izquierda: el menú se abre hacia la derecha.
      const rect = trigger.current?.getBoundingClientRect();
      setAlignLeft(rect !== undefined && rect.right < MENU_WIDTH + 8);
    }
    setOpen((current) => !current);
  }

  function close(focusTrigger: boolean) {
    setOpen(false);
    if (focusTrigger) trigger.current?.focus();
  }

  function pick(id: ReactionId) {
    if (cooling) return;
    if (onReact(id)) {
      setCooling(true);
      window.clearTimeout(coolTimer.current);
      coolTimer.current = window.setTimeout(() => setCooling(false), REACTION_EVERY_MS);
    }
    close(true);
  }

  function onMenuKey(event: KeyboardEvent<HTMLDivElement>) {
    const list = items.current.filter((item): item is HTMLButtonElement => item !== null);
    const at = list.indexOf(document.activeElement as HTMLButtonElement);
    let next: number | null = null;
    if (event.key === "ArrowRight" || event.key === "ArrowDown") next = (at + 1) % list.length;
    else if (event.key === "ArrowLeft" || event.key === "ArrowUp") next = (at - 1 + list.length) % list.length;
    else if (event.key === "Home") next = 0;
    else if (event.key === "End") next = list.length - 1;
    else if (event.key === "Escape") {
      event.preventDefault();
      close(true);
      return;
    } else if (event.key === "Tab") {
      setOpen(false); // el foco sigue su camino
      return;
    }
    if (next !== null) {
      event.preventDefault();
      list[next].focus();
    }
  }

  const emojis = REACTIONS.filter((kind) => !kind.text);
  const texts = REACTIONS.filter((kind) => kind.text);

  return (
    <div ref={container} className="relative">
      <button
        ref={trigger}
        type="button"
        className={`btn-dark flex h-9 w-9 items-center justify-center ${cooling ? "opacity-60" : ""}`}
        aria-haspopup="menu"
        aria-expanded={open}
        aria-controls="reaction-menu"
        aria-label="Reacciones"
        title={cooling ? "Espera un momento para reaccionar otra vez" : "Reacciones"}
        onClick={toggle}
      >
        <ReactIcon />
      </button>
      {open && (
        <div
          id="reaction-menu"
          role="menu"
          aria-label="Reacciones"
          className={`panel absolute top-full z-30 mt-2 flex flex-col gap-1.5 p-2 shadow-2xl ${alignLeft ? "left-0" : "right-0"}`}
          style={{ width: MENU_WIDTH }}
          onKeyDown={onMenuKey}
        >
          <div className="grid grid-cols-5 gap-1">
            {emojis.map((kind, index) => (
              <button
                key={kind.id}
                ref={(element) => {
                  items.current[index] = element;
                }}
                type="button"
                role="menuitem"
                aria-label={kind.label}
                aria-disabled={cooling}
                title={kind.label}
                className={`flex h-12 items-center justify-center rounded-xl text-[1.7rem] leading-none hover:bg-white/10 focus-visible:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 ${cooling ? "opacity-45" : ""}`}
                onClick={() => pick(kind.id)}
              >
                {kind.symbol}
              </button>
            ))}
          </div>
          {texts.map((kind, index) => (
            <button
              key={kind.id}
              ref={(element) => {
                items.current[emojis.length + index] = element;
              }}
              type="button"
              role="menuitem"
              aria-disabled={cooling}
              className={`h-10 rounded-xl border border-amber-400/35 text-sm font-black text-amber-200 hover:bg-white/10 focus-visible:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300 ${cooling ? "opacity-45" : ""}`}
              onClick={() => pick(kind.id)}
            >
              {kind.symbol}
            </button>
          ))}
          {cooling && <p className="px-1 text-center text-[11px] text-stone-400">Un momento para la siguiente…</p>}
        </div>
      )}
    </div>
  );
}
