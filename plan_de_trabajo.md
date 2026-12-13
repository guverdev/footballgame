# Plan de trabajo: Gameplay Football + mejoras de Football Lab

## Objetivo y alcance
Usar Gameplay Football (C++, `~/Downloads/GameplayFootball`) como base de jugabilidad y sumarle lo visual de Football Lab:
cinemáticas, calidad del pasto, movimiento, tifos, público y publicidad. Debe correr en la Mac del usuario (arm64, macOS 15).

Fuera de alcance por ahora: Windows/Linux (el código queda portable, pero solo se prueba en Mac), modo en línea, editor de equipos.

## Referencias consultadas
- Código de Gameplay Football: `src/onthepitch/match.cpp` (estadio, tableros, cámara), `src/onthepitch/proceduralpitch.cpp` (pasto procedural), `data/media/objects/stadiums/test/test.ase` (2.856 tiras de público, 23 tableros).
- Football Lab, copia de captura `~/Downloads/web-con-ia-jmd/readysetgo/fl55/src`: `render/pitch.js` (franjas de corte, ruido macro, desgaste, briznas), `render/crowd.js`, `render/billboards.js`, `game/replay.js`, `game/preview.js` (cinemático, tifo).
- Memoria del proyecto Football Lab (flujo de partido tipo transmisión: cámara lateral estable, cortes solo en balón parado, celebración con 3 cortes + repetición ≈ 14 s).

## Etapas y actividades

### Etapa 0: Base en Mac
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E0-A1 | Compilar en macOS arm64 | `build/gameplayfootball` | Compila sin errores | ✅ Hecha 13-12 | `make` termina en 100 % |
| E0-A2 | Ventana y render en el hilo principal | parche `thread.hpp`, `main.cpp`, `graphics_system.cpp` | Abre ventana con OpenGL 4.1 | ✅ Hecha 13-12 | log: «Using OpenGL version 4.1 Metal» |
| E0-A3 | Shaders compatibles con perfil core | `texture2D` → `texture` | Shaders compilan | ✅ Hecha 13-12 | sin errores de shader en el log |
| E0-A4 | Arnés de prueba | `GF_QUICKSTART`, `GF_AIONLY`, `GF_SHOT_DIR`, F11 | Captura un partido IA vs IA sin tocar nada | ✅ Hecha 13-12 | capturas del partido en marcha |

| E0-A5 | Cielo y neblina | `postprocess.frag` | Estadio nítido, cielo con degradado | ✅ Hecha 13-12 | Cumple: niebla 25 % → 12 %, cielo azul |
| E0-A6 | Cierre sin caída en Mac | `SDL_Quit` en el hilo principal | Salir no genera reporte de caída | ✅ Hecha 13-12 | Cumple: sin reporte nuevo tras 2 cierres |

### Etapa 1: Pasto
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E1-A1 | Franjas de corte en el color (no solo en el relieve) | `proceduralpitch.cpp` | Franjas visibles en la cámara de juego | ✅ Hecha 13-12 | Cumple: 18 franjas visibles en capturas de juego y en la toma ancha |
| E1-A2 | Variación macro y desgaste (áreas chicas, punto penal, círculo central) | idem | Zonas gastadas visibles y suaves, sin parches cuadrados | ✅ Hecha 13-12 | Cumple: desgaste suave en área chica y círculo central |
| E1-A3 | Más resolución de detalle cerca de la cámara | shader `simple.frag` o textura de detalle | Sin pérdida de fps notable (medir) | ⬜ Pendiente | |

