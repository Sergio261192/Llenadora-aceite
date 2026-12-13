# Fase 0 — Medida con V2.10h, sin cambiar el programa (Issue #10)

Objetivo: comprobar con datos la hipótesis H1 (con el estrangulador más abierto baja la presión, sube el caudal en step 1 y sale más aceite) y caracterizar:
- la estabilidad del caudal en los últimos pulsos;
- la cola tras el cierre;
- el tiempo de ciclo real;
- el acoplamiento entre los dos grifos (E2).

No se carga nada en el PLC: solo se observa (Trace online) y se pesa.

## 0. Método principal: registrador en el PLC (petición de Sergio: «hazlo tú»)
`tools/fase0/Registro_Fase0.scl` (FB solo de lectura) + `Importar_Registro_Fase0.ps1` + `Main.xml` (V2.10h + una red) + `LEEME_FASE0.md`.
- Por llenado y grifo: los 12 últimos pulsos antes del cierre (ms respecto al cierre, step y presión en bruto en cada pulso), la presión al cerrar, la máxima en 1,5 s, los pulsos post-cierre (≤ 4), el cierre del otro grifo, Px_rel al cerrar y al final.
- Por llenado: nº, formato, pulsos de dosis, modo de grifos, **J** y ciclo máximo.
- 30 registros en anillo. Se leen con instantánea + export.
- `tools/fase0/extraer_registro.py` los convierte en trazas para `analisis_fase0.py`.
- Lógica comprobada con una transliteración en Python (`prueba_registro.py`) y de punta a punta con un export simulado (`fake_export.py`).
- **Sin compilar todavía en TIA.**
- **Limitación:** la presión solo se registra en cada pulso, al cerrar y como máximo posterior. Para ver los transitorios continuos (latencia del sensor, pico al cerrar), usar el Trace del punto 1 en algunos llenados.

## 1. Trace en TIA V19 (S7-1200), complementario: transitorios de presión
PLC_1 → Traces → Agregar nueva traza. **Antes de usarla, comprobar en TIA** (pestaña de configuración de la traza): el número máximo de señales, la memoria y la duración estimada que indica TIA para tu CPU y firmware. No se da por supuesto que quepa el llenado completo.

**Señales:**
| Señal | Dirección | Para qué |
|---|---|---|
| `E_HSC_CAUDALIMETRO_1` | %ID1000 | instante de cada pulso del grifo 1 → periodo → caudal |
| `E_HSC_CAUDALIMETRO_2` | %ID1004 | ídem grifo 2 |
| `S_EV_GRIFO_1` / `S_EV_GRIFO_2` | %Q0.0 / %Q0.1 | instante de la orden de cierre |
| `S_M3_VEL_BIT_0/1/2` | %Q8.1–%Q8.3 | step ordenado a la bomba |
| `S_MOTOR_M3_BOMBA` | %Q0.4 | bomba en marcha |
| Entrada analógica de presión | (la que tengas) | presión |
| `"Dosificado_DB".P1_rel` / `P2_rel` | estática del FB | pulsos contados desde el inicio del llenado (para el volumen total y la cola) |
| Frecuencia real del variador | si hay salida analógica o comunicación | step real (opcional) |

**Registro:**
- **Muestreo:** cada ciclo del OB1 (por defecto). Si existe una OB cíclica, mejor registrar en ella con su periodo fijo (2–5 ms).
- **Disparo:** flanco **negativo** de `S_EV_GRIFO_1` (orden de cierre). Así se captura el tramo que importa.
- **Pretrigger:** 2,5 s de partida (los últimos ~10 pulsos en step 1); **se ajusta con la primera traza real** para que empiece antes de entrar en step 1 en los dos ramales. **Postrigger:** ≥ 2 s, para que entre el cierre de los dos grifos y la cola.
- **Tamaño orientativo:** unos 3,5 s / 5 ms = 700 muestras × unos 16 bytes ≈ 11 KB. Comprobar en TIA que cabe y que la carga de CPU no aumenta el ciclo (comparar el tiempo de ciclo con la traza y sin ella en Online → Diagnóstico).
- **Con dos grifos:** la traza debe cubrir el cierre de **los dos** (lo que más interesa es el tramo final del grifo que cierra segundo). Si no cabe, hacer una segunda traza con disparo en `S_EV_GRIFO_2`.
- **Guardar** cada medición con el nombre de la condición (por ejemplo `C4_07`) y **exportarla a CSV** (botón derecho sobre la medición → Exportar). La herramienta `tools/fase0/analisis_fase0.py` lee esos CSV.

**Comprobaciones de la propia medida:**
- Resolución real = separación media entre muestras (ver el informe de la herramienta).
- La presión y los HSC se leen en el mismo ciclo (imagen de proceso). Si la entrada analógica tiene filtro en TIA (por ejemplo «débil/fuerte»), anotarlo. El desfase se estima en el análisis (H2).

## 2. Pesadas
Mismo formato y dosis. Para cada condición, **10 botellas**:
| Condición | Estrangulador | Grifos |
|---|---|---|
| C1 | posición A (≈1,4 bar) | solo grifo 1 |
| C2 | posición B (≈1,1 bar) | solo grifo 1 |
| C3 | posición A | los dos |
| C4 | posición B | los dos |
| C5 | alternando A/B entre ciclos | los dos |

Registrar por botella: condición, grifo, peso neto (g), presión leída durante el llenado y nombre de la traza (al menos 3 trazas por condición). Densidad del aceite para convertir a ml: indicar el valor usado (aceite de oliva ≈ 0,915 g/ml a 20 °C; mejor medirla).

Plantilla: `FASE0_PESADAS.csv`.

## 3. Qué decide cada resultado
- Si Q_final(B) > Q_final(A) y ΔQ × t_cola ≈ 3–4 ml → **H1 confirmada**. El cierre por caudal (B) es el camino.
- Si Q_final no cambia → H1 refutada: hay otra causa (válvula, aire, rampa) y se replantea.
- Si los periodos en step 1 varían más de ±5 % dentro de un llenado → hace falta mejor medida de tiempo (OB30) o un step final más estable antes de B.
- Si con dos grifos el grifo 2 acelera al cerrar el 1 → E2 confirmado: se trata en el diseño.
