# Protocolo de auditoría

## Separación de funciones
Claude implementa. ChatGPT audita. Sergio decide requisitos y valida la máquina.

## Resultado de auditoría
Cada cambio puede quedar como:
- PASS
- FAIL
- REQUIRES_FIELD_TEST
- BLOCKED_BY_REQUIREMENT

## Severidad
- CRITICAL: riesgo de seguridad, daño o comportamiento peligroso.
- HIGH: fallo funcional importante o regresión probable.
- MEDIUM: comportamiento incorrecto con impacto limitado.
- LOW: robustez, mantenibilidad o mejora menor.

## Auditoría mínima
1. Requisito que origina el cambio.
2. Diff/cambio realizado.
3. Condiciones de entrada y salida.
4. Estados y transiciones afectados.
5. Temporizaciones, flancos y resets.
6. Fallos de sensores/actuadores relevantes.
7. Arranque, parada, reset y recuperación.
8. Regresiones sobre comportamiento existente.
9. Interacción PLC/HMI cuando aplique.
10. Pruebas necesarias en máquina.

Un PASS de auditoría no equivale a validación física.
