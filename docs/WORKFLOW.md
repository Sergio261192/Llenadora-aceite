# Flujo operativo

GitHub es el canal persistente de coordinación.

## Para cada fallo o mejora
**Issue -> rama -> implementación Claude -> PR -> auditoría ChatGPT -> corrección -> prueba de campo -> merge/release**

## Información que debe acompañar un cambio
- qué comportamiento se esperaba;
- qué ocurrió realmente;
- versión probada;
- bloques/redes afectados si se conocen;
- modificación realizada;
- supuestos;
- riesgos;
- prueba propuesta.

## Evitar
- cambios directos sin trazabilidad;
- mezclar varios fallos independientes en un mismo cambio;
- asumir que compilar equivale a funcionar;
- considerar una auditoría lógica como sustituto de una prueba física;
- trasladar reglas específicas de una máquina a otras sin validarlas.
