# V2.10i generada sobre la base PROVISIONAL (export del 30/10, código del 12/10)

**No es el programa de máquina.** Sirve para auditar el KOP. Mañana se vuelve a generar con el export real del PLC + instantánea:

    python3 tools/v2_10i/aplicar_v2_10i.py <carpeta_export_real> <salida>

`aplicar_v2_10i.py` localiza cada red por su título y cada elemento por su operando. Si el export real no coincide en algo, se para con error en lugar de adivinar.

Contenido: UDT_Parametros, DB_Parametros, DB_Parametros_Copia, DB_Selectores (con los valores iniciales del export: **provisionales**), 01.Alarmas, 10.Marcha_Maquina, 20.Entrada_Botellas, 25.Palas, 30.Llenado, 40.Ajuste_Formatos, 50.Salidas, la tabla HMI Tags_LlenadoraV2 (5 variables nuevas, comentadas) e Importar_V2.10i.ps1.

Pendiente con la base real: los 3 campos en la pantalla de parámetros del KTP400 (hacen falta las pantallas, `Exportar_Llenadora.ps1` v2) el selector LLENADO ON/OFF y el botón AVANZAR SIN LLENAR en pantalla, y los textos de los avisos A09 (`Al_1_8`) y A16 (`Al_1_15`) en los avisos de bit del HMI.

`DB_Selectores` también se reinicializa al cargar: lleva los contadores (`CNT_Total`, `CNT_Parcial`, lote). Su XML conserva los valores de la instantánea; los contadores que se produzcan entre la instantánea y la carga se pierden.
