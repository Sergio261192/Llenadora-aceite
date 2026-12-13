# Resumen del trabajo hasta V2.10j

## Cómo se ha trabajado
- Claude genera los bloques KOP como XML SimaticML con Python (`tools/v2_10i/`), a partir del **export real del proyecto de Sergio**, localizando cada red por su título. Si algo no coincide, el generador se para.
- Sergio importa con un script de TIA Openness (copia de seguridad + importación + compilación) y carga con "Software (solo cambios)".
- Claude lee el log de importación y corrige. Errores típicos resueltos: orden de Parts/Access/Powerrail, ET de TON sin `OpenCon`, UDT incoherente, tag HMI inexistente (compilar PLC antes), patrón de IOField Bool, export online no permitido.
- ChatGPT audita cada diseño y cada implementación en GitHub.

## Lección importante (05/11)
La primera carga de V2.10i "no hacía nada de lo comentado": el paquete se había generado sobre una base provisional (export del 30/10 con código del 12/10) que no era la de la máquina. Desde entonces: **export real + instantánea de valores antes de generar** y tabla de valores instantánea frente a entrega.

## Estado al 13/12/2026
- V2.10j en máquina. Sergio: funcionamiento ideal.
- Auditoría de V2.10j: FAIL con hallazgos abiertos (ver `AUDITORIAS_CHATGPT.md`), no comunicados a tiempo a Sergio.
- Dosificado V2.11: en pausa.