### Etapa 2: Publicidad
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E2-A1 | Vallas LED con los textos de Football Lab (FOOTBALL LAB, JUEGO LIMPIO, VAMOS LOCAL…) | `media/textures/led/` (tools/assets.py) | Se leen en la cámara de juego | ✅ Hecha 13-12 | Cumple: legibles en tomas laterales y de cabecera |
| E2-A2 | Texto que corre y «¡GOOOOL!» parpadeando 6 s tras un gol | `stadiumfx.cpp` (LedScroller) | El texto se desplaza; en gol cambia | 🔄 En curso | Desplazamiento verificado entre capturas; falta ver un gol en captura |
| E2-A3 | Anillo LED entre bandejas (`abstractads.png`) | textura nueva, también corre | Coherente con las vallas | ✅ Hecha 13-12 | Cumple: proporción 165:1 medida de la malla, letras sin estirar |
| E2-A4 | Logos de los auspiciadores del hackathon (Pragmatic, Holistec, GPERÚ, PJG System, Imports King, Anthony Baldoceda) en vallas y anillo | `media/textures/sponsors/` (logos del flyer + CREDITOS.txt) y `tools/assets.py` (`sponsor_tiles`, `mixed_strip`) | Logos sin deformar, legibles en el juego, tira sin corte en la unión | ✅ Hecha 13-12 | Cumple: vallas con dos logos por cada texto de Football Lab (tira de 7655 px, sin salto al dar la vuelta) y anillo de 5280×32 con los seis logos 5 veces. Capturas a 1920×1080 con `GF_CAM`: de cerca se leen los seis logos y «ANTHONY BALDOCEDA»; en la toma ancha se distinguen las placas. «¡GOOOOL!» queda igual |

### Etapa 3: Público
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E3-A1 | Hinchas dibujados con máscara de camiseta y colores reales de los equipos | `tools/crowd_gen.py` + `CrowdAnimator` | Personas reconocibles, colores por tribuna | ✅ Hecha 13-12 | Cumple: cabecera local, visitante y laterales mezclados con los colores de la base |
| E3-A2 | Animación (4 cuadros de espera, más rápidos cerca del arco) | `CrowdAnimator::Update` | Se mueve sin parpadeo | 🔄 En curso | Falta verificar en video o en ráfaga de capturas |
| E3-A3 | Euforia tras gol (4 cuadros de festejo, solo la hinchada del que anotó) | idem | Se pone de pie y salta en gol | 🔄 En curso | Programado; falta captura de un gol |

### Etapa 4: Tifos
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E4-A1 | Tifo gigante en la tribuna detrás de cada arco | `tools/tifo_gen.py` → `fx.ase` + texturas; `TifoAnimator` en `stadiumfx.cpp` | Visible en la salida y en las tomas de cinemática | ✅ Hecha 13-12 | Cumple: capturas t4, el tifo «AGUANTE RIVAL» sube fila por fila, se sostiene 20 s y baja; lema con color legible aunque el equipo vista de blanco. Tras gol: mismo código, sin captura aún |
| E4-A2 | Banderas y trapos que se agitan | idem | Movimiento visible | ✅ Hecha 13-12 | Cumple: 6 trapos en la valla de fondo y 2 laterales con ondulación; 7 banderas por fondo que ondean y se bajan mientras está el tifo. Pendiente menor: letrero LED corta la palabra en la unión entre tableros |
| E4-A3 | Tifos del hackathon: cara de Anthony Baldoceda en cartulinas (local) y logos de los auspiciadores (visita) | `tools/tifo_gen.py` (`tifo_face`, `tifo_sponsors`) | Cara y logos con sus colores reales; se sigue viendo la rejilla de cartulinas y la subida fila por fila | ✅ Hecha 13-12 | Cumple: la cara es un mosaico de 28×28 cartulinas entre «ANTHONY» y «BALDOCEDA», cuyas letras toman el color del equipo; el tifo visitante lleva Pragmatic, Holistec, GPERÚ, PJG System e Imports King en placas con marco oscuro, para que no se pierdan si el equipo viste de blanco. Usa la máscara 0, que conserva el color, sin tocar C++. Capturas a 1920×1080 de los dos fondos: la subida se ve a medias a los ~3 s y completa después |
| E4-A4 | Banderolas: más y más grandes, de auspiciadores y de hinchada, en las dos bandejas, más paños colgantes | `tools/tifo_gen.py` escribe `textures/tifo/fx_items.txt`, que `TifoAnimator::Load` lee (columna opcional para ocultar mientras está el tifo de un equipo) | Ondean, se leen desde las cámaras de arco y lateral, no tapan el tifo | ✅ Hecha 13-12 | Cumple: 29 texturas y 64 quads. Hay 5 paños en la valla de cada fondo, 7 en cada lateral, 3 en el frente alto de cada fondo (se ocultan mientras está ese tifo) y 5 paños más 4 colgantes de 4,2×3,3 m en el frente alto de cada lateral. Lemas nuevos: PASIÓN LOCAL, RIVAL DE CORAZÓN y JUEGO LIMPIO. Capturas con `GF_CAM` del fondo local y de los dos laterales. 195–218 fps a 1920×1080. Pendiente: desde la cámara de TV lejana se ven chicas y con bruma; falta captura con la cámara de tiro libre |

