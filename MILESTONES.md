# Hitos y versiones

| Versión | Fecha | Qué | Estado |
|---|---|---|---|
| V1 | antes de 09/2026 | Programa original de Sergio | Referencia de funcionamiento |
| — | 13/09/2026 | Diagnóstico de entrada de aire en la bomba (falta antirretorno) | Antirretorno instalado (24/10) |
| V2 | 09–10/2026 | Reescritura en KOP con estructura por FB (05…50), alarmas como la flowpack, DB_Parametros con copia protegida, recetas WinCC | En campo |
| V2.10h | 23/10/2026 | Esclusa con dos topes, homing, VACIADO, alarmas A01–A15 | En campo (base de V2.10i) |
| V2.11 | 10/2026 | Dosificado en ml + cierre por caudal (Issue #10 / PR #11) | **En pausa**, FAIL de auditoría, no cargado |
| V2.10i | 30/10–06/11/2026 | Tiempo de ciclo: inicio con FC1, LiberarM1, Llenadas, PARO controlado, FC4 en avance, LLENADO OFF, A09/A16, precarga y dos velocidades (desactivadas) | Importado 06/11 |
| V2.10j | 06/11/2026 | Q8.4 solo con botella en FC1, A06 con FC1 directa, tiempos simplificados, FC4 al inicio del avance | **En máquina. Ideal (13/12)** |
| — | 13/12/2026 | Repo propio para Claude Code | Este repo |

Próximos hitos (sin fecha, a decidir por Sergio):
- Alinear estructura con la flowpack.
- Revisar hallazgos abiertos de auditoría.
- Probar precarga y palas a dos velocidades.
- Fase 0 del dosificado y retomar V2.11.
