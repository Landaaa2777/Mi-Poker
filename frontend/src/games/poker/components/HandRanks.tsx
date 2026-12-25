import { MiniCard } from "../../../shared/cards/MiniCard";
import { Modal, useDialogButton } from "../../../shared/components/Modal";
import { HAND_RANK_NOTES, HAND_RANKS } from "../handRanks";

// Botón pequeño de la cabecera del registro (lo comparten "Manos" y "Ver la última mano").
export const TOOL_BUTTON =
  "rounded-full border border-amber-400/30 bg-black/30 px-2.5 py-0.5 text-[11px] font-semibold text-amber-100 hover:bg-white/10 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-amber-300";

/**
 * El botón "Manos" y su ventana: las diez jugadas del poker, de la mejor a la
 * peor, cada una con un ejemplo. `current` es la categoría de la mano que
 * llevo ahora (se marca en la tabla), o null.
 */
export function HandRanksButton({ current }: { current: number | null }) {
  const dialog = useDialogButton();
  return (
    <>
      <button ref={dialog.button} type="button" aria-haspopup="dialog" className={TOOL_BUTTON} onClick={dialog.show}>
        Manos
      </button>
      {dialog.open && <HandRanks current={current} onClose={dialog.hide} />}
    </>
  );
}

function HandRanks({ current, onClose }: { current: number | null; onClose: () => void }) {
  return (
    <Modal title="Las manos del poker" onClose={onClose} width="max-w-3xl">
      <p className="mt-1 text-sm text-stone-400">De la mejor a la peor. Las cartas apagadas solo acompañan.</p>
      <ol className="quiet-scroll mt-3 grid gap-2 overflow-y-auto pr-1 md:grid-cols-2">
        {HAND_RANKS.map((rank, index) => {
          const mine = rank.category === current;
          return (
            <li
              key={rank.category}
              className={`flex flex-wrap items-center gap-x-3 gap-y-1.5 rounded-xl p-2 ${mine ? "bg-emerald-900/45 ring-1 ring-emerald-300/60" : "bg-black/25"}`}
            >
              <span className="flex gap-0.5" aria-hidden>
                {rank.example.map((card, position) => (
                  <MiniCard key={card} card={card} width={30} dim={position >= rank.uses} />
                ))}
              </span>
              <span className="min-w-40 flex-1 text-sm leading-snug">
                <span className="flex flex-wrap items-center gap-x-2 font-bold text-amber-200">
                  <span>
                    {index + 1}. {rank.name}
                  </span>
                  {mine && (
                    <span className="rounded-full bg-emerald-300/90 px-1.5 text-[10px] font-black uppercase text-emerald-950">
                      Tu mano ahora
                    </span>
                  )}
                </span>
                <span className="text-stone-300">{rank.text}</span>
              </span>
            </li>
          );
        })}
      </ol>
      <ul className="mt-3 list-disc space-y-1 pl-5 text-sm text-stone-300">
        {HAND_RANK_NOTES.map((note) => (
          <li key={note}>{note}</li>
        ))}
      </ul>
    </Modal>
  );
}