### Etapa 5: Cinemáticas
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E5-A1 | Tras gol: cortes de cámara (goleador, hinchada, banco) | cámara cinemática en `match.cpp` | 3 cortes, luego vuelve al juego | ✅ Hecha 13-12 | Cumple: `UpdateGoalCinematics`: 1–2,8 s goleador de frente y bajo; 2,8–4,3 s fondo de la hinchada con su tifo; 4,3–6 s giro bajo alrededor del festejo. Verificado con `GF_FORCE_GOAL_MS` (capturas cine1–cine3) |
| E5-A2 | Repetición automática del gol, más lenta y desde otro ángulo | usa el sistema de repetición existente | Se ve la jugada completa | ✅ Hecha 13-12 | Cumple: `ReplayPage::AutorunGoal`: de gol−4,5 s a gol+1,2 s; tele baja lateral a 0,75× y cámara a ras del poste a 0,45×; vuelve sola al partido (saque del medio en la captura); cualquier botón la salta |
| E5-A3 | Balón parado: cámara baja detrás del ejecutor | idem | Tiro libre y córner con toma propia | ✅ Hecha 13-12 | Cumple: `UpdateSetPieceCamera` para tiro libre, córner y penal, hasta 1,1 s después del remate. Verificado con `GF_FORCE_SETPIECE="8000,f"` y `"8000,c"` |

### Etapa 6: Movimiento
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E6-A1 | Definir con el usuario qué «movimiento» quiere de Football Lab | decisión | — | ✅ Hecha 13-12 | el usuario da sus `.glb` de ~/Downloads para los jugadores |
| E6-A2 | `tools/glb2gf.py`: GLB con esqueleto → `fullbody.ase` del motor (pose de reposo del motor, pesos de hueso en colores de vértice, ≤ 8 k triángulos) | `data/media/objects/players/glb/outfield/` | Carga sin aserciones y se deforma con las animaciones del motor | ✅ Hecha 13-12 | Cumple: football_player.glb 186 k → 6 k triángulos; vista previa igual a la pose base del motor; capturas g1/g2 con los 22 jugadores corriendo sin roturas; 300 fps (antes 445). `GF_CLASSIC_PLAYERS=1` vuelve al cuerpo original |
| E6-A3 | Color de la camiseta del equipo sobre la textura del GLB | `outfield_kit_mask.png` + `src/onthepitch/glbkit.cpp` | Cada equipo con su color | ✅ Hecha 13-12 | Cumple: captura g2, FCB rosado con medias azules, RMD blanco con medias marino; arqueros verde/naranja; árbitro negro |
| E6-A4 | Variantes por jugador (otros GLB) y arquero propio | `GlbBodies` en `glbkit.cpp`; 5 cuerpos: outfield, messi, neymar, cr7, keeper | Cada jugador con uno de los cuerpos; arquero con el suyo | ✅ Hecha 13-12 | Cumple: captura g3 con cuerpos mezclados y recoloreados; `GF_GLB_BODY=keeper` (g5) muestra el arquero estilizado en todos. Máscara de camiseta automática (k-means). Archivos `<modelo>_body.ase` con nombre único (el gestor indexa por nombre de archivo) |

### Etapa 7: Identidad
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E7-A1 | Equipos y jugadores con nombres propios, no parodias de clubes reales | base de datos | Sin nombres que imiten clubes o jugadores reales | ⏸️ Bloqueada | espera decisión |

