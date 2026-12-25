import { useEffect, useMemo, useState, type CSSProperties } from "react";
import { MiniCard } from "../../../shared/cards/MiniCard";
import { Modal, useDialogButton } from "../../../shared/components/Modal";
import { replaySteps, type ReplayStep } from "../replay";
import type { Frame, SeatFrame } from "../timeline/frame";
import type { GameState } from "../types";
import { TOOL_BUTTON } from "./HandRanks";

const PLAY_EVERY_MS = 1200; // al reproducir, cada paso se ve este tiempo

interface Props {
  hand: GameState; // la última mano terminada, tal como la dejó el servidor
  alert?: string | null; // aviso por encima de la repetición (por ejemplo, que me toca jugar)
}

/** El botón "Ver la última mano" y su ventana con la repetición paso a paso. */
export function HandReplayButton({ hand, alert = null }: Props) {
  const dialog = useDialogButton();
  return (
    <>
      <button ref={dialog.button} type="button" aria-haspopup="dialog" className={TOOL_BUTTON} onClick={dialog.show}>
        Ver la última mano
      </button>
      {dialog.open && <HandReplay hand={hand} alert={alert} onClose={dialog.hide} />}
    </>
  );
}

const TONE_STYLE: Record<ReplayStep["tone"], string> = {
  deal: "text-stone-100",
  board: "text-emerald-300",
  action: "text-stone-100",
  show: "text-amber-100",
  win: "text-amber-300",
};

function HandReplay({ hand, alert, onClose }: Props & { onClose: () => void }) {
  const steps = useMemo(() => replaySteps(hand), [hand]);
  const [index, setIndex] = useState(0);
  const [playing, setPlaying] = useState(false);
  const last = steps.length - 1;
  const step = steps[Math.min(index, last)];

  // Reproducir: un paso detrás de otro hasta el final.
  useEffect(() => {
    if (!playing) return;
    if (index >= last) {
      setPlaying(false);
      return;
    }
    const timer = window.setTimeout(() => setIndex((current) => Math.min(current + 1, last)), PLAY_EVERY_MS);
    return () => window.clearTimeout(timer);
  }, [playing, index, last]);

  // Con las flechas del teclado, paso anterior y siguiente.
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "ArrowRight") {
        setPlaying(false);
        setIndex((current) => Math.min(current + 1, last));
      } else if (event.key === "ArrowLeft") {
        setPlaying(false);
        setIndex((current) => Math.max(current - 1, 0));
      }
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [last]);

  function togglePlay() {
    if (playing) setPlaying(false);
    else {
      if (index >= last) setIndex(0); // desde el final, vuelve a empezar
      setPlaying(true);
    }
  }

  return (
    <Modal title={`La mano ${hand.hand_number}, otra vez`} onClose={onClose} width="max-w-2xl">
      {alert && (
        <p role="alert" className="mt-2 rounded-lg bg-amber-500/90 px-3 py-1.5 text-sm font-bold text-stone-950">
          {alert}
        </p>
      )}

      <div className="quiet-scroll mt-3 flex min-h-0 flex-col gap-3 overflow-y-auto pr-1">
        {/* Qué pasó en este paso. */}
        <div aria-live="polite" className="rounded-xl bg-black/35 px-3 py-2">
          <div className="text-[11px] font-bold uppercase tracking-[0.16em] text-amber-200/70">
            Paso {index + 1} de {steps.length}
          </div>
          <div className={`text-lg font-bold leading-snug ${TONE_STYLE[step.tone]}`}>{step.text}</div>
        </div>

        <Board frame={step.frame} />

        <ul className="flex flex-col gap-1.5">
          {step.frame.seats.map((seat) => (
            <SeatRow key={seat.seat} seat={seat} frame={step.frame} myCards={hand.hole_cards} />
          ))}
        </ul>
      </div>

      <div className="mt-3 grid grid-cols-[auto_1fr_1fr_1fr] gap-1.5 sm:gap-2">
        <button
          type="button"
          className="btn-dark h-11 px-3 text-sm"
          disabled={index === 0}
          onClick={() => {
            setPlaying(false);
            setIndex(0);
          }}
          aria-label="Volver al principio"
          title="Volver al principio"
        >
          ⏮
        </button>
        <button
          type="button"
          className="btn-dark h-11 whitespace-nowrap px-1.5 text-xs sm:px-2 sm:text-sm"
          disabled={index === 0}
          onClick={() => {
            setPlaying(false);
            setIndex((current) => Math.max(current - 1, 0));
          }}
        >
          ◀ Anterior
        </button>
        <button
          type="button"
          className="btn-gold h-11 whitespace-nowrap px-1.5 text-xs sm:px-2 sm:text-sm"
          aria-pressed={playing}
          onClick={togglePlay}
        >
          {playing ? "❚❚ Pausa" : "▶ Reproducir"}
        </button>
        <button
          type="button"
          className="btn-dark h-11 whitespace-nowrap px-1.5 text-xs sm:px-2 sm:text-sm"
          disabled={index >= last}
          onClick={() => {
            setPlaying(false);
            setIndex((current) => Math.min(current + 1, last));
          }}
        >
          Siguiente ▶
        </button>
      </div>
    </Modal>
  );
}

