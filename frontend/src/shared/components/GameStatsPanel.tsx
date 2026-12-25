import type { ReactNode } from "react";
import {
  cellNote,
  columns,
  formatStat,
  hasPlayed,
  statNote,
  tiles,
  trend,
  type GameStatsSection,
} from "../stats";

// Colores del balance: a favor, en verde; en contra, en rojo (tenues, como el resto).
const TREND_CLASS = { gain: "text-emerald-300", loss: "text-rose-300" } as const;

/** Un recuadro del perfil: el nombre de la cifra, la cifra y, debajo, una nota corta. */
export function StatTile({
  label,
  children,
  note,
  valueClass = "text-amber-100",
}: {
  label: string;
  children: ReactNode;
  note?: string;
  valueClass?: string;
}) {
  return (
    <div className="rounded-xl border border-amber-400/25 bg-black/35 px-3 py-2.5">
      <div className="text-[11px] font-bold uppercase tracking-[0.14em] text-amber-200/70">{label}</div>
      <div className={`mt-0.5 text-xl font-black tabular-nums ${valueClass}`}>{children}</div>
      {note && <div className="text-xs text-stone-400">{note}</div>}
    </div>
  );
}

/** El aviso de que en este juego todavía no hay nada que contar. */
export function EmptyStats({ children }: { children: ReactNode }) {
  return (
    <p className="mt-4 rounded-xl border border-amber-400/25 bg-black/35 px-3 py-4 text-center text-sm text-stone-300">
      {children}
    </p>
  );
}

/**
 * Las estadísticas de un juego (blackjack, Prisma…), tal como las manda el
 * servidor: los recuadros del total y una tabla por desglose (por nivel de los
 * rivales, con amigos, por modo…). Mismo estilo que las del poker.
 */
export function GameStatsPanel({ section }: { section: GameStatsSection }) {
  if (!hasPlayed(section)) {
    return <EmptyStats>{section.empty} Juega una y vuelve por aquí.</EmptyStats>;
  }
  const shown = columns(section);
  return (
    <>
      <div className="mt-4 grid grid-cols-2 gap-2.5 sm:grid-cols-3">
        {tiles(section).map((field) => {
          const value = section.total[field.key] ?? 0;
          const tone = trend(value, field.format);
          return (
            <StatTile
              key={field.key}
              label={field.label}
              note={statNote(field, section.total) || undefined}
              valueClass={tone ? TREND_CLASS[tone] : undefined}
            >
              {formatStat(value, field.format)}
            </StatTile>
          );
        })}
      </div>

      {section.breakdowns
        .filter((breakdown) => breakdown.rows.length > 0)
        .map((breakdown) => (
          <section key={breakdown.title} aria-label={breakdown.title}>
            <h3 className="mt-5 text-xs font-bold uppercase tracking-[0.16em] text-amber-200/75">
              {breakdown.title}
            </h3>
            <table className="mt-2 w-full text-sm tabular-nums">
              <thead>
                <tr className="text-left text-xs text-stone-400">
                  <th scope="col" className="py-1 font-semibold">
                    {breakdown.heading}
                  </th>
                  {shown.map((field) => (
                    <th key={field.key} scope="col" className="py-1 pl-2 text-right font-semibold">
                      {field.column}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {breakdown.rows.map((row) => (
                  <tr key={row.id} className="border-t border-amber-400/15">
                    <th scope="row" className="py-1.5 text-left font-semibold text-amber-100">
                      {row.name}
                    </th>
                    {shown.map((field) => {
                      const value = row.stats[field.key] ?? 0;
                      const tone = trend(value, field.format);
                      const note = cellNote(field, row.stats);
                      return (
                        <td key={field.key} className={`py-1.5 pl-2 text-right ${tone ? TREND_CLASS[tone] : ""}`}>
                          {formatStat(value, field.format)}
                          {note && <span className="whitespace-nowrap text-stone-400"> {note}</span>}
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </section>
        ))}
    </>
  );
}
