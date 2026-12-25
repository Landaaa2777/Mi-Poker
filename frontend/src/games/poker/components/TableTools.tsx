import type { Frame } from "../timeline/frame";
import type { GameState } from "../types";
import { HandRanksButton } from "./HandRanks";
import { HandReplayButton } from "./HandReplay";

interface Props {
  frame: Frame; // la mesa que se ve: de ella sale qué mano llevo ahora
  lastHand: GameState | null; // la última mano terminada, si la hay
  myTurn: boolean; // me toca decidir (se avisa dentro de la repetición)
}

/** Los botones de ayuda de la mesa de poker: la tabla de manos y la repetición de la última mano. */
export function TableTools({ frame, lastHand, myTurn }: Props) {
  return (
    <>
      <HandRanksButton current={frame.myHand?.category ?? null} />
      {lastHand && (
        <HandReplayButton hand={lastHand} alert={myTurn ? "Te toca jugar: cierra la repetición para decidir." : null} />
      )}
    </>
  );
}
