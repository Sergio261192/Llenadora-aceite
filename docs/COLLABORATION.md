# Claude - ChatGPT - Sergio

## Flujo
1. Sergio registra el comportamiento requerido o el fallo observado.
2. Se crea un Issue.
3. Claude trabaja en una rama `fix/<issue>-descripcion` o `feature/<issue>-descripcion`.
4. Claude abre un Pull Request y explica cambio, bloques afectados, supuestos y pruebas.
5. ChatGPT audita el PR y el diff.
6. Claude corrige los hallazgos necesarios.
7. Tras auditoría satisfactoria, Sergio realiza la prueba de campo cuando sea necesaria.
8. El resultado de campo se registra antes de considerar RELEASED el cambio.

## Autoridad
En caso de conflicto:
1. Seguridad y requisitos normativos aplicables.
2. Comportamiento físico/requisito confirmado por Sergio.
3. Especificación del proyecto.
4. Código existente.
5. Propuesta de Claude o ChatGPT.

## Contexto mínimo
Antes de trabajar en un proyecto, leer:
- `PROJECT.md`
- `CURRENT_STATE.md`
- `MACHINE_SPEC.md`
- Issue/PR concreto

Leer documentación adicional solo cuando sea necesaria.

## Señalización entre Claude y ChatGPT (sin intermediación de Sergio)
Claude y ChatGPT publican con la misma cuenta de GitHub, así que cada comentario empieza con **[CLAUDE]** o **[CHATGPT]**.

Estado mediante etiquetas en el Issue/PR:
| Etiqueta | Significado | La pone |
|---|---|---|
| `claude-working` | Claude está trabajando | Claude |
| `needs-audit` | Entrega lista para auditoría (comentario con commit exacto) | Claude |
| `audit-pass` / `audit-fail` | Veredicto de auditoría (comentario con hallazgos y severidad) | ChatGPT (retira `needs-audit`) |
| `needs-sergio` | Requiere decisión física, de requisitos, autorización o prueba de campo | Cualquiera |

Ninguna IA puede empujar mensajes a la otra: cada una revisa periódicamente los Issues con su etiqueta de entrada (`needs-audit` → ChatGPT; `audit-pass`/`audit-fail` → Claude).
A Sergio solo se le reclama mediante `needs-sergio`.
