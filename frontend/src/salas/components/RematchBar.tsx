import type { RematchPlayer, SalaView } from "../salas";

interface Props {
  sala: SalaView;
  send: (message: object) => void;
}

/** Cómo está cada uno respecto a la revancha, en pocas palabras. */
function playerState(player: RematchPlayer): { text: string; color: string; mark: string } {
  if (player.accepted) return { text: "Quiere revancha", color: "text-emerald-300", mark: "✓" };
  if (player.short) return { text: "No le llegan las fichas", color: "text-amber-300", mark: "!" };
  if (!player.connected) return { text: "Desconectado", color: "text-stone-500", mark: "·" };
  return { text: "Pensándolo…", color: "text-stone-300", mark: "…" };
}

/**
 * Junto a la mesa final: la revancha. Quien jugó la partida la acepta (o se lo
 * piensa mejor) con un botón; cuando la aceptan todos los conectados, empieza
 * sola, y el anfitrión puede empezarla ya con quienes la han aceptado.
 */
export function RematchBar({ sala, send }: Props) {
  const rematch = sala.rematch;
  if (!rematch) return null;
  const host = sala.you === sala.host;
  const blocked = rematch.problem !== null && !rematch.accepted;
  const together = rematch.players.filter((player) => player.accepted || player.name === sala.you).length;

  return (
    <section
      className="panel flex flex-col gap-2.5 p-3 sm:flex-row sm:flex-wrap sm:items-center sm:gap-x-5"
      aria-label="Revancha"
    >
      <div className="min-w-0 sm:max-w-xs">
        <h2 className="gold-text font-display text-xl font-black">¿Revancha?</h2>
        <p className="hidden text-xs text-stone-400 sm:block">
          Las mismas opciones, los mismos bots y los mismos asientos. Empieza sola cuando la aceptáis todos los que
          estáis conectados.
        </p>
      </div>

      <ul className="flex flex-1 flex-wrap gap-2" aria-label="Quién quiere revancha">
        {rematch.players.map((player) => {
          const state = playerState(player);
          return (
            <li
              key={player.name}
              className={`flex items-center gap-1.5 rounded-full border px-3 py-1 text-sm ${player.accepted ? "border-emerald-400/60 bg-emerald-950/40" : "border-white/15 bg-black/30"}`}
            >
              <span className={`font-black ${state.color}`} aria-hidden>
                {state.mark}
              </span>
              <span className="font-semibold">{player.name}</span>
              {player.name === sala.you && <span className="text-xs text-stone-400">(tú)</span>}
              <span className={`text-xs ${state.color}`}>{state.text}</span>
            </li>
          );
        })}
      </ul>

      <div className="flex flex-wrap items-center gap-2">
        {rematch.eligible && (
          <button
            type="button"
            className={`h-12 px-5 text-base uppercase tracking-wide ${rematch.accepted ? "btn-green" : "btn-gold"}`}
            aria-pressed={rematch.accepted}
            disabled={blocked}
            title={rematch.accepted ? "Aceptada: si cambias de idea, vuelve a pulsar" : "Quiero la revancha"}
            onClick={() => send({ type: "rematch", want: !rematch.accepted })}
          >
            {rematch.accepted ? "✓ Revancha" : "Revancha"}
          </button>
        )}
        {host && rematch.eligible && (
          <button
            type="button"
            className="btn-dark h-12 px-4 text-sm"
            disabled={!rematch.can_start_now}
            title={
              rematch.can_start_now
                ? "Empieza la revancha con quienes la han aceptado; los demás esperan a la siguiente"
                : "Hace falta que al menos otra persona la acepte"
            }
            onClick={() => send({ type: "rematch_now" })}
          >
            Empezar ya{rematch.can_start_now && ` (${together})`}
          </button>
        )}
      </div>

      {(rematch.problem || !rematch.eligible) && (
        <p className="w-full text-sm" role={rematch.problem ? "alert" : undefined}>
          {rematch.problem && (
            <span className="font-semibold text-amber-300">
              {rematch.problem}.{" "}
              {host ? "Puedes bajar las fichas iniciales en las opciones de la sala, más abajo." : ""}
            </span>
          )}
          {!rematch.eligible && (
            <span className="text-amber-100/75">
              La revancha es para quienes jugaron la última partida: tú entrarás en la siguiente.
            </span>
          )}
        </p>
      )}
    </section>
  );
}