### Etapa 8: Hackathon Ready Set Go (criterios sorpresa)
| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E8-A1 | Pantalla de inicio y menú principal de la hackathon | `tools/hack_gen.py`, `mainmenu.cpp` | Sin la pantalla ni el menú del motor: cartel de la hackathon, botones «Jugar partido», «Gol Benchips», «Baggio 1994», «De sol a lluvia» | ✅ Hecha (13-12) | Cumple. Recorrido con `GF_KEYS` y capturas: cartel, menú con auspiciadores, los botones lanzan el partido |
| E8-A2 | De sol a lluvia | `postprocess.frag`, `HackathonShow::Process` | El clima cambia durante el partido | ✅ Hecha (13-12) | Cumple. Capturas con `GF_RAIN_MS=1000`: cielo y bruma grises, luz del sol al 38 %, rayas de lluvia, aviso «Empieza a llover» |
| E8-A3 | Penal de Baggio (USA 1994) | `hackathon.cpp`, `elizacontroller.cpp`, `humanoid.cpp`, `referee.cpp` | El tiro se va sobre el travesaño y el pateador queda de pie, cabeza abajo | ✅ Hecha (13-12) | Cumple. Log `GFHACK penal sin gol (… z 4.1)`; capturas: dos cortes de cámara, sepia, rótulo, saque de meta demorado 6,5 s |
| E8-A4 | Penal anunciado por Pragmatic y Holistec | `penal.png`, `strip_penal.png`, `LedScroller::LoadExtra` | Los dos logos aparecen al cobrarse el penal | ✅ Hecha (13-12) | Cumple. Capturas: banda superior y vallas LED «PENAL · PRESENTADO POR» |
| E8-A5 | Anthony en el tifo | (ya estaba: `tifo_gen.py`) | Se ve en la cinemática del gol | ✅ Hecha (13-12) | Cumple. Captura del corte a la tribuna tras el gol de penal |
| E8-A6 | PJG System en el marcador del gol de penal y panel Benchips con estadísticas | `gol_pjg.png`, `benchips.png`, textos en `HackathonShow::Put` | Marcador con el logo y el resultado; panel con pateador, velocidad, colocación, tiempo al arco y penales anotados | ✅ Hecha (13-12) | Cumple. Captura: «FCB 1 - 0 RMD», Ingestia, 118 km/h, izquierda arriba, 0,4 s, 1 / 1 |
| E8-A7 | Gol Benchips grabado y con texto para compartir | grabador en `opengl_renderer3d.cpp`, `HackathonShow::FinishClip` | Queda un video y un texto breve | ✅ Hecha (13-12) | Cumple. `~/Movies/GolBenchips/20261213-153107/`: `gol_benchips.mp4` 1280×720, 8,55 s, y `compartir.txt`. No se sube solo a ninguna red: eso lo hace la persona |

### Etapa 9: Pedidos de la tarde del 13-12 (uniforme, controles, tecla E, menú, letra)

| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E9-A1 | Uniforme igual en todo el equipo | `glbkit.cpp` (`Recolour`) | Ningún compañero con rayas, mangas o tono distinto | ✅ Hecha (13-12) | Cumple. Antes: rayas (cuerpo Messi), mangas azules (CR7) y liso en el mismo equipo. Después, captura de partido: FCB todo salmón, RMD todo blanco. Costo: el uniforme queda de un solo color (se deja de usar el color secundario). |
| E9-A2 | Menú de controles | `ControlsPage` en `mainmenu.cpp`, `controls.png` (`hack_gen.py`), página `e_PageID_Controls` | Hoja con las teclas reales, en español, accesible desde el menú | ✅ Hecha (13-12) | Cumple. Captura: tres columnas (Siempre, Con la pelota, Sin la pelota), teclas leídas de `input_keyboard_N`, botones «Volver» y «Cambiar teclas». |
| E9-A3 | Que no se malogre al mantener E | `main.cpp` (CFPreferences), `opengl_renderer3d.cpp` (`SDL_StopTextInput`) | Mantener E (correr) no abre el selector de acentos de macOS ni pierde el teclado | 🔄 En curso (13-12) | Causa medida: `defaults read -g ApplePressAndHoldEnabled` = 1 en esta Mac. Partido simulado con E mantenida 27 s y 12 pulsaciones: sigue vivo, reloj en 02:01, sin errores. Falta la prueba con el teclado real: las teclas simuladas no pasan por el sistema. |
| E9-A4 | Menú más bonito | panel con dos columnas y encabezados, botones nuevos (`button.cpp`), paleta en `menutask.cpp` | Se lee mejor y se ve de una pieza | ✅ Hecha (13-12) | Cumple en captura. Las capturas del juego salían con fondo blanco por el canal alfa: `SaveScreenshot` ahora escribe alfa 255. |
| E9-A5 | Cambiar la letra | Barlow (OFL) en `media/fonts/barlow`, por defecto en `main.cpp` y en las imágenes de `hack_gen.py` | Botones, marcador e imágenes con la misma familia | ✅ Hecha (13-12) | Cumple en captura de menú y controles. |

