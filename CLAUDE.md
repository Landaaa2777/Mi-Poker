# Proyecto: plataforma de juegos de cartas en el navegador contra bots

Empezó como un juego de poker para navegador y en la etapa 4 se convierte en
una pequeña plataforma de juegos de cartas con un menú principal: poker,
blackjack y un juego de descarte. Inspirado en la idea general de los sitios
de juego social con fichas virtuales, pero con nombre, diseño y textos 100%
originales (no copiar marca, assets ni textos de ningún sitio existente).

## ESTADO ACTUAL
- Etapas 1, 2, 3, 4, 5, 6 y 7 completas. La etapa 4 (plataforma de juegos: menú
  principal, el poker de siempre, blackjack y el juego de descarte "Prisma")
  se aprobó el 2026-10-17 y se cerró el mismo día. La etapa 5 (salas privadas
  para jugar con amigos, cuentas obligatorias y fichas diarias) se aprobó el
  2026-10-17 y se cerró el 2026-10-18. Las dos se trabajaron de seguido, sin
  parar a pedir aprobación entre hitos, como pedí.
- La etapa 6 (mesas en 3D y fichas en la mesa) la pedí el 2026-10-27 y se
  cerró el mismo día, también de seguido, sin parar entre hitos, como pedí.
  Ver "Etapa 6: mesas en 3D y fichas en la mesa".
- La etapa 7 (modos de Prisma: Doble cara y Sin tregua) la pedí el
  2026-11-01 y se cerró el mismo día, de seguido, sin parar entre hitos, como
  pedí. Ver "Etapa 7: modos de Prisma".
