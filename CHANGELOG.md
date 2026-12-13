# Changelog

## 2026-12-13 — V2.10k (Issue #1, rama fix/1-a06-tiempos-paso, pendiente de auditoría y carga)
- Aviso A06 suprimido (quedaba fijo con la máquina funcionando bien).
- Paso a palas: sin ventana de 2ª apertura al vuelo; palas avanza cuando Q8.5 lleva T_Avance_Palas cerrado. Ajustes por formato: T_Apertura_Tope, T_Avance_Palas, Pulsos_Anticipo_Entrada.
- Solo cambia la lógica de 20.Entrada_Botellas; ningún DB ni interfaz.
- Pendiente: nombres claros en la pantalla de formatos (necesita export de pantallas).

## 2026-12-13 — Repo propio
- Proyecto movido desde `TIA-PORTAL---AUTOMATION/projects/LLENADORA_ACEITE` (ramas `feature/12-entrada-palas` y `feature/10-llenadora-dosificado-ml`) a este repo.
- Añadidos `CLAUDE.md`, documentación de estado, decisiones, hitos, puntos abiertos, programa, E/S y `contexto/`.
- Sin cambios en el programa: V2.10j sigue siendo la versión de máquina.

## 2026-11-06 — V2.10j (en máquina)
Q8.4 solo con botella en FC1; A06 con FC1 directa; tiempos simplificados; FC4 comprobada al inicio de cada avance. Importado 20:59 sin errores.

## 2026-11-06 — V2.10i
Tiempo de ciclo de entrada y palas, PARO controlado, seguridad FC4 en avance, LLENADO OFF, A09/A16, datos de campo conservados.

## 2026-10-23 — V2.10h
Base de campo con esclusa de dos topes.