### Etapa 10: Publicar en HTML5 (port a WebAssembly)

Decisión del usuario (13-12, 16:35): port real del juego C++ a WebAssembly, sabiendo que no llega a la evaluación de las 6:30 p. m. y que son varios días de trabajo.

| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E10-A1 | Cadena de compilación | Emscripten instalado, fuentes de Boost.Thread y Filesystem 1.89 en `wasm/boost_src` | `emcc --version` responde | ✅ Hecha (13-12) | Cumple: Emscripten 7.0.5 por emsdk en `~/emsdk`; puertos SDL2, SDL2_image, SDL2_ttf, SDL2_gfx y SQLite con `-pthread` |
| E10-A2 | Compilar y enlazar todo a wasm | `wasm/build.sh`, objetos y `gameplayfootball.js/.wasm` | Enlaza sin símbolos pendientes | ✅ Hecha (13-12) | Cumple: `wasm/build.sh` termina con salida 0; `gameplayfootball.wasm` 6,7 MB, `.data` 86 MB |
| E10-A3 | Arranque en el navegador | hilo del juego en un worker, render en el hilo principal por cuadros, datos precargados | Llega al cartel de inicio en Chrome sin ventana | ✅ Hecha (13-12) | Cumple: Chrome sin ventana llega al cartel de inicio en ~7 s, 0 errores de consola |
| E10-A4 | Render en WebGL2 | shaders a `#version 300 es`, formatos de textura y FBO válidos en GLES3, gamma sin `GL_FRAMEBUFFER_SRGB` | Menú y partido se ven como en la Mac (captura comparada) | ✅ Hecha (13-12) | Cumple: los 6 shaders compilan y enlazan en WebGL 2 (`scratchpad/web/shaders.mjs`); menú y partido se ven (césped, tribunas, carteles). Hubo que: versión en la primera línea, `sample` es palabra reservada, sin división entero/float, tipos de textura por formato, RGB a RGBA en SRGB8, `GL_BACK`, `glBufferData` en vez de `glMapBufferRange`, lienzo sin alfa y con `preserveDrawingBuffer` |
| E10-A5 | Teclado, sonido y partido completo | eventos SDL, OpenAL | Se juega un partido y los tres criterios sorpresa corren | 🔄 En curso (13-12) | Parcial: el criterio Gol Benchips corre completo en el navegador (penal, gol, panel, repetición); audio en estado `running` con 18 sonidos cargados. Falta: oírlo en un navegador real, Baggio 1994, De sol a lluvia y un partido entero |
| E10-A6 | Rendimiento y página | medición de cuadros por segundo, página de carga | 30 cuadros por segundo o más en una laptop | ✅ Hecha (13-12) | Cumple en esta Mac (M4 Pro, Chrome sin ventana, 1280×720): 45 a 60 cuadros por segundo en partido (línea `GFFPS` de la consola). Sin medir en una laptop modesta |
| E10-A7 | Publicación | carpeta en el servidor con cabeceras COOP y COEP | Abre desde jmd-learn.online y se juega | ⬜ Pendiente | Requiere confirmación del usuario antes de subir. |