- Revisión de fallos y mejoras: la pedí el 2026-12-06 ("revisa fallos o
  bugs en el juego, luego busca mejoras e impleméntalas") y se cerró el
  2026-12-23 en tres hitos, de seguido. Ver "Revisión de diciembre de 2026".
- El juego de descarte se llama Prisma: lo decidí el 2026-10-17 (probé a
  llamarlo ONE y volví a Prisma).

## Reglas innegociables
- NO se usa dinero real en ninguna parte. Las fichas son virtuales y no
  tienen valor fuera del juego: no se compran, no se venden y no se canjean
  por nada. Se guardan como saldo de la cuenta (decidido el 2026-10-10).
- El aviso "Solo para entretenimiento. Sin dinero real." NO se muestra en la
  interfaz, tampoco en el menú: lo quité el 2026-10-10 y lo confirmé el
  2026-10-17. La regla de arriba no cambia. (En el README sí se mantiene.)
- REGLA DE ORO de la etapa 4: no romper lo que ya funciona. Los tests del
  poker deben pasar en cada hito. Los archivos se mueven en un hito propio,
  con los tests antes y después.

## Fuera del alcance (NO implementar sin que lo pida)
- Cambios en la lógica del motor de poker, sus bots o sus reglas. En la etapa
  4 se mueven de carpeta y cambian sus `import`, nada más.
- Recuperación de contraseña, verificación por correo, entrar con un enlace
  enviado al correo e inicio de sesión con terceros (Google y similares): no
  hay servicio de correo ni despliegue. (El correo de la cuenta es opcional y
  solo sirve para entrar con él en vez de con el nombre de usuario.)
- Minijuegos, bono diario y recompensas diarias: descartados el 2026-10-17
  (no los quiero).
- Salas públicas con desconocidos (emparejamiento al azar), lobby general y
  chat: las salas son privadas, con código o enlace.
- Estadísticas de blackjack y del juego de descarte: el perfil sigue siendo
  del poker.
- Despliegue en un servidor público. Para jugar con amigos de fuera de casa
  se usa un túnel https temporal que abro yo (ver el README).

## Plataforma (etapa 4)
- Menú principal (hub) en `/`, y cada juego en su ruta: `/poker`,
  `/blackjack`, `/prisma`. Navegación con React Router.
- Registro de juegos en el backend (`backend/games/registry.py`): cada juego
  tiene una ficha con id, nombre, descripción, mínimo y máximo de bots,
  esquema de opciones configurables y la función que crea la partida.
  `GET /api/juegos` devuelve la lista y el menú se construye leyéndola.
  Añadir un juego = escribir su módulo, añadir su ficha al registro y su
  página y su ícono al mapa de juegos del frontend (`frontend/src/games/index.ts`),
  sin tocar el menú.
- El menú tiene tarjetas grandes con nombre, una línea de descripción, ícono
  SVG propio dibujado por código y rango de jugadores, y la tarjeta "Salas
  con amigos" (etapa 5). Un juego del registro sin partida saldría como
  "Próximamente" (ahora no hay ninguno).
- Partidas: en memoria, una por identidad (cuenta o invitado) y por juego.
  `POST /api/partidas` da el id de la partida (largo, al azar y ligado a esa
  identidad) y el WebSocket es `/ws/{juego}/{partida_id}`. El servidor
  rechaza a quien no es su dueño.
- Volver al menú con una partida en curso pide confirmación. La partida
  queda en pausa en el servidor y el menú ofrece "Continuar" (decidido el
  2026-10-17). En una sala, salir de la página no es abandonar (el sitio se
  guarda); abandonar es salir de la sala, con sus consecuencias (etapa 5).
- Saldo compartido (decidido el 2026-10-17): poker y blackjack usan el mismo
  saldo, también en las salas. Las fichas sentadas en una mesa (contra bots o
  en una sala) no se pueden llevar a otra a la vez. El juego de descarte no
  usa fichas.
- Todo con el estilo de casino del poker. Colores, tipografías y espaciados
  centralizados en tokens (`frontend/src/shared/styles/tokens.css`). Responsive,
  usable con teclado y respetando `prefers-reduced-motion`.
- Bots de todos los juegos: misma idea que en el poker. Reciben SOLO la
  información pública más la suya propia, y "piensan" entre 0.8 y 2.5
  segundos.

### Estructura
- Backend:
  - `core/`: piezas compartidas en Python puro (carta y mazo estándar de 52,
    barajado seguro, ritmo e identidad de los bots, esquema de opciones,
    ficha del registro y `room.py`: lo común de las mesas de las salas).
  - `games/<juego>/`: `engine/` (Python puro, sin FastAPI), `bots/`,
    `session.py` (la partida contra bots), `room.py` (la mesa de una sala),
    `protocol.py` (mensajes y opciones), `info.py` (su ficha) y `tests/`.
  - `server/`: FastAPI. Partidas genéricas, salas (`salas.py`,
    `salas_api.py`), WebSocket por partida y por sala, API de juegos y de
    cuentas.
- Frontend:
  - `src/hub/`: el menú.
  - `src/salas/`: las salas con amigos (`/salas`, `/sala/{código}`).
  - `src/shared/`: lo común (cabecera, cuenta, ajustes, sonido, movimiento,
    baraja clásica, panel de opciones, cuenta atrás, tokens).
  - `src/shared/stage/`: la mesa en 2D o 3D (etapa 6): la cámara, el
    escenario (`Stage`), las medidas para animar y la física de las cartas.
  - `src/shared/chips/`: las fichas de la mesa (etapa 6): desglose, pilas y
    vuelos.
  - `src/games/<juego>/`: la interfaz de cada juego, contra bots y en sala
    (`<Juego>Room.tsx`).

## Reglas del poker
- Texas Hold'em No-Limit, de 2 a 6 jugadores (1 humano + 1 a 5 bots).
- Blinds (pequeña y grande), botón de dealer que rota cada mano.
- Fases: preflop, flop, turn, river y showdown.
- Acciones: fold, check, call, raise (con monto) y all-in.
- Raise mínimo según las reglas oficiales. Acciones ilegales se rechazan.
- Side pots correctos cuando hay all-ins de distinto tamaño.
- Empates: el bote se divide; resto indivisible a la posición según reglas.
- Jugadores sin fichas quedan eliminados. Si el humano se queda sin fichas,
  ofrecer "Reiniciar partida" (con fichas de su saldo).
- Configurable antes de empezar: número de bots, dificultad, fichas
  iniciales y blinds.

### Bots del poker
- Todos comparten la misma interfaz: una función `decide` que recibe SOLO la
  vista pública de la mesa más sus propias cartas, y devuelve fold, call o
  raise con monto.
- Nunca ven cartas ajenas ni el mazo. Cambiar de dificultad es cambiar la
  estrategia, nunca dar o quitar información.
- Niveles:
  - Fácil: pasivo y suelto, juega demasiadas manos, llama mucho, casi no
    hace farol y comete errores obvios.
  - Medio: decide según la fuerza de la mano inicial, usa pot odds básicos y
    respeta las apuestas grandes.
  - Difícil: estima su equity con simulación Monte Carlo (unos pocos miles
    de simulaciones), usa pot odds, varía el tamaño de sus apuestas, hace
    faroles ocasionales y considera la posición.
  - Experto: como Difícil, con rangos más ajustados, agresión selectiva,
    faroles con frecuencia calculada y algo de aleatoriedad.
- En bot contra bot: Experto gana más que Difícil, Difícil más que Medio y
  Medio más que Fácil (`backend/scripts/simulate.py`).
- Cada bot tiene nombre y personalidad originales (por ejemplo "tight
  agresivo" o "suelto pasivo") que modifican levemente sus decisiones.

## Blackjack (etapa 4)
- 1 humano contra el crupier, con 0 a 4 asientos de bots opcionales.
- Zapato de 6 mazos con barajado seguro. La carta de corte va hacia el 75%:
  cuando sale, se termina la ronda y se rebaraja antes de la siguiente.
- Apuestas mínima y máxima configurables, de 10 en 10, para que el 3 a 2, el
  seguro y la rendición den siempre fichas enteras.
- Blackjack natural paga 3 a 2. Empate (push) devuelve la apuesta.
- El crupier se planta en 17 blando por defecto (opción: pide en 17 blando).
- Acciones:
  - Pedir carta y plantarse. Con 21, la mano se planta sola.
  - Doblar con las dos primeras cartas, también después de dividir.
  - Dividir pares del mismo valor, hasta 4 manos. Los ases divididos reciben
    una sola carta y no se vuelven a dividir; As y figura después de dividir
    cuenta 21, no blackjack.
  - Seguro cuando el crupier enseña un As: cuesta la mitad de la apuesta y
    paga 2 a 1 si el crupier tiene blackjack.
  - Rendición tardía: opcional, desactivada por defecto.
- El crupier mira si tiene blackjack cuando enseña un As o un 10.
- La carta oculta del crupier NUNCA se envía al cliente hasta que se revela.
  El zapato, nunca.
- Bots (nadie cuenta cartas):
  - Fácil: decisiones erráticas.
  - Medio: una versión incompleta de la estrategia básica.
  - Difícil: la estrategia básica correcta para las reglas de la mesa.
  - Experto: como Difícil, más ajustes según las cartas de su propia mano.
  - Apuestan cantidades fijas y se levantan cuando se quedan sin fichas.
- Con cuenta: las fichas se llevan a la mesa desde el saldo, cada ronda
  cambia el saldo al terminar y dejar una ronda a medias cuesta lo apostado.
- Tests: valor de manos con ases blandos y duros, división de ases, doblar,
  seguro, pagos de cada resultado, rebarajado del zapato y simulaciones
  largas en las que el total de fichas (jugadores más la banca) se conserva.

## Juego de descarte "Prisma" (etapa 4)
Es el UNO clásico original, con sus mismas reglas, pero sin su nombre, su
logo ni su vocabulario: ninguna palabra, logo, eslogan ni asset del juego
clásico. Su nombre es Prisma (decidido el 2026-10-17). Desde la etapa 7 tiene
tres modos: Clásico (lo de este apartado), Doble cara y Sin tregua (ver
"Etapa 7: modos de Prisma").

### Identidad propia
- Cuatro palos con nombre, forma y color propios. Cada forma es distinta, lo
  que ayuda con el daltonismo, y se evita la paleta clásica rojo, amarillo,
  verde y azul:
  - Panal: hexágono, naranja cobre.
  - Halo: anillo, turquesa.
  - Cumbre: triángulo, violeta.
  - Astro: estrella de cuatro puntas, fucsia.
- Acciones:
  - Pausa (salto).
  - Remolino (cambio de sentido).
  - Carga +2 (el siguiente roba 2).
  - Camaleón (comodín de color).
  - Camaleón +4 (comodín que hace robar 4).
  - El botón para avisar de la última carta se llama "¡Última!".
- Cartas dibujadas por código en SVG, con diseño propio (tipografía,
  esquinas, símbolos y reverso): sin óvalos centrales ni composiciones que
  imiten las cartas conocidas.

### Reglas (las del clásico)
- **Mazo de 108 cartas.** Por palo: un 0, dos de cada número del 1 al 9 y dos
  de cada acción (Pausa, Remolino, Carga +2). Además, 4 Camaleón y
  4 Camaleón +4.
- **Reparto:** de 2 a 6 jugadores (1 humano + 1 a 5 bots), 7 cartas a cada
  uno. Empieza el jugador a la izquierda del que reparte, y el que reparte
  rota en cada ronda.
- **Carta inicial:**
  - Si es un Camaleón +4, se devuelve al mazo y se saca otra.
  - Si es de acción, se aplica al primero: Camaleón, el primero elige color;
    Pausa, se salta al primero; Remolino, empieza el que reparte y el
    sentido se invierte; Carga +2, el primero roba 2 y pierde el turno.
- **Turno:**
  - Se juega una carta del mismo color, del mismo número o del mismo símbolo,
    o un comodín.
  - En lugar de jugar se puede robar una carta, aunque se tenga jugada, como
    en el clásico. Si la robada se puede jugar, se puede soltar en ese mismo
    turno; si no, pasa el turno.
- **Efectos de las acciones:**
  - Pausa salta al siguiente.
  - Remolino invierte el sentido; con 2 jugadores actúa como Pausa.
  - Carga +2: el siguiente roba 2 y pierde el turno.
  - Camaleón: quien lo juega elige el color.
  - Camaleón +4: quien lo juega elige el color y el siguiente roba 4 y
    pierde el turno. Solo se puede jugar sin cartas del color actual.
- **Desafío del +4:** es una opción y viene activada, como en el clásico.
  - Activada, el +4 se puede jugar de farol y el siguiente puede desafiarlo.
    Si era ilegal, quien lo jugó roba 4 y el desafiante juega normal; si era
    legal, el desafiante roba 6 y pierde el turno.
  - Solo se muestra el resultado del desafío, nunca la mano.
  - Desactivada, el servidor no deja jugar el +4 si tienes el color actual.
- **"¡Última!":**
  - Al quedarte con una carta hay que pulsar "¡Última!". Vale pulsarlo al
    jugar la penúltima o justo después, hasta que actúe el siguiente jugador.
  - Si no lo haces y un rival te pilla antes de eso, robas 2.
  - El humano tiene un botón para pillar a los bots; los bots pillan con más
    probabilidad cuanto más nivel tienen.
- **Mazo agotado:** si se acaba el mazo de robo, se rebaraja el descarte
  dejando la carta de arriba.
- **Ronda trancada** (añadida en la etapa 5): si no queda nada que robar ni
  que rebarajar y nadie juega en una vuelta entera, la ronda termina y la gana
  quien tiene menos cartas (si empatan, quien suma menos puntos). Pasaba en
  las salas cuando alguien ausente solo robaba y pasaba.
- **Final de la ronda:** gana quien se queda sin cartas. Si su última carta
  hace robar, el siguiente roba igualmente.
- **Puntuación** (opcional, desactivada por defecto): el ganador suma las
  cartas que les quedan a los demás (números, su valor; acciones, 20;
  comodines, 50) hasta una meta configurable (500 por defecto).
- **Opciones de la casa**, desactivadas por defecto: acumular +2 sobre +2 y
  +4 sobre +4.

### Bots
Solo ven el descarte, el tamaño de las manos de todos y el historial de
jugadas.
- Fácil: juega una carta legal al azar y a menudo olvida decir "¡Última!".
- Medio: suelta primero las cartas de más valor, elige como color el que más
  tiene en la mano y casi siempre dice "¡Última!".
- Difícil: recuerda qué colores no tenían los rivales (quien robó en un color
  probablemente no lo tiene), guarda los comodines para el final y usa las
  cartas de ataque contra el rival con menos cartas.
- Experto: como Difícil, con mejor gestión de la mano final, sin olvidar
  nunca "¡Última!" y con algo de aleatoriedad.

### Tests
- Composición exacta del mazo.
- Jugadas legales e ilegales y el +4 restringido.
- Remolino con 2 jugadores.
- Rebarajado.
- Castigo por no decir "¡Última!".
- Puntuación.
- Simulación de miles de partidas bot contra bot: Experto gana más que
  Difícil, Difícil más que Medio y Medio más que Fácil, y siempre hay 108
  cartas en juego.

## Reglas técnicas
- El SERVIDOR es la única autoridad: baraja, reparte, valida y paga. El
  cliente solo muestra el estado y envía intenciones ("fold", "raise 400").
- Los bots viven en el servidor y juegan como un jugador más.
- Nunca enviar al cliente cartas ocultas: las de otros jugadores (hasta el
  showdown en el poker), la carta tapada del crupier, los mazos ni el zapato.
- Barajar con `secrets` o `random.SystemRandom` (nunca `random` normal). Solo
  los tests y las simulaciones pueden pasar un mazo preparado o un generador
  con semilla, para que el resultado se repita.
- Los motores de los juegos son Python puro, separados de FastAPI, para
  poder probarlos solo con pytest. Igual la lógica de cuentas.
- El servidor envía el estado completo tras cada cambio, con un registro de
  la mano o la ronda (`events`) que solo crece.
- Desde la etapa 5 hace falta cuenta para jugar a todo. El identificador de
  invitado (`frontend/src/shared/guest.ts`) queda solo para desarrollo y tests:
  el servidor real exige cuenta (`create_app(require_account=True)`, lo que
  viene por defecto).
- Todo lo de la cuenta en el frontend va aislado en
  `frontend/src/shared/account.ts`; las preferencias, en
  `frontend/src/shared/settings.ts`.

## Stack
- Backend: Python 3.12 o superior, FastAPI y WebSockets. Cuentas en SQLite
  (módulo `sqlite3` de Python, sin dependencias nuevas).
- Frontend: React + TypeScript + Vite + Tailwind + React Router.
- Pruebas: pytest (backend) y Vitest (lógica pura del frontend: línea de
  tiempo, cola, preferencias, sonidos, cuenta y menú).

## Diseño visual
Referencias que di (se toma la idea, nunca la marca ni los assets):
- Disposición de la mesa de poker y del panel inferior: como en las mesas de
  poker social (placas oscuras con avatar, bote sobre las cartas
  comunitarias, registro a la izquierda y botones grandes a la derecha).
- Las cartas de cada jugador, también las de los bots, van ENCIMA de su
  placa, enteras y sobre el nombre. Nunca metidas por detrás de la placa ni
  tapadas por ella (corregido el 2026-10-10).
- Baraja de poker y blackjack: el diseño clásico de toda la vida, como las
  cartas Bicycle. Como su nombre, su as de picas y su dorso son marca
  registrada, se usa la baraja clásica inglesa de Adrian Kennard, publicada
  como CC0 (dominio público), con figuras calcadas de una baraja Goodall del
  siglo XIX. Es la única excepción que aprobé al "diseño 100% original": ver
  `frontend/src/assets/cards/LEEME.md`. El dorso y el adorno del as de picas
  son propios.
- Probé unas figuras dibujadas a mano que se movían y NO me gustaron: no
  volver a ellas. Las figuras de las cartas NO se animan.
- Colores: los de una web de casino que llame la atención (negro y granate,
  oro, tapete esmeralda con ribete dorado, botones rojo, verde y oro en tonos
  tenues: los vivos me resultaban demasiado brillantes).

## Animaciones
- Las cartas se mueven con el estilo de Balatro, pero SIN su estética
  pixelada: salen del mazo con fluidez, flotan suavemente mientras están
  quietas, se inclinan al pasar el ratón, hacen un efecto al seleccionarlas
  (se levantan con un rebote) y entran en la mesa con giro y rebote.
  Seleccionar una carta es un adorno; no cambia el juego.
- Reparto: las cartas salen del mazo (junto al dealer) y vuelan una a una
  hacia cada jugador en orden de reparto, con un pequeño retardo entre
  cartas. El reparto del poker me gusta como está: NO cambiarlo.
- Mis cartas se voltean con un giro 3D al llegar; las de los bots quedan boca
  abajo y solo se voltean en el showdown.
- Flop, turn y river: las cartas comunitarias aparecen de una en una con
  deslizamiento y giro.
- Fichas (cambiado en la etapa 6): son pilas de fichas de verdad, por valor,
  en el poker y el blackjack, en 2D y en 3D. Al apostar vuelan del jugador a
  su sitio en la mesa y su pila crece; al cerrar la ronda las pilas se
  deslizan al bote, que crece en el centro; el bote va al ganador. Junto a
  cada pila sigue la cifra.
- Fold: las cartas del jugador se deslizan hacia el centro y se desvanecen.
- Resaltar de forma suave al jugador en turno y al ganador de la mano. Los
  resaltes son halos ya dibujados a los que solo se les anima la opacidad.
- Solo se animan `transform` y `opacity` (60 fps), con curvas suaves y
  duraciones de 200 a 500 ms por movimiento. Única excepción, continua, lenta
  y muy leve: la flotación en reposo, al mínimo.
- Sin librerías de animación: API de animaciones del navegador y CSS.
- Respetar `prefers-reduced-motion` y ofrecer una opción para desactivar las
  animaciones.
- En la vista 3D (etapa 6) las cartas se mueven con física (arco, giro,
  rebote y frenada; al voltearse se levantan por un borde) y, en reposo,
  descansan quietas en el tapete: no flotan. La vista 2D se anima como antes.

### Línea de tiempo (cómo se reproduce una mano)
- El cliente compara el registro de la mano (`events`) con el anterior y lo
  convierte en pasos que se reproducen de uno en uno, en orden, sin pisarse.
- El reparto del poker no es un evento del servidor: se deduce en el cliente
  con el botón y los jugadores con fichas, en el mismo orden que usa el motor.
- Al vaciarse la cola, lo mostrado es exactamente el estado del servidor, y
  solo entonces se activan los botones de acción.
- Si la cola se atrasa, se acelera. Con la pestaña oculta, al reconectar o
  con las animaciones desactivadas, se salta al estado final sin animar.

## Sonido
- Efectos para: repartir carta, voltear carta, check, apostar o igualar
  fichas, subir, fold, all-in, ganar el bote, y un aviso suave cuando es mi
  turno. Cortos, discretos y sincronizados con su animación.
- Música de fondo ambiental, tranquila (tipo lo-fi o ambient suave), en bucle
  sin cortes perceptibles y a volumen bajo por defecto. Empieza solo después
  de la primera interacción del usuario.
- Panel pequeño con volumen de música y de efectos por separado, y un botón
  de silenciar todo. Preferencias (animaciones, volúmenes, silencio) en
  localStorage.
- Nada con derechos de autor. Efectos y música se generan por código con la
  Web Audio API: la aplicación funciona sin ningún archivo de audio.
- Opcional: si existe `frontend/src/assets/audio/music.mp3` (o `.ogg`), se usa
  esa pista en lugar de la música generada, con fundido en el punto de bucle.
  Debe ser CC0 de verdad y la descargo yo; si falta, no hay ningún error.

## Cuentas y sesión
- Hace falta cuenta para jugar a todo, contra bots y con amigos (decidido el
  2026-10-17; antes era opcional). Crearla tiene que ser lo más fácil posible:
  nombre de usuario y contraseña, y nada más.
- Se entra con el nombre de usuario o con el correo, y la contraseña. El correo
  es opcional al crear la cuenta, no se verifica y nadie más lo ve.
- El nombre de usuario es el nombre en la mesa de todos los juegos.
- Las contraseñas se guardan solo como hash con sal (scrypt), nunca en claro.
  No se escriben en registros ni se devuelven al cliente.
- La sesión es un token aleatorio en una cookie HttpOnly. En la base de datos
  se guarda solo el hash del token.
- Un inicio de sesión fallido no dice si el usuario existe (también tarda lo
  mismo exista o no), y los intentos repetidos se frenan.
- Base de datos SQLite en `backend/data/mi-poker.db`, fuera de git.
- Con sesión iniciada, el nombre en la mesa es el de la cuenta: lo pone el
  servidor, no el cliente.

## Saldo (decidido el 2026-10-10; compartido entre juegos desde la etapa 4)
- Cada cuenta empieza con 10.000 fichas. Para jugar se lleva a la mesa una
  parte, como mucho lo que no esté ya sentado en otra mesa, y lo ganado o
  perdido en cada mano o ronda cambia el saldo al terminarla. El saldo
  incluye las fichas que el jugador tiene en las mesas.
- Fichas diarias (decidido el 2026-10-17; sustituye a la recarga gratis):
  cada vez que entras, si no tienes ya unas pendientes, ganas 10.000 fichas
  que llegan 24 horas después (llegan aunque no estés conectado). Si un día no
  entras, al siguiente no llega nada. Si pierdes todas tus fichas, toca
  esperar a la próxima entrega. Las fichas se suman al saldo.
- Dejar una mano o ronda a medias (empezar otra partida de ese juego antes de
  que termine) cuesta lo ya apostado en ella, como si el jugador se retirase.
- El saldo lo lleva el servidor. El cliente solo lo muestra, y al ritmo de la
  mesa: no cambia en pantalla antes de que se vea cómo acabó la mano.

## Perfil y estadísticas (solo poker)
- Las apunta el servidor al terminar cada mano; el cliente no las envía.
  Quedan guardadas antes de que el jugador vea el resultado.
- Solo cuentan las manos terminadas; una mano dejada a medias no cuenta.
- Se llevan aparte por nivel de los rivales; el perfil muestra el total y el
  desglose.
- Qué se guarda: manos jugadas; manos ganadas (cobrar algo de algún bote); lo
  máximo cobrado en una mano; la mejor mano enseñada en un showdown; partidas
  jugadas (cuenta al terminar su primera mano) y partidas ganadas (dejar sin
  fichas a todos los rivales).
- Si falla el guardado, la mano sigue: nunca se rompe una partida por las
  estadísticas.

## Cómo trabajar
- Cada etapa se divide en hitos. Por defecto, detenerse al final de cada hito
  y esperar mi aprobación (en las etapas 4 y 5 pedí no parar: ver arriba).
- Al cerrar cada hito: ejecutar TODOS los tests (backend y frontend), indicar
  cómo correr el proyecto y qué debería verse en pantalla.
- Soy principiante-intermedio en Python: comentar el código en español y, al
  cerrar cada hito, explicarme lo hecho con un ejemplo corto.
- Un commit por hito.
- El último hito de cada etapa es un repaso final y la puesta al día del
  README.
- Si hay una decisión de diseño con varias opciones, preguntarme (salvo en la
  etapa 4, donde decidí dejar que se elija la opción recomendada y se anote
  aquí).

## Revisión de diciembre de 2026 (fallos y mejoras)
Hitos (un commit cada uno):
1. Fallos (completado):
   - Prisma Clásico con "acumular +2/+4": el motor apunta en `events` un
     suceso `stack` con la cuenta, como Sin tregua; antes la mesa no veía la
     cuenta hasta sincronizar. (Único cambio en un motor: no toca reglas.)
   - El selector de color o de rival se cierra solo si la carta deja de ser
     jugable (`usePlayFlow.tsx`): en una sala, al acabarse el tiempo, quedaba
     abierto y el servidor rechazaba la jugada.
   - Mesa de Prisma: "7 cartas" ya no se parte en dos líneas cerca del borde
     (`w-max` en las placas); "+N acumuladas" va colgado debajo del color en
     juego; el rótulo del mazo va en líneas cortas (en el móvil se metía bajo
     el descarte).
   - Salas: al cambiar el modo de Prisma, la meta habitual cambia con él
     (`games/prisma/target.ts`, compartido con la pantalla de inicio).
   - Blackjack: el arco de los asientos no pasa de 120° (con 4 bots, los de
     los extremos chocaban con el zapato y la bandeja del crupier).
2. Mejoras en la mesa de Prisma (completado), elegidas por mí sin preguntar
   porque pediste implementarlas; se pueden cambiar:
   - Mano ordenada por palo por defecto (números, luego acciones, comodines al
     final; `handOrder.ts`), con un botón para el orden de llegada guardado en
     `settings.ts` (`sortHand`). Es solo cómo se ve.
   - Botón "Cartas": guía de las cartas del modo en juego (`guide.ts`,
     `CardGuide.tsx`), con vocabulario propio (hay un test que lo vigila).
   - Las cartas no jugables se oscurecen (sin transparencia) y solo en mi
     turno; fuera de él la mano se ve entera.
   - Sin tregua: la placa avisa en rojo desde 5 cartas antes del desborde
     ("21 de 25 cartas").
3. Repaso (completado): probado en el navegador (2D, 3D, móvil y una sala de
   Prisma), todos los tests, README y este archivo.

## Etapa 7: modos de Prisma (Doble cara y Sin tregua)
Decisiones del 2026-11-01:
- Prisma tiene tres modos, que elige quien empieza la partida (o el anfitrión
  de la sala): Clásico (el de siempre), Doble cara y Sin tregua. Llevan las
  reglas de dos variantes oficiales del juego clásico, pero con nombres,
  palos, cartas y vocabulario propios, como todo Prisma: ni sus nombres ni sus
  palabras. Contra bots y en las salas, en 2D y en 3D.
- Las opciones de la casa (acumular +2 y +4) son solo del Clásico; el desafío,
  del Clásico y de Doble cara.

### Doble cara (112 cartas de dos caras)
- Cara de luz: los cuatro palos de siempre. Por palo, dos de cada número del
  1 al 9 (no hay 0) y dos de cada acción: Carga +1, Remolino, Pausa y Eclipse.
  Además, 4 Camaleón y 4 Camaleón +2.
- Cara de sombra: cartas negras con cuatro palos propios, cada uno con su
  forma: Brasa (rombo, carmesí), Ámbar (luna, dorado), Jade (hoja, verde) e
  Índigo (gota, azul oscuro). Por palo, dos de cada número del 1 al 9 y dos de
  cada acción: Carga +5, Remolino, Pausa total y Eclipse. Además, 4 Camaleón y
  4 Camaleón Sabueso.
- Se empieza por la luz. El Eclipse le da la vuelta a todo: al descarte (la
  carta de abajo queda arriba), al mazo y a las manos. Una carta que sale así
  arriba no hace nada; si es un comodín, quien jugó el Eclipse elige el color.
- De su propia mano, cada uno ve la cara en juego; de las manos de los demás
  ve la otra cara, y también la otra cara de la carta de arriba del mazo, como
  al sostener cartas de dos caras. En este modo esas caras no son secretas: el
  servidor las envía a los demás, pero nunca a su dueño.
- Carga +1: el siguiente roba 1 y pierde el turno. Carga +5: roba 5. Pausa
  total: todos pierden el turno y vuelve a jugar quien la puso. Camaleón +2:
  el siguiente roba 2. Camaleón Sabueso: el siguiente roba hasta sacar una
  carta del color elegido (un comodín no cuenta) y pierde el turno.
- El Camaleón +2 y el Sabueso solo se juegan sin cartas del color de la mesa.
  Con el desafío activado se pueden jugar de farol y desafiar: con el +2, como
  el +4 del clásico (farol: quien lo jugó roba 2; si no, el desafiante roba
  4); con el Sabueso, si era farol, quien lo jugó roba hasta sacar el color, y
  si no, el desafiante roba hasta sacarlo y 2 más.
- Puntos, de la cara en juego al acabar la ronda: números, su valor; Carga
  +1, 10; Carga +5, Remolino, Pausa y Eclipse, 20; Pausa total, 30; Camaleón,
  40; Camaleón +2, 50; Camaleón Sabueso, 60. Meta habitual: 500.

### Sin tregua (168 cartas, los cuatro palos de siempre)
- Por palo, dos de cada número del 0 al 9, tres Pausa, tres Remolino, tres
  Carga +2, dos Carga +4, tres Barrido y dos Pausa total. Además, 8 Camaleón
  Remolino +4, 4 Camaleón +6, 4 Camaleón +10 y 8 Camaleón Ruleta. No hay
  Camaleón normal.
- Acumular: a una carga (+2, +4, +6, +10) se responde con otra de igual o más
  valor, de cualquier color, y la cuenta pasa al siguiente. Quien no puede o
  no quiere, lo roba todo y pierde el turno.
- Quien roba en su turno roba hasta sacar una carta que pueda jugar, y puede
  jugarla.
- Barrido: además de él, sueltas todas tus cartas de su color. Pausa total:
  todos pierden el turno. Camaleón Remolino +4: cambia el sentido y el
  siguiente en el nuevo sentido roba 4 (con dos jugadores lo roba quien lo
  jugó, que puede acumular para devolverlo). Camaleón Ruleta: el siguiente
  elige un color y destapa cartas del mazo hasta que sale (los comodines no
  cuentan); se las queda todas y pierde el turno.
- El 7: cambias tu mano por la de quien elijas. El 0: todos pasan su mano al
  siguiente, en el sentido del juego.
- Desborde: quien llega a 25 cartas queda eliminado de la ronda; sus cartas se
  apartan hasta el próximo rebarajado. Gana quien se queda sin cartas o el
  último que queda en la mesa.
- Los comodines se juegan siempre (sin desafío). La carta inicial siempre es
  un número: las acciones que salgan vuelven al mazo.
- Puntos: números, su valor; acciones de color, 20; comodines, 50; y 250 por
  cada eliminado en la ronda. Meta habitual: 1000.

### Hitos de la etapa 7
0. Plan (completado: este apartado).
1. Motor: los modos y Doble cara, con tests (completado: composición del
   mazo, la vuelta completa, las caras que ve cada uno, Sabueso, desafíos y
   puntos).
2. Motor: Sin tregua, con tests (completado: composición, acumular, robar
   hasta poder, Barrido, el 7 y el 0, la ruleta, el desborde y los puntos).
3. Bots de los dos modos (completado): los cuatro niveles y simulaciones
   (`scripts/simulate_prisma.py --modo`); el orden de los niveles se cumple y
   siempre hay 112 o 168 cartas en juego.
4. Servidor (completado): opciones, mensajes (`target` del 7 y `roulette`),
   partida contra bots y salas, con tests.
5. Interfaz, en 2D y en 3D (completado): palos y cartas nuevos en SVG; el
   modo en la pantalla de inicio; Doble cara (las caras que se ven, el
   Eclipse que voltea toda la mesa y el tapete que se oscurece en la sombra);
   Sin tregua (a quién cambiar la mano con el 7, la ruleta, el Barrido y los
   eliminados); registro y sonidos (`usePlayFlow.tsx`, `TargetPicker.tsx`).
6. Repaso (completado): probado en el navegador (2D, 3D, móvil y una sala con
   dos personas), README y este archivo al día.

### Decisiones tomadas durante la etapa 7
- Reglas sacadas de los reglamentos oficiales de las dos variantes; donde no
  dicen nada, se eligió:
  - Doble cara: el Camaleón +2 y el Eclipse tampoco pueden abrir la ronda
    (vuelven al mazo, como el +4). Un Eclipse como última carta gana sin dar la
    vuelta. Si el Eclipse deja arriba un comodín, el color lo elige quien lo
    jugó.
  - Las caras se emparejan al azar en cada ronda (cada carta física tiene su
    luz y su sombra). La otra cara de las cartas ajenas va con un alias de la
    ronda, nunca con el id de la carta; al jugarla, su alias se hace público
    (todo el que mira ve qué carta sale de la mano).
  - Sin tregua: también se puede robar con jugada (se roba hasta sacar una que
    sirva). La Ruleta como última carta no castiga a nadie. Tras un 7 o un 0,
    quien se queda con una carta está a salvo de "¡Pillado!" (no la jugó él).
    El desborde se mira después de robar todo lo que tocaba.
- Por tiempo agotado en las salas: la Ruleta elige el color del que más cartas
  tienes y las cargas acumuladas se roban. Un eliminado sigue viendo la mesa,
  sin mano.
- El registro (`events`) trae en los sucesos del Eclipse, el 7 y el 0 cómo le
  queda la mano a cada uno (solo la suya) y cuántas cartas tiene cada uno; en
  Doble cara, además, las caras que entran en las manos ajenas, qué carta sale
  y la cara de encima del mazo. Así la mesa se rehace paso a paso.
- Opciones con `when` en el esquema: el panel (contra bots y en las salas)
  solo enseña lo que aplica al modo elegido (el desafío, en Clásico y Doble
  cara; acumular, en Clásico; la meta, jugando a puntos).
- Interfaz: los palos de sombra en `tokens.css`; las cartas de sombra, con
  marco negro; en Doble cara se ve la otra cara de las cartas de los rivales y
  la de encima del mazo; con el Eclipse cada carta se da la vuelta en su sitio
  y el tapete se oscurece con un fundido; en Sin tregua, las acumuladas, el
  selector del 7, la Ruleta y el Barrido (sus cartas se enseñan un momento) y
  los desbordados ("Fuera de la ronda", y "Apartadas" junto al mazo).

## Etapa 6: mesas en 3D y fichas en la mesa
Decisiones del 2026-10-27:
- Dos vistas de mesa en los tres juegos: 2D (la de siempre) y 3D. Elige el
  jugador: la primera vez lo pregunta el menú, y después se cambia en Ajustes
  y con el botón 2D/3D de la cabecera de la mesa. Se guarda en el navegador
  con las demás preferencias (`settings.ts`). Hasta que se elige, 2D.
- El 3D se hace con CSS 3D (perspectiva y transformaciones del navegador),
  sin librerías, como el resto de animaciones: el tapete se inclina hacia
  atrás, y las cartas y las fichas tienen volumen y profundidad. Las placas,
  los nombres y los avisos van en una capa plana por encima (HUD), en el
  punto de la pantalla donde cae su sitio de la mesa, para que se lean
  siempre bien.
- Cartas en 3D, que parezcan de cartulina de verdad: grosor, brillo que se
  mueve al inclinarlas, textura de papel y sombra sobre el tapete que cambia
  con la altura. Física: salen del mazo con un arco, giran en el aire,
  aterrizan con un pequeño rebote y frenan deslizando; al voltearse se
  levantan (giran sobre su borde, sin atravesar el tapete); al retirarse se
  deslizan por el tapete. Los movimientos salen de una pequeña simulación
  pasada a fotogramas clave: solo `transform` y `opacity`, a 60 fps.
- En la vista 2D las cartas no cambian (el reparto del poker sigue igual): la
  física nueva es solo de la 3D.
- Fichas en la mesa, en 2D y en 3D, en el poker y el blackjack (Prisma no usa
  fichas). Pilas por valor, con un color por valor:
  - Poker: cada apuesta vuela del jugador a su sitio delante de él y su pila
    crece; al cerrar cada ronda de apuestas las pilas se deslizan al bote, que
    crece en el centro; el bote va al ganador y, al empezar la mano
    siguiente, a su placa.
  - Blackjack: la apuesta va a su círculo; doblar añade otra pila igual; el
    crupier paga desde su bandeja o se lleva lo perdido; el seguro va aparte.
- Respaldo por si no me gusta: la rama `respaldo-antes-del-3d` guarda el
  juego tal como estaba al cerrar la etapa 5 (ver el README).

### Hitos de la etapa 6
0. Plan y respaldo (completado): rama `respaldo-antes-del-3d`.
1. Selector de vista y escenario 3D común (completado,
   `frontend/src/shared/stage/`): la cámara, con su proyección y su inversa
   (con tests), y la mesa plana o inclinada con su capa HUD. El menú pregunta
   la primera vez; botón 2D/3D en la cabecera de las mesas y en Ajustes.
2. Mesas 3D con cartas físicas en los tres juegos (completado): física con
   tests (`stage/physics.ts`); canto, brillo, textura y sombra de las cartas;
   mi mano de Prisma inclinada.
3. Fichas en la mesa, en 2D y en 3D (completado, `frontend/src/shared/chips/`,
   `games/poker/chips.ts` y `games/blackjack/chips.ts`, con tests que
   comprueban con las partidas grabadas que cuadran con el servidor).
4. Repaso (completado): rendimiento (medido sin tarjeta gráfica: 57-59 fps
   en el poker 3D, 59 en 2D), móvil, teclado (el mazo de Prisma se pulsa
   también inclinado), sin animaciones, README y este archivo.

### Decisiones tomadas durante la etapa 6
- Cámara: el tapete se inclina unos 40° (algo menos en el móvil) sobre su
  borde cercano y se estira en profundidad lo que la inclinación lo acorta,
  así las distancias de la mesa se ven casi como en 2D. Las placas, los
  totales y los avisos van en la capa plana de encima; las cartas, los
  mazos y los dibujos del tapete, tumbados en él.
- En 3D las cartas de cada jugador siguen encima de su placa (en la pantalla),
  tumbadas en el paño. Mis cartas del poker se sostienen algo levantadas
  hacia mí, y las comunitarias se dibujan un 12 % más grandes.
- Rendimiento: nada se mueve sin parar sobre el tapete 3D (ni la flotación ni
  el latido de la luz del turno: la luz aparece con un fundido); el canto de
  la mesa va fuera de la escena 3D y las sombras son imágenes ya
  desenfocadas. Cada una de esas cosas costaba fotogramas.
- Valores y colores de las fichas: 1 marfil, 5 granate, 25 verde, 100 negro,
  500 violeta, 1000 oro y 5000 azul (en `tokens.css`). Cada apuesta se pone
  con sus propias fichas encima de las anteriores; el bote cambia las
  pequeñas por otras mayores, como un crupier; quien se lleva el bote entero
  se lleva esas mismas fichas. Pilas de 5 fichas como mucho (si hay más, otra
  pila al lado).
- Poker: lo ganado se queda delante del ganador hasta la mano siguiente. Las
  apuestas se cuelgan del lado que mira a su placa (el jugador de arriba del
  todo las deja a su derecha), para que al crecer no pisen placas, cartas ni
  el bote.
- Blackjack: el crupier tiene una bandeja de fichas (de ahí salen los pagos y
  ahí va lo perdido). Lo ganado y las apuestas que no se pierden se quedan en
  la mesa hasta la ronda siguiente.
- `npm run dev` no dejaba crear cuenta ni entrar (el proxy de Vite cambiaba
  la cabecera Host y el servidor lo rechazaba): arreglado en `vite.config.ts`.

## Etapa 5: online con amigos (salas privadas)
Decisiones del 2026-10-17:
- Salas privadas en los tres juegos. Quien crea la sala (el anfitrión) elige
  el juego y sus opciones y recibe un código corto (por ejemplo `K7P2QX`) y un
  enlace (`/sala/K7P2QX`). Los demás entran con el código o abriendo el
  enlace. Al encontrarse la sala hay una animación ("Buscando la sala…" y
  "¡Partida encontrada!").
- Sala de espera en tiempo real: quién está, el anfitrión, el código y el
  enlace para copiar. El anfitrión empieza la partida cuando hay al menos dos
  personas; puede rellenar los asientos libres con bots.
- Poker y blackjack se juegan con el saldo de cada cuenta: lo que se gana o se
  pierde cambia el saldo, también entre personas. Prisma no usa fichas.
- Cada uno recibe solo su vista: nunca las cartas de los demás.
- Tiempo por decisión: 30 segundos. Si se acaba, el servidor juega por ti lo
  más prudente (poker: pasar o retirarse; blackjack: plantarse, sin seguro, y
  sin apuesta no juegas la ronda; Prisma: robar y pasar).
- Desconectarse no es salir: el asiento se guarda y se puede volver con el
  mismo enlace. Salir de la sala con la partida empezada es abandonarla, con
  sus consecuencias: en el poker se pierde lo apostado en la mano (te
  retiras) y en el blackjack la ronda se juega sola (te plantas); en Prisma
  un bot ocupa tu sitio. No se puede volver a esa partida.
- Conexión: el servidor puede escuchar en la red de casa (misma WiFi) y, para
  amigos de fuera, se usa un túnel https temporal. El enlace de la sala usa
  siempre la dirección por la que se ha entrado.
- Los códigos son difíciles de adivinar y los intentos de entrar con códigos
  que no existen se frenan.

### Hitos de la etapa 5
1. Cuentas obligatorias y más fáciles (completado): sin cuenta no se juega
   (cualquier dirección enseña la pantalla de entrada); crear cuenta con
   usuario y contraseña (correo opcional, sin repetir la contraseña y con
   botón para verla); entrar con usuario o correo.
2. Fichas diarias (completado): 10.000 fichas 24 h después de entrar, si no
   hay unas pendientes; fuera la recarga gratis; el menú, el perfil y la
   pantalla de inicio de cada mesa dicen cuándo llegan las próximas. Mirar el
   saldo cuenta como entrar (`AccountStore.wallet`).
3. Salas en el servidor (completado): crear, unirse por código o enlace, sala
   de espera en tiempo real, anfitrión, salir y volver
   (`backend/server/salas.py` y `salas_api.py`). Códigos de 6 caracteres sin
   0/O/1/I/L; 10 códigos inexistentes en un minuto frenan esa dirección. Cada
   persona está en una sola sala; una sala sin nadie conectado media hora se
   cierra. Las opciones de cada sala son las del juego con los bots opcionales
   (`RoomConfig` en el `protocol.py` de cada juego).
4. Partidas con varias personas en los tres juegos (completado): una vista
   por persona, tiempo por decisión, desconexiones y abandonos, saldo de cada
   cuenta. Lo común está en `backend/core/room.py` y cada juego tiene su mesa
   de sala en `games/<juego>/room.py`, con el mismo motor de siempre.
5. Interfaz (completado): `/salas` para crear una sala o unirse con el código
   y `/sala/{código}` para entrar con el enlace, con la animación ("Buscando la
   sala…" y "¡Partida encontrada!"); sala de espera con el código en fichas,
   copiar código y enlace, quién está conectado y las opciones del anfitrión;
   las mesas de los tres juegos con varias personas (`<Juego>Room.tsx`, con las
   mismas piezas que contra bots: yo siempre abajo, cuenta atrás y "Se ha
   ido"), y la tarjeta "Salas con amigos" del menú, que lleva a tu sala si
   estás en una. Lo de la web está en `frontend/src/salas/`.
6. Red local, túnel y repaso (completado): `scripts/red_local.py` arranca el
   servidor para la red de casa y dice la dirección para los demás; guía del
   túnel (cloudflared) en el README; el origen se comprueba también con
   `X-Forwarded-Host` (los túneles pueden cambiar `Host`); mensajes de más de
   4 KB rechazados; mirar el saldo ya no escribe en la base de datos si no hay
   nada que entregar; probado con dos navegadores a la vez; README y este
   archivo al día.

### Decisiones tomadas durante la etapa 5
- Para empezar una partida de poker o blackjack en una sala, cada persona
  tiene que tener libres las fichas iniciales; si no, el anfitrión ve a quién
  no le llegan y puede bajarlas.
- Poker en salas: las manos se reparten solas, con una pausa de 6 segundos
  entre una y otra. Quien se va se retira en cuanto le toca y deja la mesa al
  acabar la mano, con sus fichas. Si todos los rivales de una mano se han ido,
  quien queda pasa o iguala al momento. Las manos jugadas en salas cuentan en
  el perfil como "Con amigos".
- Blackjack en salas: la mesa espera sin prisa a la primera apuesta; desde
  ella, los demás tienen 30 segundos, y quien no apuesta no juega esa ronda. El
  seguro también tiene 30 segundos (al acabarse, sin seguro).
- Prisma en salas: al acabarse el tiempo, roba y pasa (y si tenía que elegir,
  acepta el +4 o elige el color del que más cartas tiene). Jugando a puntos,
  la ronda siguiente empieza sola tras la pausa. Si se van todas las personas,
  la partida termina.
- Al terminar una partida, la sala vuelve a la espera con la mesa final a la
  vista, y el anfitrión puede empezar otra (también con gente nueva).

## Hitos de la etapa 4
0. Plan (completado el 2026-10-17).
1. Refactor modular y registro de juegos (completado): el poker se mueve a
   `games/poker/`, aparecen `core/`, las partidas genéricas, el WebSocket
   `/ws/{juego}/{partida_id}` y `GET /api/juegos`. El poker sigue igual y sus
   320 tests pasan con los mismos nombres.
2. Menú principal conectado al registro, con el poker accesible desde él
   (completado): cabecera común con botón Menú, cuenta y ajustes para toda la
   plataforma, confirmación al salir de una partida, "Continuar partida" en
   el menú, tokens de diseño y el servidor devuelve la web en /poker y demás
   rutas.
3. Blackjack: motor y tests, luego bots, luego interfaz (completado). Motor
   con zapato y carta de corte, seguro, doblar, dividir y rendición; bots con
   la estrategia básica en tablas (orden de niveles comprobado jugando las
   mismas rondas); mesa de media luna con el crupier, el zapato y las reglas
   impresas en el tapete. La cola de reproducción paso a paso y el panel de
   opciones construido con el esquema del servidor pasan a ser comunes.
4. Prisma: motor y tests, luego bots con simulación, luego interfaz y arte
   SVG original (completado). Motor con las reglas del clásico; bots con
   memoria de colores (Medio suelta primero las cartas que más valen, también
   los comodines); en miles de partidas a cuatro Experto > Difícil > Medio >
   Fácil; mesa con mazo, descarte, color en juego y sentido, mi mano en
   grande, selector de color, desafío, "¡Última!" y "¡Pillado!".
5. Revisión de conjunto (completado): pasada de seguridad en los tres juegos
   (partidas ajenas, otras webs, mensajes rotos o inventados, el mazo nunca
   viaja), títulos de pestaña, registro y escalado de mesa comunes, todo
   comprobado en Chrome en ordenador y en móvil, y README al día. El poker
   conserva su pantalla de inicio (con las ciegas por parejas), hecha con las
   mismas piezas comunes que el panel de opciones de los demás juegos.

### Decisiones tomadas durante la etapa 4
- Blackjack: el humano se sienta en medio de la mesa; los bots deciden el
  seguro en el momento en que se ofrece (sin pausa), y su orden de niveles se
  mide jugando todos las mismas rondas.
- Prisma: como en el clásico, se puede robar aunque se tenga jugada; el
  desafío del +4 solo enseña el resultado, nunca la mano; con "acumular +4"
  activado no hay desafío. El nivel Medio suelta primero las cartas de más
  valor, comodines incluidos (así se separa de Difícil, que los guarda).
- Los bots de Prisma, mientras "piensan", dejan al humano decir "¡Última!" o
  pillar a quien no lo dijo; justo antes de jugar, los demás bots pueden
  pillar al despistado, cada uno con la probabilidad de su nivel.

## Historial de etapas
### Etapa 1: motor, bots, servidor e interfaz simple (completa)
1. Motor de poker + tests: las 10 categorías de mano, empates por kickers,
   side pots con 3 all-ins distintos y simulaciones de manos completas
   verificando que la suma total de fichas se conserva siempre.
2. Bots + simulación: miles de manos bot contra bot con una tabla de
   resultados por nivel.
3. Servidor FastAPI + WebSocket y una interfaz simple para jugar una partida
   completa contra los bots, con panel de configuración.

### Etapa 2: pulido visual y sonoro (completa el 2026-10-10)
Solo cambió el frontend. Única excepción en el backend, aprobada el
2026-10-10: se corrigieron tests que fallaban al azar.
1. Mesa, línea de tiempo y audio (el audio se adelantó a petición mía).
2. Animaciones al estilo Balatro, fichas, fold, resaltes y movimiento
   reducido.
3. Baraja clásica y colores de casino.
4. Cierre: repaso y README. Se corrigió un fallo de audio: un volumen
   cambiado en silencio no se aplicaba hasta el siguiente sonido.

### Etapa 3: cuentas y login (completa el 2026-10-10)
1. Cuentas y login: registro, inicio y cierre de sesión; partida de invitado
   y de cuenta independientes.
2. Perfil y estadísticas, en total y por nivel de los rivales.
3. Saldo: fichas guardadas en la cuenta, llevadas a la mesa y actualizadas
   con cada mano; recarga gratis.
4. Cierre: repaso y README. Se igualó lo que tarda el primer intento de
   inicio de sesión, exista o no la cuenta.

### Etapa 4: plataforma de juegos (completa el 2026-10-17)
Menú principal, poker, blackjack y Prisma como módulos enchufables (ver
"Hitos de la etapa 4").

### Etapa 5: online con amigos (completa el 2026-10-18)
Cuentas obligatorias, fichas diarias y salas privadas en los tres juegos, en
la red de casa o con un túnel (ver "Etapa 5: online con amigos").

### Etapa 6: mesas en 3D y fichas en la mesa (completa el 2026-10-27)
Vista 3D a elegir con la 2D, cartas con física y fichas en la mesa (ver
"Etapa 6: mesas en 3D y fichas en la mesa").

### Etapa 7: modos de Prisma (completa el 2026-11-01)
Doble cara y Sin tregua, contra bots y en las salas, en 2D y en 3D (ver
"Etapa 7: modos de Prisma").

### Revisión de fallos y mejoras (completa el 2026-12-23)
Fallos de Prisma, las salas y el blackjack, y ayudas en la mesa de Prisma (ver
"Revisión de diciembre de 2026").

## Visión futura (solo referencia, NO implementar todavía)
- Publicar la plataforma en un servidor (HTTPS, límites de cuentas) para
  jugar con gente de todo el mundo sin túnel.
- Los minijuegos y las recompensas diarias quedan descartados (2026-10-17).
