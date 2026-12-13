# Proyecto — Llenadora de aceite

## Identificación
- Cliente / máquina: **SORLIQ — llenadora de aceite** de botellas, 2 grifos. Prototipo **SRTCH-2501**.
- TIA Portal: **V19**. CPU: **S7-1200 1214C**. HMI: **KTP400 Basic** (WinCC Basic).
- Proyecto TIA en el PC de Sergio: el último importado es `Llenadora_06_11_2026` (paquetes en `C:\Users\Rojo_2\Desktop\Export_Llenadora\`).
- Responsable y autoridad sobre requisitos: Sergio Soria.
- Auditor independiente: ChatGPT (comentarios [CHATGPT] en GitHub).

## Alcance
Programa **V2** en KOP generado por Claude a partir del funcionamiento de la V1 de Sergio, más el bloque propio de Sergio **`Dosificado_FB`** (SCL, regulación de la bomba y cierre de grifos).

Líneas de trabajo:
| Línea | Origen | Estado |
|---|---|---|
| LLENADORA-002 — Entrada de botellas y palas (tiempo de ciclo) | Issue #12 / PR #13 del repo anterior | **V2.10j en máquina**, funcionamiento ideal según Sergio (13/12/2026). Auditoría: FAIL con hallazgos abiertos (`OPEN_QUESTIONS.md`) |
| LLENADORA-001 — Dosificado en ml y cierre con caudal real | Issue #10 / PR #11 | En pausa desde el 30/10/2026. Siguiente paso: Fase 0 de medida |

## Versión de referencia
- **V2.10j** (06/11/2026). Paquete: `changes/V2.10i/base_real_2026-11-06/`. Log de compilación: `evidence/ENTRADA_PALAS/import_2026-11-06_V2.10j/`.
- `Dosificado_FB`: sin cambios respecto al original de Sergio (`evidence/DOSIFICADO/Dosificado_FB_original.scl`).

## Particularidades
- `CycleTime` de `Dosificado_FB` es una entrada fija (0,2). Los filtros y rampas de la bomba están ajustados con ese valor y **no se cambian** (requisito de Sergio).
- Los parámetros de la máquina están en `DB_Parametros` (remanente) con copia protegida en `DB_Parametros_Copia` (`60.Proteger_Parametros`: con la máquina en marcha no se pueden cambiar desde el panel).
- Formatos (recetas) en `DB_Formatos`: 15 formatos en campo. Nunca se incluye en un paquete de importación.