### Etapa 11: Narración, marcador y cinemática (13-12, pedido de las 18:07)

| ID | Actividad | Entregable | Criterio de aceptación | Estado | Verificación |
|---|---|---|---|---|---|
| E11-A1 | Narración con la voz de Guver | 11 frases en `data/media/sounds/narracion/` cortadas de su nota de voz (`tools/narracion/armar.sh`); `HackathonShow::Say` las dispara en inicio, penal, gol, gol de penal, fallo, Baggio, lluvia, palo y final; el público baja mientras habla | Cada frase se entiende y suena en su evento | 🔄 En curso | Parcial: whisper transcribe bien las 11; compila en nativo y web. Falta oírlas dentro del juego. Se probó clonar la voz (Qwen 1.7B) y el usuario pidió usar la grabación real |
| E11-A2 | Marcador «por PJG System» | `marcador_por.png` junto al marcador (`scoreboard.cpp`, `hack_gen.py`) | Se lee «Marcador por PJG System» durante el partido | ✅ Hecha | Cumple: visible en las capturas del partido en el navegador |
| E11-A3 | Cinemática sin radar | el radar se oculta en penal, cortes tras el gol, repetición y 1994 | Ninguna toma cinemática lleva el radar encima | ⬜ Pendiente de captura | |
| E11-A4 | Italia vs Perú y camiseta BAGGIO | equipos, emblemas y uniforme; pateador con BAGGIO y el 10 | Carga y marcador con ITA y PER; se lee BAGGIO en la espalda | 🔄 En curso (otro agente) | |

## Puntos de control
- `puntos_de_control/cp0_base_mac.patch` (13-12): base que compila y corre en Mac, más arnés de prueba.
- `puntos_de_control/cp1_pasto_vallas_publico.patch` (13-12): pasto, vallas LED, anillo, público animado, cielo. Las texturas se regeneran con `tools/.venv/bin/python tools/assets.py all`.
- `puntos_de_control/cp2_tifos.patch` (13-12): trapos, banderas y tifo animados (`tools/tifo_gen.py`, `TifoAnimator`).
- `puntos_de_control/cp5_cuerpos_proporciones.patch` (13-12): menos deformación de cerca: 16 k/12 k triángulos con colocación óptima y vértices sueltos devueltos a la superficie; cada segmento se estira parejo a lo largo del hueso hasta las articulaciones del motor. `GF_CAM_CLOSE=dist,altura,fov` sigue al jugador con el balón. 235 fps a 1920×1080.
- `puntos_de_control/cp6_cuerpos_fieles.patch` (13-12): cuerpos fieles al modelo. Comparación justa (modelo original renderizado vs. mismo cuerpo en el juego con `GF_GLB_ORIGINAL_KIT=1`) mostró dos fallas: (1) el ancho de hombros se encogía junto con el torso (Messi −25 %); ahora cada cuerpo usa su propio ancho (`width` en `<name>_body.txt`, el motor escala solo la x de los hombros); (2) la cintura engordaba ~25 % y la camiseta salía como capa al erguirse: el tronco se inclinaba con los pesos propios del modelo y el motor lo enderezaba con otros. Ahora cadera/pecho se mezclan con el mismo peso por altura (`bend_share`) al convertir y en el motor, girando sobre la articulación middle. Imagen: `puntos_de_control/comparacion_cuerpos.jpg`. Arquero estilizado: el tronco se mide desde la articulación middle hasta los hombros del modelo y el tope bajó a 0,45; queda ×0,597 sin estirar (desajuste 0,0 cm en los cinco cuerpos).
- `puntos_de_control/cp7_cinematicas_patrocinadores.patch` (13-12): cinemáticas E5 (cortes tras el gol, repetición lenta en dos ángulos, cámara de balón parado), patrocinadores de la hackathon en vallas LED, anillo, tifos y banderolas (E2-A4, E4-A3, E4-A4), y pantalla de inicio blanca con sus logos (`tools/intro_gen.py`). Ayudas de prueba: `GF_FORCE_GOAL_MS`, `GF_FORCE_SETPIECE`.
- `puntos_de_control/cp8_brazos_messi.patch` (13-12): brazos de Messi. Las proporciones ya coincidían con el modelo (brazo 0,161 H frente a 0,154 H). El defecto eran las mangas de la camiseta pegadas al pecho y la clavícula: solo 29 % de su peso iba al brazo. Formaban «alitas» y el brazo se veía corto y delgado. `sleeve_weights` en `tools/glb2gf.py` pasa ese peso al brazo, solo en la mitad superior del tubo del brazo y en vértices que ya tenían peso de brazo (> 0,03), para no arrugar el costado del pecho. Comparación: `puntos_de_control/messi_brazos_antes_ahora.jpg`.
- `puntos_de_control/cp9_hackathon.patch` (13-12): etapa 8 completa. Módulo `src/onthepitch/hackathon.cpp` (clase `HackathonShow`, dueña `Match`), escenario global `GetHackathonScenario()` en `gamedefines`, imágenes con `tools/.venv/bin/python tools/hack_gen.py` (desde `tools/`). Ayudas de prueba: `GF_PENAL_MS`, `GF_BAGGIO`, `GF_PENAL_GOL`, `GF_RAIN_MS` (-1 = nunca) y `GF_KEYS="3000:return,6000:down"` para recorrer los menús sin persona. El log imprime `GFHACK …` y `GFCLIP <carpeta>`. Los originales de `intro01.png`, `title01.png` y `megabackground01.jpg` siguen en git (`git checkout -- <archivo>`).
- `puntos_de_control/cp4_varios_cuerpos.patch` (13-12): cinco cuerpos GLB a la vez.
- `puntos_de_control/cp3_jugadores_glb.patch` (13-12): jugadores GLB (`tools/glb2gf.py`, venv `tools/.venv-mesh` con Python 3.12 + pymeshlab; `glbkit.cpp`). Regenerar: `tools/.venv-mesh/bin/python tools/glb2gf.py ~/Downloads/football_player.glb --name outfield --tris 6000 && tools/sync_data.sh`.
- `puntos_de_control/cp10_menu_controles_uniforme.patch` (13-12): etapa 9 antes del cambio de letra (uniforme, controles, tecla E, menú).

