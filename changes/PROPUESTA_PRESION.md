# Propuesta: cierre con observador de caudal (pulsos + presión) — Issue #10

Estado: **PROPUESTA PARA DEBATE** (no implementada). Origen: Sergio, 23/10 — «tengo una señal analógica con la presión de forma continua, y varía también con la velocidad de la bomba: hay que representar cómo afecta y tenerlo en cuenta».

## 1. Representación (modelo ilustrativo)
`sim/modelo_presion.py` → `sim/modelo_presion.png`, `sim/modelo_presion_output.txt`.

**Supuestos (no medidos):**
- bomba con curva P = 2,1·n² − A·Q² (2,1 bar a caudal 0 en step 1, que es la presión estática que ve Sergio);
- grifo con estrangulador como orificio: Q = K·√P;
- A se ha ajustado para que K = 25,4 dé 1,4 bar y K = 34,2 dé 1,1 bar;
- válvula de 80 ms, scan de 3–8 ms, ruido del sensor de 5 mbar;
- cada método se calibra una sola vez con el estrangulador a 1,4 bar.

**Resultados (un grifo, 500 ml):**
| Presión al llenar | Cierre actual (espera fija) | Cierre por pulsos (V2.11 corregida) | Pulsos + presión |
|---|---|---|---|
| 1,4 bar (calibración) | +0,1 ml | 0,0 | 0,0 |
| 1,1 bar | **+2,7 ml** | +0,1 | +0,1 |
| 1,1 bar con el variador aún bajando de step 2 a 1 al final | **+3,7 ml** | **−1,1 ml** | +0,2 |

- El modelo **reproduce el signo y el orden de magnitud observados**: más aceite a menos presión, unos 3 ml. Es coherente con H1, pero no la prueba.
- Si el caudal **cambia dentro de los últimos pulsos** (rampa del variador o cierre del otro grifo), el cierre solo por pulsos usa un caudal ya desfasado y se equivoca. La presión, que se lee en cada scan, lo detecta en el momento.

## 2. Idea
- Los pulsos dan el volumen **exacto pero cada 6,76 ml**.
- La presión da **cómo cambia el caudal en cada scan**, pero no su valor absoluto: depende de la posición del estrangulador, que no se conoce.
- Se combinan: en cada llenado, los últimos pulsos calibran K del grifo (K = Q/√P). Entre pulsos, el volumen se integra con K·√P(t). En cada pulso, el volumen estimado se corrige al valor contado.

## 3. Ecuaciones (por grifo i)
1. `Pf` = presión filtrada (1er orden, unos 20 ms).
2. **Calibración de K en este llenado**, en step 1, con las M = 3 últimas ventanas completas entre pulsos [t_a, t_b]:
   `K̂_i = M·ml_pp / Σ(√Pf·dt)` entre t_a y t_b.
   - La forma integral sigue siendo válida aunque la presión cambie (rampa).
   - **Validez:** en cada una de las M ventanas, |Σ(K̂·√Pf·dt) − ml_pp| ≤ 10 %, y K̂ dentro de [Kmin, Kmax].
3. **Observador:** `V̂_i = ml_pp·cuenta_i + Σ(K̂_i·√Pf·dt)` desde el último pulso, que reinicia la suma. El error queda acotado a un pulso.
4. **Cierre** (cuando E ≤ PulsosArme): cerrar cuando `V̂_i + K̂_i·√Pf·T_Valvula ≥ Dosis_ml_i`.
   - Si el otro grifo cierra y sube P, el observador lo ve en el mismo scan (E2).
5. **Vuelta atrás:**
   - K̂ no válido → cierre por pulsos corregido. Si tampoco es válido → `ModoCierre` 0 (cierre actual).
   - Sensor fuera de rango (4–20 mA con rotura: < 3,6 mA o > 21 mA) → cierre por pulsos y aviso.
   - Sin pulsos durante 3·T̂ con la válvula abierta → cierre y alarma de bajo caudal existente.
6. **Inicialización:** se borra todo en el flanco de Start, Reset, Emergencia y en los estados 0 y 5. K̂ **no** pasa de un llenado a otro.
7. **Parámetros nuevos:** `ModoCierre` (0/1/2; 0 por defecto = cierre actual), `T_Valvula_1/2`, escala del sensor (bar a 4 y a 20 mA), `Kmin`/`Kmax`.

## 4. Qué hay que confirmar antes (se añade a la Fase 0)
- **Dónde está el sensor:**
  - en el colector común, antes de los estranguladores → vale para los dos grifos, cada uno con su K;
  - después de un estrangulador → solo para ese grifo.
- **Ley P–Q:** orificio (Q ∝ √P) o laminar, por la viscosidad del aceite (Q ∝ P). Con la Fase 0 se ajusta el exponente: Q de los periodos frente a P en el Trace. Como K se recalibra en cada llenado, un exponente mal elegido solo afecta a los cambios de P dentro del último pulso.
- **Respuesta del sensor:** que la entrada analógica (proceso cada OB1) siga a la rampa del variador sin un filtrado excesivo del transmisor.
- **Tipo de bomba:** volumétrica o centrífuga. Cambia la forma de la curva, no el método.

## 5. Comparativa
| | Cierre actual | Por pulsos (B) | Pulsos + presión (B+P) |
|---|---|---|---|
| Estrangulador movido, bomba estable | ✗ ~3 ml/0,3 bar | ✓ ±0,5 ml* | ✓ ±0,5 ml* |
| Rampa del variador o cierre del otro grifo al final | ✗ | ✗ ~1 ml | ✓ |
| Depende del sensor | no | no | sí (con vuelta a B) |
| Complejidad | — | media | media + entrada analógica |
| Riesgo frente a V2.10h con ModoCierre 0 | — | nulo | nulo |

\* Si la válvula es repetible (supuesto S2).

## 6. Recomendación de Claude
**B+P con vuelta atrás a B y a 0**: es la única que cumple DEC-003 también con transitorios. Orden:
1. Fase 0, con presión en el Trace.
2. Debate y conformidad de ChatGPT.
3. Implementación con integración completa y compilación en V19.
4. Auditoría.
5. Campo, con los criterios del PR #11.
