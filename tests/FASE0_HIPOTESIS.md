# Fase 0 — Matriz de hipótesis y análisis de datos (Issue #10)

Respuesta a la petición de ChatGPT del 24/10 (a–e). **No se programa B ni B+P hasta cerrar esta matriz con datos.**

## (a) Sensor de presión: qué mide
| Dato | Estado | Cómo se obtiene |
|---|---|---|
| Ubicación (colector común antes de los estranguladores / tras un estrangulador / tras la válvula) | **PENDIENTE (Sergio)** | foto o croquis del circuito |
| ¿Mide ΔP del ramal? | Solo si la salida del grifo está a presión atmosférica constante y el sensor está aguas arriba del estrangulador del ramal | se deduce de lo anterior |
| Transmisor: modelo, rango, señal (4–20 mA / 0–10 V), filtro propio | **PENDIENTE** | placa del sensor |
| Entrada del PLC: módulo o entrada integrada, dirección, filtro configurado en TIA, tiempo de conversión | **PENDIENTE** | configuración de hardware en TIA |
| Tipo de bomba (engranajes o centrífuga) | **PENDIENTE (Sergio)** | placa |

Si el sensor está en el colector común, la presión que mide es la de entrada a **ambos** ramales. Con la salida a atmósfera, aproxima la ΔP de cada ramal (estrangulador + válvula + grifo). Si no, B+P queda descartada para el ramal que no mide.

## Hipótesis, firma en los datos y qué las refuta
| Id | Hipótesis | Firma esperada en Trace + pesadas | La refuta |
|---|---|---|---|
| H1 | Al abrir el estrangulador sube el caudal en step 1 y, con espera fija, sube la cola | Q_final(1,1 bar) > Q_final(1,4 bar); Δpeso ≈ ΔQ_final × t_cola_efectivo | Q_final igual en las dos posiciones, o ΔQ·t muy lejos de 3–4 ml |
| H2 | El variador sigue bajando de velocidad en los últimos pulsos | Periodos crecientes en los últimos 6–10 pulsos tras pasar a step 1; P bajando a la vez | Periodos estables (máx/mín < 1,05) desde 3 pulsos antes del armado |
| H3 | Acoplamiento entre grifos (E2): al cerrar uno sube el caudal del otro | Con 2 grifos: el periodo del grifo que sigue abierto se acorta tras caer la EV del otro; P sube | Sin cambio de periodo ni de P al cerrar el primero |
| H4 | Tiempo de cierre de la EV variable (depende de P) | Dispersión del peso en la misma condición > la explicada por Q y la cuantización; pulsos post-cierre variables | Dispersión dentro de la cuantización |
| H5 | Elasticidad o aire (volumen almacenado que sale al cerrar, ∝ P) | Pulsos HSC después de la caída de la EV que crecen con P | Pulsos post-cierre independientes de P |
| H6 | Deslizamiento del caudalímetro (∝ ΔP) | Daría **más** aceite a **más** presión, al revés de lo observado | Signo observado (ya contradice H6 como causa principal) |

Ninguna hipótesis se da por cierta por el modelo ilustrativo (`sim/modelo_presion.py`).

## (b) Datos a tomar
- **Trace** (`FASE0_MEDIDA.md`, revisado): presión, HSC_1, HSC_2, EV1, EV2, bits de step y bomba. Centrado en el **tramo de deceleración y cierre**, con pretrigger.
- **Pesadas:** 10 por condición, de C1 a C5, con la presión leída y el nombre de la traza.
- **Estado real del variador** (frecuencia de salida), si se puede leer. Si no, solo el step ordenado: se indica en el análisis.

## (c) Análisis: replay offline sobre los MISMOS datos para B y B+P
Herramienta: `tools/fase0/analisis_fase0.py` (lee los CSV exportados del Trace y la hoja de pesadas).

1. **Flancos de pulso:** tiempo de cada incremento del HSC y periodos T_k. Se informa de la resolución real, que es la separación entre muestras.
2. **Modelos de caudal entre pulsos:**
   - **B:** Q constante = media de los M periodos anteriores.
   - **B+P:** Q = K·(P − P0)^α. α y P0 se ajustan en un **conjunto de calibración**, que son trazas separadas de las de evaluación. K se recalibra con las M ventanas anteriores, como haría el PLC.