## Cambios y decisiones
- 13-12: E6 se resuelve con los `.glb` del usuario. Los trapos y el tifo usan los textos del Football Lab de noviembre.
- 13-12: el usuario cambió el rumbo: la base es Gameplay Football y se le suma lo de Football Lab (antes se pensó al revés).
- 13-12: la referencia es el Football Lab original de noviembre (FootballLab_App v5.x), no las copias del hackathon. Se bajó del banco (release coursera-20261208) a una carpeta temporal para consultarlo.
- 13-12: se agregó `GF_CAM` (cámara fija) al arnés para revisar tribunas y, luego, las cinemáticas.

- 13-12: el gol preparado («Gol Benchips») deja al arquero quieto en su línea y fija la trayectoria del balón tras el toque. Sin eso el arquero atajó el primer intento y el criterio pedía un gol seguro. En «Jugar partido» los penales son los del motor: pueden atajarse.
- 13-12: el fondo de los menús es un plano 3D con cámara muy cerca (un séptimo de la textura llena la pantalla). Un logo blanco en esa textura deja la pantalla entera en blanco; por eso el fondo solo lleva césped, cal y letras tenues, y los auspiciadores van en su propia fila (`sponsors.png`).
- 13-12: no hay archivo de logo de Benchips: el panel y el rótulo usan su nombre en letras.

## Verificación final
Pendiente.

## Historial de versiones
- v1 (13-12-2026): plan inicial.
- v2 (13-12-2026): etapas 1 a 3 casi cerradas.
- v9 (13-12-2026): etapa 8, criterios sorpresa de la hackathon y menú propio.
- v10 (13-12-2026): etapa 9 (uniforme, controles, tecla E, menú, letra) y etapa 10 abierta (port a WebAssembly).
