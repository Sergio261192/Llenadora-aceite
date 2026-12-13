# Peticiones de Sergio (orden cronológico)

Lo que Sergio ha pedido a lo largo del proyecto. Las citas entre comillas son textuales. Sirve para entender por qué el programa es como es. **Cada petición nueva se añade al final.**

## Septiembre–octubre 2026 — V2 y dosificado
- 13/09: problema de aire en la bomba → diagnóstico: falta antirretorno. Instalado el 24/10.
- V2: programar la llenadora de nuevo en KOP con el funcionamiento de su V1, **lo más sencillo posible**, alarmas y comentarios como la **flowpack**, parámetros protegidos, recetas nativas de WinCC, sin cambiar colores ni formas del HMI.
- Siempre entregar archivos listos (XML + PowerShell de Openness): "no voy a hacer nada a mano".
- 04/10: explica la esclusa: Q8.4 tope de cola, Q8.5 tope de paso, una botella entre los dos, FC1 en la esclusa.
- 22–23/10 (Issue #10): dosis en **ml**, caudal real, cierre que compense la presión; **la regulación de la bomba no se toca**. La dosis varía 3–4 ml con la presión (1,1–1,4 bar) y quiere libertad para mover el estrangulador. Hay señal analógica de presión: "representar cómo afecta y tenerlo en cuenta". Pide a Claude el registrador de la Fase 0.
- 30/10: el dosificado queda en pausa.

## 30/10/2026 — Tiempo de ciclo (Issue #12)
- Objetivos: reducir el tiempo de entrada (la botella espera en palas y hay espera tras el llenado), palas con aproximación en dos velocidades, sincronizar entrada con palas, 1ª botella durante el llenado si la mecánica lo permite.
- Decisiones: palas lento al acercarse y rápido el resto; no entra botella sin cerrar Q8.5; avanzar en cuanto hay botellas; `T_Inercia_M1` 500 ms ajustable; M1 arranca al cerrar los grifos; precarga aceptada.
- "Pasar a la implementación del diseño aceptado."

## 31/10/2026 — En campo
- PARO = parada controlada; alarma/emergencia al acto.
- "haciendo pruebas en campo, tengo un problema con la seguridad a la salida (fc4). Necesito que se active solamente con el avance de palas (no que actue con el llenado) y lo que tiene que hacer es que si detecta durante más de 3 segundos, primero tiene que comprobar activando M1 que no haya sido una casualidad que las botellas se hayan quedado ahí, en caso de dejar de detectar continuaría con el avance normal. Implementalo que voy a subirlo todos estos ajustes"
- "si ya lo tenemos todo, encargate de mandarme el comando vía powershel para cargar en pantalla y cpu con todos estos cambios"

## 05–06/11/2026 — Carga de V2.10i y V2.10j
- "necesito que las modificaciones que ibamos a implementar vuelvas a cargar todos los datos que hay actualmente (numero de botellas totales envasadas incluido)"
- "dame los comandos para introducir el powershell para cargarlo"
- Tras cargar: "he cargado el programa, pero no hace nada de lo que hemos comentado. No avanza la botella 3 en la entrada para que este preparada ya en el hueco como comentabamos. Además, me sale una alarma en continua de que "botella no sale de la entrada (3 aperturas)". Tampoco esta la la parada de palas por detección de fc4, y supongo que nada de lo que hemos trabajado en esta conversación. Porque???" (causa: se había importado sobre una base que no era la de la máquina; de ahí la regla del export real + instantánea).
- FC4: un avance dura menos de 3 s → comprobar FC4 **al inicio** de cada avance. "respecto al punto 3, totalmente de acuerdo, modificalo así. El resto ya lo probare"
- "donde se puede ajustar el tiempo de espera de paso de botellas, ahora mismo tarda mucho"
- "tenemos que optimizar todos estos tiempos de ajustes, porque muchos estan redundados y no tienen mucho sentido. Por otro lado, no me cuadra la alarma de fallo por 3 apertura que te he puesto antes, la maquina funciona correctamente"
- "me gusta lo que propones, hazme el nuevo programa con estas implicaciones y necesito que actulices los datos que hay actualmente cargados. Otro fallo que encuentro es que Q8.4 se cierra sin que haya botella detectando en fc1 (esto no puede ser porque no deja pasar botellas). Añadelo a la corrección"
- "pero necesitaras saber los valores que hay ahora mismo para cargar los mismos, no?"
- → V2.10j importada 06/11 20:59 sin errores.

## 13/12/2026 — Este repositorio
- "Crea un nuevo proyecto en Claude CODE que se encargue de la gestión de este proyecto. Dale todos los prompts y contexto resumido que te he enviado en esta conversación para llegar a la versión actual. Ya sabes que es importante seguir la estructura del proyecto flowpack y que el funcionamiento de hasta ahora mismo es ideal. Llama al proyecto Llenadora de aceite"
- Repo nuevo en GitHub. Estructura: la de la flowpack; si no está disponible, tomarla del portátil cuando esté conectado.

<<<<<<< HEAD
## 13/12/2026 — Issue #1 (V2.10k)
- "Code ya tiene una tarea. Tiene que trabajar en quitar la alarma continua en la pantalla sobre que hay un fallo por no paso de 2/3 botellas (no sé qué significa y la máquina sigue en marcha). También tiene que trabajar en la optimización de los parámetros a modificar para que el paso de botella a las palas sea más rápido y ajustable según formato. Ahora mismo es un lío y no me aclaro cómo ajustar tanto tiempo. Esto es prioritario de hacerlo ya"
- "Me parece bien la propuesta. Sobre el proyecto, tenemos que estar conectados en línea para cargar los últimos datos de botellas contadas. parámetros, etc"
=======
## 13/12/2026 — Issue #3 (dosificado autoajustado)
- "Otra tarea sería la optimización del programa de llenado para que se auto ajuste según el caudal que esté pasando por los grifos (revisa todas las ideas que plasmamos en esta conversación sobre este tema y pon la tarea al proyecto creado en code)"
- "En sensor de presión está en la única entrada analógica que tiene la CPU. El orden es bomba, sensor de presión, estrangulador, Caudalimetro y electroválvula/grifo. No hay válvula de retorno. El valor J lo puedes leer en línea. Tengo báscula para pesadas"
- "quiero que para este proyecto utilices la misma forma de generar proyectos que como lo hemos hecho para el proyecto de corbion, directamente abriendo el archivo.bat. Así para todos los proyectos"
>>>>>>> main