/** Las comunitarias que se veían en ese paso y el bote. */
function Board({ frame }: { frame: Frame }) {
  return (
    <div className="flex flex-wrap items-center justify-center gap-x-4 gap-y-2 rounded-xl bg-[radial-gradient(ellipse_at_center,var(--color-felt-mid),var(--color-felt-deep))] px-3 py-2.5 ring-1 ring-amber-400/30">
      <div className="flex gap-1.5" aria-label="Cartas comunitarias">
        {Array.from({ length: 5 }, (_, position) => {
          const card = frame.board[position];
          return card ? (
            <MiniCard key={card} card={card} width={40} />
          ) : (
            <span key={position} className="card inline-block rounded-md border border-dashed border-white/25" style={{ "--card-w": "40px" } as CSSProperties} />
          );
        })}
      </div>
      <div className="flex flex-col items-center">
        <span className="text-[11px] font-bold uppercase tracking-[0.22em] text-amber-100/85">Bote</span>
        <span className="rounded-full border border-amber-400/55 bg-black/60 px-3 text-base font-black tabular-nums text-amber-200">
          {frame.pot}
        </span>
      </div>
    </div>
  );
}

/** Un jugador en ese paso: su nombre, sus fichas, sus cartas y lo último que hizo. */
function SeatRow({ seat, frame, myCards }: { seat: SeatFrame; frame: Frame; myCards: string[] }) {
  const acting = frame.actingSeat === seat.seat;
  const folded = seat.status === "folded";
  // Mis cartas las veo siempre, también después de retirarme (apagadas).
  const cards = seat.isHuman && folded && myCards.length === 2 ? myCards : seat.cards;
  const badges = [
    frame.buttonSeat === seat.seat ? "D" : null,
    frame.smallBlindSeat === seat.seat ? "CP" : frame.bigBlindSeat === seat.seat ? "CG" : null,
  ].filter(Boolean);

  let note: { text: string; style: string } | null = null;
  if (seat.won > 0) note = { text: `+${seat.won}`, style: "bg-gradient-to-b from-amber-200 to-amber-500 font-black text-stone-900" };
  else if (folded) note = { text: "Retirado", style: "text-white/55" };
  else if (seat.status === "out") note = { text: "Sin fichas", style: "text-white/55" };
  else if (seat.action) note = { text: seat.action, style: "bg-black/45 text-white/90" };
  else if (seat.status === "all_in") note = { text: "All-in", style: "font-semibold text-amber-200" };

  return (
    <li
      className={`flex items-center gap-2 rounded-xl bg-black/30 px-2 py-1 ring-1 ${seat.won > 0 ? "ring-emerald-400/80" : acting ? "ring-amber-300/80" : "ring-white/10"} ${seat.status === "out" ? "opacity-55" : ""}`}
    >
      <div className="min-w-0 flex-1 leading-tight">
        <div className="flex items-center gap-1.5">
          <span className="truncate text-sm font-semibold">{seat.isHuman ? `${seat.name} (tú)` : seat.name}</span>
          {badges.map((badge) => (
            <span key={badge} className="rounded bg-white/15 px-1 text-[10px] font-bold">
              {badge}
            </span>
          ))}
        </div>
        <div className="flex flex-wrap items-baseline gap-x-2 text-xs">
          <span className="font-semibold tabular-nums text-amber-300">{seat.stack}</span>
          {seat.bet > 0 && <span className="tabular-nums text-stone-300">en la mesa: {seat.bet}</span>}
          {seat.handName && <span className="font-semibold text-amber-200">{seat.handName}</span>}
        </div>
      </div>
      <span className="flex min-w-[60px] justify-end gap-1">
        {cards.map((card, position) => (
          <MiniCard key={position} card={card} width={28} dim={folded} />
        ))}
      </span>
      <span className="flex w-20 shrink-0 justify-end sm:w-24">
        {note && <span className={`truncate rounded-full px-2 py-0.5 text-xs ${note.style}`}>{note.text}</span>}
      </span>
    </li>
  );
}
