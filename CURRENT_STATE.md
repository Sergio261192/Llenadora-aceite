# Estado actual

- Fecha: **2026-12-13**
- TIA Portal V19 · CPU S7-1200 1214C · HMI KTP400 Basic
- Versión en máquina: **V2.10j** (importada y compilada el 06/11/2026 20:59: PLC 0 errores / 0 avisos, HMI 0 errores / 0 avisos, 179 tags).
- **Sergio (13/12/2026): el funcionamiento actual es el ideal.** Es la referencia de cualquier cambio futuro.

## Qué lleva la V2.10j (respecto a la V2.10h)
- Inicio del llenado en cuanto hay botella en FC1 (sin esperar la evacuación) y protección `Llenadas` contra doble llenado.
- M1 arranca en el mismo ciclo en que se cierran los dos grifos (`LiberarM1`).
- PARO = parada controlada (puntos de parada seguros); alarma/emergencia = instantánea con reset.
- Cargar formato borra la referencia: la siguiente MARCHA hace homing.
- Selector LLENADO ON/OFF y botón AVANZAR SIN LLENAR (aviso A09).
- Entrada interrumpida → aviso A16 y VACIADO obligatorio (`TransferenciaDudosa`).
- Seguridad de salida FC4: se comprueba **al inicio de cada avance de palas**; M1 intenta despejar hasta 3 s (`T_Acumulacion_Max`); si no se libera → A12 y espera.
- Q8.4 solo retiene con botella en FC1 (corrige el bloqueo de la esclusa sin botella).
- A06 ("botella no sale, 3 aperturas") con FC1 directa (corrige el falso A06).
- Tiempos simplificados: de 14 a 9 en la pantalla 05 de ajustes.
- Funciones preparadas pero **desactivadas** por defecto: precarga de la 1ª botella (`Precarga_On = 0`) y palas en dos velocidades (`Pulsos_Aprox_M2 = 0`, `Vel_Aprox_M2 = 1`).

## Auditoría
- Última revisión de ChatGPT (07/11/2026 09:45, Issue #12 del repo anterior): **FAIL mantenido**. 3 HIGH y varios MEDIUM abiertos (`OPEN_QUESTIONS.md` §1). Etiquetas: `audit-fail`, `needs-sergio`.
- Como la máquina funciona bien, los hallazgos se revisan con Sergio uno a uno antes de tocar nada.

## Dosificado (LLENADORA-001, Issue #3)
- En pausa. V2.11 (dosis en ml, cierre por caudal) diseñada pero con FAIL de auditoría; no cargada. Próximo paso: Fase 0 de medida (`tests/FASE0_MEDIDA.md`).

## En curso
- **V2.10k** (Issue #1, prioritaria): quitar A06 y simplificar los tiempos de paso a palas. Paquete PLC en `changes/V2.10k/paquete/` (generado sobre la V2.10j). PLC + pantalla 10_Ajuste_Formato. **Importado y compilado el 13/12 12:34 con Generar_Todo.bat (PLC 0/0, HMI 0/0), proyecto guardado.** Pendiente: auditoría y carga en máquina por Sergio.

## Próxima acción
1. Sergio: pasar el repo a privado y dar acceso de escritura a Claude (app de GitHub).
2. Alinear la estructura con la de la flowpack cuando el portátil esté conectado.
3. Export actual del PLC con instantánea → nueva base de trabajo.
4. Revisar con Sergio los hallazgos abiertos de la auditoría (`OPEN_QUESTIONS.md`).
