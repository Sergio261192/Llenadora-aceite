# Registro de decisiones

### DEC-001 - Dosis en ml
- Fecha: 2026-10-14
- Decisión: la dosis de cada formato se introduce en ml, no en pulsos.
- Motivo: con 6,76 ml por pulso, la dosis en pulsos solo admite múltiplos de unos 7 ml.
- Autoridad/confirmación: Sergio.
- Impacto: interfaz de Dosificado_FB, DB_Parametros, DB_Formatos y HMI.

### DEC-002 - Regulación de la bomba sin cambios
- Fecha: 2026-10-14
- Decisión: el tiempo real se usa solo para medir el caudal y para el cierre. Los filtros y rampas de la bomba siguen con `CycleTime` (0,2).
- Autoridad/confirmación: Sergio.

### DEC-003 - Repetibilidad con cualquier presión
- Fecha: 2026-10-23
- Decisión: la solución debe mantener la dosis al mover el estrangulador. La opción A (fijar el estrangulador por formato) **no cumple** el requisito.
- Motivo: Sergio confirma que la variación aparece al mover el estrangulador y quiere libertad de ajuste.
- Autoridad/confirmación: Sergio.
- Impacto: el camino es B (cierre por caudal medido, corregido según la auditoría del PR #11), precedido de la Fase 0 de medida.

---

# Decisiones de entrada, palas, salida y paradas (LLENADORA-002)

## DEC-004 — La V1 de Sergio es la referencia de funcionamiento
- Fecha: 2026-09/10
- Decisión: la V2 replica el funcionamiento de la V1 de Sergio; solo cambia lo que él pide.
- Autoridad: Sergio.

## DEC-005 — Esclusa con dos topes
- Fecha: 2026-10-04
- Decisión: Q8.4 = tope de cola (activado retiene), Q8.5 = tope de paso (activado deja pasar); una botella entre los dos; FC1 en la esclusa.
- Autoridad: Sergio.

## DEC-006 — Tiempo de ciclo de entrada y palas (30/10/2026)
- Palas: lento al acercarse al hueco y rápido el resto (preparado, desactivado hasta probar).
- No entra una botella sin que Q8.5 se haya cerrado.
- Avanzar en cuanto hay botellas; precarga de la 1ª botella aceptada (preparada, desactivada).
- `T_Inercia_M1` a 500 ms y ajustable (en campo hay 800 ms: confirmar, `OPEN_QUESTIONS.md`).
- M1 arranca en cuanto se cierran los grifos.
- Autoridad: Sergio.

## DEC-007 — PARO = parada controlada
- Fecha: 2026-10-31
- Decisión: PARO termina el ciclo y para en un punto seguro; MARCHA reanuda. Alarma y emergencia paran al acto con reset.
- Autoridad: Sergio.

## DEC-008 — Seguridad de salida FC4
- Fecha: 2026-10-31 (requisito), 2026-11-06 (comprobación al inicio del avance)
- Decisión: FC4 solo actúa con el avance de palas, nunca con el llenado. Si FC4 está ocupada, M1 intenta despejar hasta 3 s; si se libera, el avance sigue; si no, A12 y espera hasta que se libere.
- Autoridad: Sergio.

## DEC-009 — Q8.4 solo con botella en FC1
- Fecha: 2026-11-06
- Decisión: Q8.4 no puede cerrar sin botella en FC1 (si no, no deja pasar botellas). Se mantiene mientras Q8.5 está abierto.
- Autoridad: Sergio.

## DEC-010 — A06 y tiempos simplificados
- Fecha: 2026-11-06
- Decisión: A06 con FC1 directa (la máquina funcionaba bien y salía A06). Tiempos de ajuste redundantes fuera de la pantalla (de 14 a 9); los internos quedan fijos (100 ms / 150 ms).
- Autoridad: Sergio ("me gusta lo que propones").

## DEC-011 — Conservar los datos de campo en cada carga
- Fecha: 2026-11-06
- Decisión: cada paquete respeta los valores actuales (contador total de botellas incluido): instantánea antes de generar, "solo cambios" al cargar.
- Autoridad: Sergio.

## DEC-012 — Alarmas como en la flowpack
- Decisión: avisos de bit estándar de TIA (palabra `Alarmas_1`, bits `Al_1_n`) en la vista de avisos; nivel 1 para la máquina, avisos solo informan.
- Autoridad: Sergio.

## DEC-013 — V2.10j es el funcionamiento ideal
- Fecha: 2026-12-13
- Decisión: el comportamiento actual de la máquina es el ideal y la referencia. Nada lo cambia sin petición expresa.
- Autoridad: Sergio.
- Impacto: los hallazgos abiertos de la auditoría se tratan como puntos a revisar con Sergio, no como cambios automáticos.

## DEC-014 — Repositorio propio
- Fecha: 2026-12-13
- Decisión: el proyecto pasa a su propio repo (`Llenadora-aceite`) con las dos líneas de trabajo juntas, gestionado con Claude Code. Estructura alineada con la flowpack (pendiente de revisar con el portátil).
- Autoridad: Sergio.