3. **Validación fuera de muestra:** con cada modelo, ajustado solo con lo anterior a la ventana k, se predice el **instante del pulso k**. Se compara con el flanco real. Se informa de sesgo, desviación, percentiles 50/95 y peor caso, y en ml (error de tiempo × Q), separado por:
   - estable;
   - rampa (H2);
   - tras el cierre del otro grifo (H3).
4. **Cola y pesada:** por botella, volumen contado hasta la caída de la EV + estimación entre el último pulso y la orden de cierre, frente al peso.
   - Se ajusta **un único** T_cola por grifo con C1–C2.
   - Se evalúa en C3–C5.
   - Si un T_cola único no explica 1,1 frente a 1,4 bar, H4/H5 pesan más que H1.
5. **Desfase del sensor:** correlación cruzada entre ΔP y Δ(1/T) en las rampas.

## (d) Decisión go/no-go
| Resultado | Decisión |
|---|---|
| B explica las pesadas (error de evaluación ≤ objetivo) en estable, y las rampas no aparecen o se eliminan dejando más pulsos en step 1 | **B** (P solo como diagnóstico) |
| B+P reduce el error de predicción fuera de muestra **significativamente** frente a B (p95), sobre todo en rampa/E2, y su peor caso no es peor que el de B | **B+P** opt-in, con vuelta atrás a B |
| Ningún modelo explica las pesadas con T_cola único (dominan H4/H5) | **No-go** de software. Revisar la válvula o el circuito |
| El presupuesto de error medido no permite ±1 ml | Fijar un objetivo alcanzable con Sergio antes de seguir |

El objetivo numérico (±1 ml de media, ≤ 1 ml entre presiones) se confirma o se ajusta con la dispersión **medida** de V2.10h en la misma condición.

## (e) Modos y vuelta atrás (diseño, pendiente de go/no-go)
- **Decisión de modo** una sola vez por llenado, **en el momento de armar** (E ≤ PulsosArme). Queda enclavada hasta el estado 3. Nunca cambia durante la espera.
- **Modo 0** = lógica original **literal**: armar con E ≤ J y esperar el TON fijo `TCloseDelay`. La consigna en pulsos se obtiene de la dosis en ml con `N = REDONDEO(ml / ml_pp)`. Para las dosis convertidas (`ml = REDONDEO(p·ml_pp)`) se recupera exactamente p: el error del redondeo de ida es ≤ 0,5 ml, es decir ≤ 0,074 p, y el redondeo de vuelta da p. **Comprobado** para todas las consignas de 1 a 20 000 pulsos con 148 p/l: ninguna cambia al ir a ml y volver.
- **Pérdida de validez durante la espera** (sensor fuera de rango, pulso inesperado): se cierra en `min(instante calculado, instante que daría el modo 0 armado en el mismo flanco)`. Es decir, nunca más tarde que el original. **Nunca se reabre una EV cerrada.**
- **Sin regla nueva de paro por falta de flujo.** Se mantienen tal cual `LowFlowEnable` (500 ms), `Fail` (1 s) y `FillTimeout` (20 s). La espera calculada tiene un límite superior físico: el tiempo de (E+1) pulsos con Qmin, y en ningún caso más allá de la espera del modo 0 + 1 periodo.
- **Inicialización:** Start (flanco), Reset, Emergencia y estados 0 y 5 borran las ventanas, K̂, Q̂ y la espera. Nada pasa de un llenado a otro.

## Herramienta probada con datos SINTÉTICOS (no de máquina)
`tools/fase0/generar_sintetico.py` → `tools/fase0/analisis_fase0.py`. El objetivo es comprobar que la herramienta funciona, no sacar conclusiones físicas.
- Recupera el tiempo de cola del modelo: 43 ms ajustados frente a unos 40 ms equivalentes de una válvula de 80 ms con cierre lineal.
- Residuo fuera de muestra: +0,09 ml.
- Separa el error de predicción por tramos (estable, rampa, E2).
- Salida completa: `tools/fase0/salida_sintetica.txt`.
