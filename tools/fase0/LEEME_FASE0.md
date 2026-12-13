# Fase 0: registrador del final de cada llenado (Issue #10)

**Qué es:** un bloque que **solo lee** y apunta, en cada llenado y por cada grifo:
- los 12 últimos pulsos del caudalímetro antes de cerrar la válvula (en ms respecto al cierre, con la velocidad de la bomba y la presión en cada pulso);
- la presión al cerrar y la máxima después;
- los pulsos que llegan después de cerrar;
- cuándo cerró el otro grifo;
- los pulsos totales.

Del llenado apunta además: nº, formato, pulsos de dosis, 1 o 2 grifos, el valor de **J** y el ciclo máximo del PLC.

Guarda los **30 últimos llenados**. No cambia nada de la máquina: no escribe ninguna salida ni ningún dato que use el programa.

## 1. Cargarlo (una vez)
1. Copia del proyecto con la V2.10h que tienes en la máquina. TIA abierto y **desconectado** del PLC.
2. Mira en qué entrada está el sensor de presión (por ejemplo %IW64) y ejecuta en Windows PowerShell 5.1:
   ```powershell
   cd $HOME\Desktop\Fase0_Registro
   powershell -ExecutionPolicy Bypass -File .\Importar_Registro_Fase0.ps1 -DirPresion "%IW64"
   ```
   Cambia `%IW64` por tu dirección.
3. Si compila con 0 errores, guarda y **carga solo el software** en el PLC. El HMI no cambia.

## 2. Hacer las pruebas
- Rellena `FASE0_PESADAS.csv`: una fila por botella, con la condición (C1 a C5), el grifo, el peso neto y, en la columna **registro**, el nº de llenado.
  - El primer llenado después de cargar es el 1, el siguiente el 2, y así sucesivamente.
  - Cada llenado cuenta aunque descartes la botella. Con 2 grifos hay dos botellas con el mismo nº.
  - Si dudas del número, en TIA online `DB_Registro_Fase0.Num` es el del último llenado.
- **Cada 30 llenados como mucho**, exporta (punto 3); si no, se sobrescriben los más antiguos.
  - Orden recomendado: C1 + C2 (20 llenados) → exportar; C3 + C4 (20) → exportar; C5 (10) → exportar.

## 3. Exportar los datos (como con los valores de planta)
1. TIA **online**. En **DB_Registro_Fase0**: botón derecho → *Instantánea de los valores actuales* → *Aplicar instantánea como valores iniciales*.
2. Desconectar y compilar.
3. Ejecutar el script de exportación con `-Version 19`.
4. Abrir este chat en la app de escritorio y decir «ya está» junto con la hoja de pesadas. Yo extraigo los datos (`extraer_registro.py`) y hago el análisis.

## 4. Al acabar la Fase 0
Se quita el registrador volviendo a importar la versión que corresponda. No hace falta tocar nada más.
