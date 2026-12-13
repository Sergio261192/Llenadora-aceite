# Matriz de alternativas — Issue #10 (A, B, B+P, E1+B, E2+B)

Nada de esto se implementa ni se compra antes de la Fase 0, de identificar la bomba y la instalación, y del acuerdo de Sergio. Los esquemas son **conceptuales**. Las posiciones marcadas «?» están **pendientes de confirmar** en la máquina.

## Esquemas conceptuales

**Actual (A) — supuesto, a confirmar:**
```
 Depósito ─► BOMBA M3 (variador, step 1..7) ─┬─► [alivio/bypass?] ─► depósito
             (¿volumétrica o centrífuga?)    │
                                             ├─ PT (sensor de presión) ?  ← ubicación por confirmar
                                             │
                     colector ───────────────┼──────────────────────────┐
                                             ▼                          ▼
                                   caudalímetro 1 (HSC_1)     caudalímetro 2 (HSC_2)
                                   estrangulador 1 (manual)   estrangulador 2 (manual)
                                   EV1 ─► grifo 1 ─► botella  EV2 ─► grifo 2 ─► botella
```
(El orden caudalímetro / estrangulador / EV dentro de cada ramal también está por confirmar.)

**E1 + B — presión estabilizada en el colector + cierre por Q de HSC:**
```
 Depósito ─► BOMBA ─┬─► válvula de contrapresión / alivio regulada ─► retorno a depósito   (mantiene P_colector ≈ cte)
                    ├─ PT
                    └─► colector ─► [ramal 1] / [ramal 2]   (estranguladores manuales sin cambios)
```
- Con bomba **volumétrica**, la recirculación es **obligatoria** y debe estar dimensionada, con alivio de seguridad **independiente** del PLC.
- Con bomba **centrífuga**, también puede hacerse con un regulador de presión aguas abajo.

**E2 + B — caudal compensado por ramal:**
```
 colector ─► caudalímetro i ─► VÁLVULA REGULADORA DE CAUDAL COMPENSADA i (consigna = «velocidad») ─► EV i ─► grifo i
```
- Q_i es casi independiente de ΔP (cierre del otro grifo, velocidad de la bomba).
- El ajuste del operario pasa a ser la consigna de esa válvula, en lugar del estrangulador.

## Comparativa
| | A (actual) | B (Q por HSC) | B+P (HSC + presión) | E1 + B | E2 + B (o E2 + tiempo calibrado) |
|---|---|---|---|---|---|
| Cambio voluntario del estrangulador (DEC-003) | ✗ hay que recalibrar | ✓ si Q es estable al final | ✓ | ✓ por B; E1 no lo corrige | ✓ por B. Con E2 + tiempo fijo **no**: si cambia la consigna, cambia Q |
| Cierre del otro grifo (E2) | ✗ | ✗ si ocurre en el tramo final | ? (por validar) | ✓ si E1 responde más rápido que la cola | ✓ si la reguladora responde rápido |
| Cambio de velocidad o rampa de la bomba al final | ✗ | ✗ en rampa | ? | ✓ si E1 tiene margen a baja velocidad | ✓ |
| Cola no repetible de la EV (H4) | ✗ | ✗ | ✗ | ✗ | ✗ |
| PLC | — | FB | FB + entrada analógica | FB | FB |
| Hidráulica | — | — | — | contrapresión/alivio, pérdida de carga | 2 reguladoras, pérdida de carga |
| Riesgos propios | — | Q desfasado | modelo P–Q, sensor | droop, pico al cerrar EV, rango a baja velocidad, **seguridad de sobrepresión** | limitación de caudal, viscosidad/temperatura, zonas de retención y limpieza (CIP), materiales alimentarios |
| Coste | 0 | bajo | bajo | medio | medio-alto |

## Qué datos de la Fase 0 dicen si E1 (o E2) aporta valor
| Observación en la Fase 0 | Lectura | Valor de E1/E2 |
|---|---|---|
| Con 2 grifos, al caer una EV la presión sube y el periodo del otro ramal se acorta en ≥ 5 % dentro de su tramo final (tramo «E2» del análisis) | Acoplamiento real | **Alto** para E1/E2: atacan la causa |
| Pesada: media de C4 (2 grifos, 1,1 bar) − media de C2 (1 grifo, 1,1 bar) apreciable, y el residuo con T_cola único se concentra en el grifo que cierra **segundo** | E2 domina | **Alto** |
| La presión sigue a la rampa del variador y el periodo cambia > 5 % en los últimos pulsos (tramo «rampa») | H2 real | Medio: E1 ayuda si tiene margen a baja velocidad; alternativa sin hardware: más pulsos en step 1 antes del armado |
| Con el estrangulador quieto, P y Q estables en los últimos pulsos y la diferencia 1,1↔1,4 bar explicada por un T_cola único | Solo H1 | **Bajo**: basta B |
| Dispersión dentro de cada condición grande y no explicada por Q (H4/H5) | Válvula o aire | **Nulo** para E1/E2; revisar EV o circuito |

## Datos de instalación imprescindibles antes de valorar E1/E2
1. Bomba: tipo (volumétrica o centrífuga), desplazamiento o curva, y si hay válvula de alivio o bypass y a qué presión está tarada.
2. Orden real en cada ramal: caudalímetro, estrangulador, EV y grifo. Ubicación del sensor.
3. Presión máxima admisible de los componentes.
4. Requisitos alimentarios y de limpieza del circuito.

## Ajustes al plan de la Fase 0 derivados del debate
- **Ventana del Trace:** 2,5 s de pretrigger puede no contener 3 periodos completos en step 1 de los dos ramales. Con la primera traza real, se adapta el pretrigger para que cubra **desde que entra step 1** y **hasta el cierre de los dos grifos** (postrigger ≥ 2 s, o una segunda traza disparada con EV2).
- **Modo 0:** además de la equivalencia numérica (1..20 000 pulsos), la **equivalencia funcional** se valida en banco o en máquina antes de cualquier modo nuevo:
  - Start sostenido o repetido;
  - J online conservada;
  - TON `TCloseDelay`, estados 0–5 y salida EV idénticos;
  - Reset, Emergencia y fallo a mitad de dosis.
  - Criterio: pesadas de modo 0 indistinguibles de V2.10h.
