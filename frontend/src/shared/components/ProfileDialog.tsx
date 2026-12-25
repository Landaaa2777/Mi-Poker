import { useEffect, useId, useRef, useState, type KeyboardEvent as ReactKeyboardEvent } from "react";
import { DAILY_CHIPS, fetchProfile, percent, type LevelStats, type Profile, type Stats, type User } from "../account";
import { describeArrival, formatChips } from "../format";
import { useNow } from "../useClock";
import { Avatar } from "./Avatar";
import { EmptyStats, GameStatsPanel, StatTile } from "./GameStatsPanel";

interface Props {
  user: User;
  balance: number | null; // el saldo tal como debe verse ahora
  onClose: () => void;
  onSignOut: () => void;
}

const dateFormat = new Intl.DateTimeFormat("es", { day: "numeric", month: "long", year: "numeric" });

const POKER = "poker"; // la pestaña del poker: sus estadísticas van aparte

/** Las estadísticas del poker: el total y el desglose por nivel de los rivales. */
function PokerStats({ total, levels }: { total: Stats; levels: LevelStats[] }) {
  if (total.hands_played === 0) {
    return (
      <EmptyStats>
        Todavía no has terminado ninguna mano de poker con esta cuenta. Juega una y vuelve por aquí.
      </EmptyStats>
    );
  }
  return (
    <>
      <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3">
        <StatTile label="Manos jugadas">{formatChips(total.hands_played)}</StatTile>
        <StatTile label="Manos ganadas" note={`${percent(total.hands_won, total.hands_played)} % de las jugadas`}>
          {formatChips(total.hands_won)}
        </StatTile>
        <StatTile label="Mayor bote ganado" note="fichas, en una mano">
          {formatChips(total.biggest_win)}
        </StatTile>
        <StatTile label="Mejor mano" note={total.best_hand ? "enseñada en un showdown" : undefined}>
          {total.best_hand ?? "—"}
        </StatTile>
        <StatTile label="Partidas jugadas">{formatChips(total.games_played)}</StatTile>
        <StatTile label="Partidas ganadas" note="dejando sin fichas a todos">
          {formatChips(total.games_won)}
        </StatTile>
      </div>

      <h3 className="mt-5 text-xs font-bold uppercase tracking-[0.16em] text-amber-200/75">
        Según el nivel de los rivales
      </h3>
      <table className="mt-2 w-full text-sm tabular-nums">
        <thead>
          <tr className="text-left text-xs text-stone-400">
            <th scope="col" className="py-1 font-semibold">
              Nivel
            </th>
            <th scope="col" className="py-1 text-right font-semibold">
              Manos
            </th>
            <th scope="col" className="py-1 text-right font-semibold">
              Ganadas
            </th>
            <th scope="col" className="py-1 text-right font-semibold">
              Partidas ganadas
            </th>
          </tr>
        </thead>
        <tbody>
          {levels.map((level) => (
            <tr key={level.difficulty} className="border-t border-amber-400/15">
              <th scope="row" className="py-1.5 text-left font-semibold text-amber-100">
                {level.name}
              </th>
              <td className="py-1.5 text-right">{formatChips(level.hands_played)}</td>
              <td className="py-1.5 text-right">
                {formatChips(level.hands_won)}
                <span className="text-stone-400"> ({percent(level.hands_won, level.hands_played)} %)</span>
              </td>
              <td className="py-1.5 text-right">
                {formatChips(level.games_won)}
                <span className="text-stone-400"> de {formatChips(level.games_played)}</span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </>
  );
}

/** Ventana de perfil: quién soy y cómo me ha ido en cada juego, con una pestaña por juego. */
export function ProfileDialog({ user, balance, onClose, onSignOut }: Props) {
  const [profile, setProfile] = useState<Profile | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const title = useId();
  const tabsId = useId();
  const now = useNow();
  const [tab, setTab] = useState(POKER);
  const tabButtons = useRef<(HTMLButtonElement | null)[]>([]);

  // Se pide cada vez que se abre: las estadísticas cambian con cada mano.
  useEffect(() => {
    let closed = false;
    void fetchProfile().then((result) => {
      if (closed) return;
      if (result.ok) setProfile(result.profile);
      else setProblem(result.message);
    });
    return () => {
      closed = true;
    };
  }, []);

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") onClose();
    };
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [onClose]);

  const since = profile?.user.member_since;
  // Una pestaña por juego: el poker primero y luego los demás, en el orden del menú.
  const tabs = profile ? [{ id: POKER, name: "Poker" }, ...profile.games.map(({ id, name }) => ({ id, name }))] : [];
  const current = tabs.some((entry) => entry.id === tab) ? tab : POKER;
  const game = profile?.games.find((entry) => entry.id === current);

  // Pestañas accesibles: con las flechas se va a la de al lado; Inicio y Fin, a la primera y la última.
  function onTabKey(event: ReactKeyboardEvent<HTMLDivElement>) {
    const index = tabs.findIndex((entry) => entry.id === current);
    const moves: Record<string, number> = {
      ArrowRight: index + 1,
      ArrowLeft: index - 1,
      Home: 0,
      End: tabs.length - 1,
    };
    const next = moves[event.key];
    if (next === undefined) return;
    event.preventDefault();
    const target = (next + tabs.length) % tabs.length;
    setTab(tabs[target].id);
    tabButtons.current[target]?.focus();
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-black/75 p-4"
      onPointerDown={(event) => {
        if (event.target === event.currentTarget) onClose();
      }}
    >
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby={title}
        className="panel pop-in quiet-scroll max-h-full w-full max-w-lg overflow-y-auto p-5"
      >
        <div className="flex items-center gap-3">
          <Avatar name={user.username} size={52} ring="ring-amber-300/70" />
          <div className="min-w-0 flex-1">
            <h2 id={title} className="gold-text truncate text-xl font-black">
              {user.username}
            </h2>
            <p className="text-xs text-stone-400">
              {since ? `Cuenta creada el ${dateFormat.format(new Date(since * 1000))}` : " "}
            </p>
            {profile?.user.email && (
              <p className="truncate text-xs text-stone-400">Correo: {profile.user.email}</p>
            )}
          </div>
          <button className="btn-dark h-8 w-8 shrink-0 text-sm" aria-label="Cerrar" onClick={onClose}>
            ✕
          </button>
        </div>

        {balance !== null && (
          <div className="mt-4 flex items-baseline justify-between rounded-xl border border-amber-400/40 bg-black/45 px-4 py-3">
            <span className="text-[11px] font-bold uppercase tracking-[0.14em] text-amber-200/70">
              Saldo
            </span>
            <span className="text-2xl font-black tabular-nums text-amber-300">
              {formatChips(balance)}
              <span className="ml-1.5 text-xs font-semibold text-stone-400">fichas virtuales</span>
            </span>
          </div>
        )}
        {user.next_chips_at !== null && (
          <p className="mt-2 text-xs text-stone-400">
            Fichas diarias: cada día que entras, al día siguiente te llegan{" "}
            {formatChips(DAILY_CHIPS)} fichas. Las próximas llegan{" "}
            {describeArrival(user.next_chips_at, now)}.
          </p>
        )}

        {problem && (
          <p role="alert" className="mt-4 text-sm font-semibold text-amber-300">
            {problem}
          </p>
        )}
        {!profile && !problem && <p className="mt-4 text-sm text-stone-400">Cargando…</p>}

        {profile && (
          <>
            <div
              role="tablist"
              aria-label="Estadísticas de cada juego"
              className="mt-4 flex overflow-hidden rounded-full border border-amber-400/40 bg-black/50 text-sm font-extrabold"
              onKeyDown={onTabKey}
            >
              {tabs.map((entry, index) => {
                const selected = entry.id === current;
                return (
                  <button
                    key={entry.id}
                    ref={(button) => {
                      tabButtons.current[index] = button;
                    }}
                    type="button"
                    role="tab"
                    id={`${tabsId}-tab-${entry.id}`}
                    aria-selected={selected}
                    aria-controls={`${tabsId}-panel-${entry.id}`}
                    tabIndex={selected ? 0 : -1}
                    className={`min-w-0 flex-1 truncate px-2 py-2 ${
                      selected
                        ? "bg-gradient-to-b from-btn-gold-top to-btn-gold-bottom text-ink-dark"
                        : "text-amber-100 hover:bg-white/10"
                    }`}
                    onClick={() => setTab(entry.id)}
                  >
                    {entry.name}
                  </button>
                );
              })}
            </div>
            <div
              role="tabpanel"
              id={`${tabsId}-panel-${current}`}
              aria-labelledby={`${tabsId}-tab-${current}`}
              tabIndex={0}
              className="rounded-xl focus-visible:outline-2 focus-visible:outline-offset-4 focus-visible:outline-amber-300"
            >
              {game ? (
                <GameStatsPanel section={game} />
              ) : (
                <PokerStats total={profile.stats.total} levels={profile.stats.levels} />
              )}
            </div>
          </>
        )}

        <div className="mt-5 flex items-center justify-between gap-3">
          <p className="text-xs leading-relaxed text-stone-400">
            Solo cuentan las manos y las rondas que terminas con la sesión iniciada.
          </p>
          <button className="btn-dark h-9 shrink-0 px-3 text-sm" onClick={onSignOut}>
            Cerrar sesión
          </button>
        </div>
      </div>
    </div>
  );
}
