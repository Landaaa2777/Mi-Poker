import { useEffect, useState } from "react";
import { isFinishedHand } from "./replay";
import type { GameState } from "./types";

/**
 * La última mano terminada, para verla otra vez. Se guarda cuando la mesa ya
 * ha enseñado cómo acabó (`settled`), nunca antes, y se queda hasta que
 * termina la siguiente.
 */
export function useLastHand(server: GameState | null, settled: boolean): GameState | null {
  const [last, setLast] = useState<GameState | null>(null);
  useEffect(() => {
    if (settled && isFinishedHand(server)) setLast(server);
  }, [settled, server]);
  return last;
}
