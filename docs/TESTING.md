# Validación y límites

## Entorno probado

Bazzite 45, KDE Plasma/Wayland, kernel 7.3.5, glibc 2.44, NVIDIA RTX 3070 Ti, Logitech G29 USB `046d:c24f`.
La validación corresponde al 27 de noviembre de 2026. No constituye una prueba de otras distribuciones, GPU o volantes.

## Arreglo IOP

El productor genera una variante del donante fijado. En una regresión con sus funciones reales extraídas:

- La base conserva 2.000 alarmas canceladas después de 2.000 ciclos.
- La corrección conserva cero después de 40.000 ciclos.
- Se comprueban callbacks, rearmado, cancelación selectiva, timers ausentes/inactivos/duplicados, reentrada y claves de 64 bits.

Pasaron **17 pruebas focalizadas, sin omisiones**, del productor, selección CMake y comportamiento. También pasaron
**10 CTest nativos seleccionados**, de controles, USB/DFP, volante, memoria, pacing, contabilidad y VU.

La suite Python completa del checkout Linux **no está toda en verde**: 603 pruebas, 6 fallos, 19 errores y 98 omisiones.
Los fallos del sampler dependen de rutas Windows; los errores incluyen imports exclusivos de Windows. No se confunden
esos resultados con las pruebas focalizadas satisfactorias.

## Pruebas físicas cortas

Se compararon dos binarios Linux desde la misma base, con el mismo SDK y ajustes, usando copias privadas de las partidas.
Escenario elegido: Sunday Cup, Beginner Course, Mazda RX-7. El G29 mantuvo el FFB activado.

La primera prueba con SDL del sistema no producía fuerzas reales y se excluyó. Después se empleó la misma SDL local
corregida en base y candidato. El usuario confirmó dirección, todos los pedales y FFB real, y posteriormente informó
que el candidato corrió bien sin problemas. No detalló el número exacto de carreras del candidato ni un relato separado
de guardar/cargar. Ambas sesiones terminaron con `NormalClose`.

| Métrica emitida | Base Linux | Candidato Linux |
|---|---|---|
| Carreras informadas | Aproximadamente 3 | Número exacto no especificado |
| Intervalos periódicos completos | 516,018 s | 460,794 s |
| Media de VBlanks/s | 59,895 | 59,866 |
| IOP medio ponderado | 3,537 ms por muestra | 1,156 ms por muestra |
| Rango IOP de los intervalos | 0,509–6,176 ms | 0,613–2,298 ms |
| Último CoreGS wall | 16,67 ms/VBlank | 16,67 ms/VBlank |
| Último GPU busy | 4,94 ms/VBlank | 4,89 ms/VBlank |
| Contadores finales renderizados / omitidos | 30.978 / 25 | 27.576 / 20 |

Las sesiones mezclan arranque, menús, cargas y carreras, y sus duraciones difieren. La media IOP menor es una observación
descriptiva, no una mejora causal equivalente de un porcentaje determinado. VBlanks/s no es necesariamente FPS
presentado con frame skip activo. Los percentiles por intervalo tampoco permiten inventar un 1% low global.

El muestreo de memoria comenzó en fases distintas del arranque; no se usan sus pendientes para afirmar una mejora o
regresión de fugas. No se añadió un contador periódico de `g_alarms` al juego; el mapa acotado se comprueba en la regresión.

El usuario decidió no prolongar la comparación a 30 minutos/cinco carreras por variante. La base Linux no reprodujo la
caída hacia 20 FPS durante esta prueba corta. **El funcionamiento físico corto fue satisfactorio; la eliminación del
lag tras sesiones prolongadas no está certificada.**

## Automatización pública

La receta nueva de este repositorio se ejecutó también desde un workspace independiente, descargando fuentes públicas,
aplicando los parches y reconstruyendo SDL y juego desde la ISO propia. Pasaron la generación con sus pines, las 17 pruebas
IOP y las 6 pruebas de automatización. `package.py --g29` creó un perfil nuevo y `ejecutar.sh --check` verificó paquete,
ISO enlazada y dependencias del host. Un arranque nativo Wayland/CoreGS 2 con RTX 3070 Ti alcanzó 600 VBlanks y terminó
con código 0; sus mapas de proceso confirmaron la SDL privada. Ese arranque no añade una prueba física de carreras.

| Artefacto de esa ejecución local | SHA-256 |
|---|---|
| Juego recién recompilado | `ce5cbed7022f0fec6498ea2f6c2edfa1ebdbad0ab74e07d9845cf0551c814b4a` |
| SDL recién compilada | `4fee815972d0fc465bd74a8e6e6b8593784a88a757070b1b9e0056bfe7de16cd` |

`python3 -m unittest discover -s tests -v` comprueba casos que no requieren juego: detección de archivos/parches alterados,
reutilización de fuentes, inventario y enlaces del paquete extraído, detección de GT4 bajo Wine y exclusión de datos
personales en Git. La construcción completa se comprueba localmente con una ISO propia; no se sube a CI ningún dato
ni compilado del juego.

Los paquetes generados en otra ruta o con otro compilador pueden tener hashes distintos. El procedimiento conserva
pines de fuente y de datos generados, junto con recibos de su binario concreto. Las pruebas físicas anteriores no deben
atribuirse a cualquier binario recompilado por terceros como si todos hubieran sido conducidos y validados.

## Comparación prolongada opcional

Si se decide ampliarla, usar al menos cinco carreras y 30 minutos por variante, mismo circuito, auto, clima, rivales,
renderer, escala, salida y frame skip. Reiniciar el proceso entre variantes y mantener varias carreras dentro de cada una.
Conservar el FFB. F7 inicia un intervalo y F8 lo registra en esta base; la opción `performance_report` también activa
informes periódicos.

Registrar controles, fuerzas reales, menú y guardado/carga, tiempos IOP/CoreGS/GPU, cuadros omitidos y memoria cuando
estén disponibles. Si ninguna base reproduce el problema, el resultado para el lag original continúa siendo inconcluso.

## Launcher con preparación integrada (28 de noviembre de 2026)

El launcher nativo se reconstruyó desde el mismo port Linux, con un tercer parche que conecta su instalación de ISO
al preparador local. Se conservan la interfaz y los perfiles originales del launcher; no se añade un asistente separado.

- La compilación genérica del launcher pasó con Rust 1.92.0 y las dependencias GTK/WebKit en el contenedor de desarrollo.
- Pasaron cuatro pruebas Rust focalizadas del puente: protocolo, validación de rutas/programa, errores y cancelación.
- Pasaron 22 pruebas Python de automatización, preparación, caché, cancelación, persistencia y compatibilidad de argumentos.
- El paquete AppImage montó y abrió la interfaz en Bazzite/Wayland. Su comprobación `--check` verificó recursos,
  persistencia y dependencias del host.
- El empaquetado prueba el preparador incluido con los argumentos que utiliza el launcher, antes de generar el AppImage.
- La prueba con ISO real completó las 719 tareas de compilación. Detectó una diferencia en el recibo de la licencia SDL
  (contiene SHA-256, sin tamaño); se corrigió el ensamblado y se añadió la regresión con ese formato y una licencia alterada.
- Se recuperó ese intento sin recompilar, verificando de nuevo las fuentes, la ISO y los doce archivos del runtime.
  Después el launcher completó CoreGS 2 con código 0 y abrió el juego con Play; la sesión terminó con NormalClose.
  Los mapas de proceso confirmaron la SDL privada del juego y su registro detectó el G29 con fuerzas constantes,
  muelle, amortiguación y fricción disponibles. Estos registros no sustituyen la percepción física de las fuerzas.
- La comprobación gráfica también usa ahora la carpeta de bibliotecas privada. Pasó la prueba Rust del orden de
  búsqueda de bibliotecas, que se reutiliza tanto para esa comprobación como para las sesiones normales.

La suite Rust completa de `gt4l-core` no se declara toda correcta: pasaron 294 de 296 pruebas. Los dos fallos pertenecen
a supuestos Windows ya presentes (ruta `C:/Program Files` y protección de tokens por DPAPI), fuera del parche Tunning.
La función RetroAchievements que requiere esa protección no queda validada para Linux por esta receta.

La comprobación física anterior de carreras/FFB sigue teniendo los límites descritos arriba. Abrir la interfaz o
comprobar la ISO por sí solo no certifica que se haya construido el programa, que funcionen las fuerzas bajo carga
ni que se haya eliminado el lag tras sesiones largas. La instalación integrada requiere completar el programa y la
comprobación CoreGS antes de habilitar Play.

## Cambio en H experimental: primera etapa

La rama de desarrollo integra asignación de 1–6/R en Wheel y selección directa mediante tres puntos AOT en las
unidades privadas. El pedal de embrague todavía no interviene; se conserva el automático del juego.

- Pasaron 17 pruebas Rust de configuración Wheel, 14 de integración del launcher y 5 del preparador/capacidades.
- Pasaron 23 pruebas Python de la receta y 5 del generador de unidades directas.
- Pasaron `native_hshifter` y `native_wheel` en el SDK. La fixture actual del controlador comprueba 2.949 condiciones.
- La derivación conserva el inventario original `83387682…` y cambia únicamente las tres inserciones declaradas.
  La configuración CMake comprobó las unidades derivadas y la activación del controlador; el juego completó sus
  706 tareas de construcción en un directorio separado.
- El launcher de prueba abrió con un perfil independiente y conservó las siete asignaciones capturadas del G29.

La primera prueba real descubrió un error en la condición de transmisión: el tipo 6 no representa todas las cajas MT.
La tabla del ELF original selecciona el algoritmo manual retardado con el tipo 1 y el automático clásico con el tipo 2.
Se corrigió la condición para los tipos manuales comprobados 0/1/6 y se añadió una regresión para MT normal,
manteniendo bloqueado el tipo 2. En la siguiente carrera, el registro del candidato corregido mostró cambios reales
de quinta a tercera y de tercera a primera en la transmisión del jugador, además de posiciones neutrales estables.
El coche utilizado tiene cinco marchas. El usuario confirmó que los cambios directos funcionan perfectamente,
pero detectó que la palanca también imponía su marcha antes de la salida y después de la llegada.

Se corrigieron ambos puntos de intervención para respetar los bloqueos originales: el halfword de inhibición
`Automobile + 0x5BE`, el byte de retención de salida `Automobile + 0x5C0` y el flag de fin de carrera `RaceBase + 0xD80`.
El código original mantiene la retención hasta liberar cada coche y limpia el flag de fin al inicializar la carrera.
Las regresiones comprueban toda la RAM sin cambios, el argumento original de 64 bits del escritor, posiciones de avance,
neutral y reversa, el byte alto del halfword y la recuperación tras dos muestras nuevas. También cubren un bloqueo que
aparece entre ambos puntos de intervención dentro del mismo frame.

La primera prueba de esos tres bloqueos reveló otra fase: la pantalla «presiona el acelerador» todavía permitía cambiar.
Una lectura del estado real mostró `Automobile + 0x56B = 1`, con las otras inhibiciones en cero. El selector original
solo utiliza la caja configurada si `+0x56A != 1` y `+0x56B == 0`; se aplica ahora ese mismo contrato. La ruta original
de la primera línea de control libera el estado 1, mientras la detección de meta escribe el estado 5 antes de `raceEnd`.
Las regresiones nuevas cubren el modo especial 1 y los estados 1–8 del conductor con las otras inhibiciones en cero.
El usuario confirmó que la segunda corrección funciona excelente. Después informó que las repeticiones de carreras
con H toman otra trayectoria o chocan, por lo que esa aceptación no certifica todavía la fidelidad del replay.

### Registro de las marchas H en repeticiones

La primera etapa aplicaba marcha y embrague fuera del paquete de controles que GT4 graba; además suprimía las paletas
secuenciales. La reproducción volvía a simular la carrera sin las órdenes directas. Se añaden dos puntos en
`RaceInput::getAutomobileControl`: uno antes del grabador nativo y otro antes de entregar el paquete al consumidor.
La intención estable se conserva por paquete tanto en conducción como en reproducción, con identificación y versión.
Una repetición marcada puede reproducirse con H apagado y sin volante; una repetición original sin marcador conserva
el control original. Los bloqueos de salida y meta siguen activos.

- Pasaron 24 pruebas Python de la receta y 6 del generador de unidades.
- Pasaron `native_hshifter` y `native_wheel`; el controlador comprueba 3.569 condiciones, incluidas reproducción con H
  apagado, metadatos inválidos, nueva instancia del coche, reinicio y autoridad exclusiva de la muestra live preparada.
- La fixture compilada para Spec II pasó 32 comprobaciones: permanece inactiva incluso ante un paquete con marcador H.
- La derivación verifica cinco inserciones en cuatro unidades y conserva íntegro el inventario original fijado.
- Una comprobación privada ejecutó el compresor y descompresor originales, enlazados desde las unidades verificadas,
  sobre 397 cuadros de prefijos de cuatro/seis bytes, marchas, neutral, reversa y ausencia de orden. Pasaron 2.396
  comprobaciones; el flujo comprimido de esa secuencia ocupó 95 bytes.
- La misma comprobación integró el módulo H real con ese codec y un productor que borra el paquete cada cuadro.
  Reprodujo otros 397 cuadros con H apagado y sin foco en el volante: coincidieron marcha, estado/acoplamiento del
  embrague y argumento del escritor. Ese flujo ocupó 152 bytes. Se corrigió la conservación de la cola inactiva porque
  el codec mantiene esos bytes al decodificar y los usa como base de sus diferencias.

Estas pruebas no ejecutan la dinámica completa del coche ni certifican por sí solas su trayectoria. Después de probar
el candidato, el usuario confirmó «Funciono todo perfectamente» y pidió continuar con el embrague. Esa aceptación
corresponde al binario H con registro de repeticiones, no al candidato de embrague manual posterior. Las repeticiones
H anteriores carecen de la información perdida; no pueden repararse a partir de esos datos. Los fantasmas usan
un grabador distinto y quedan fuera de esta validación.

## Embrague manual experimental: candidato privado

La rama `feature/manual-clutch` añade un interruptor independiente en Wheel, desactivado por defecto. El candidato
privado lo activa por petición del usuario y conserva sus asignaciones de G29, la SDL corregida y el perfil de prueba.
El binario H anterior permanece respaldado. El release público v0.1.0 y la instalación de Steam no se modificaron.

El modelo aplica un par de fricción limitado con las inercias de motor y eje, la relación de marcha firmada y la carga
de los neumáticos. Requiere al menos 204/255 de recorrido calibrado para cambiar de marcha o salir de neutral.
Mantiene las restricciones originales de salida y meta. La primera geometría aceptada es de cuatro ruedas, dos por
eje, configuración interna 0, modelo de motor 0 y disposición FR/FF. Consulta [CLUTCH](CLUTCH.md) para los límites.

- Pasaron `native_hshifter` y `native_wheel` en el SDK; el controlador comprueba 597.191 condiciones, incluidas
  las de física, entrada, cambios, neutral, bloqueos, reproducción y exclusión de configuraciones no soportadas.
- Pasaron 25 pruebas Python de la receta y 7 del generador AOT. Los cinco parches se aplicaron en limpio sobre
  la revisión fijada y se compararon los archivos de la etapa manual con las fuentes del candidato.
- Pasaron 20 pruebas Rust de configuración Wheel, 15 de integración del launcher y 5 de capacidades del runtime.
  No se afirma que la suite Rust completa esté libre de los dos fallos Windows descritos anteriormente.
- JavaScriptCore verificó la sintaxis de los tres archivos JS modificados. Pasaron 277 comprobaciones de modelo
  y navegación en cada idioma, en-US y pt-BR; coincidieron las 959 claves de traducción y sus placeholders.
  Esto no sustituye una comprobación visual completa de WebKit.
- El juego y el launcher se compilaron. La derivación comprueba siete inserciones en cinco unidades y recupera
  exactamente las unidades base al retirarlas. El inventario base sigue siendo `83387682…`.
- La fixture para Spec II pasó 35 comprobaciones: el mod permanece inactivo para ese segundo objetivo.
- El codec original pasó 4.394 comprobaciones sobre 730 cuadros, los 256 valores del pedal y transiciones entre
  paquetes originales, H versión 1 y embrague versión 2. La secuencia comprimida ocupó 2.763 bytes.
- El módulo completo y el codec original reprodujeron 397 cuadros por modo con H y embrague desactivados en los
  ajustes de reproducción. Coincidieron marcha, estado/acoplamiento, argumento del escritor, bits del par de fricción
  y decisión/bits del punto de RPM. Los flujos ocuparon 152 bytes (versión 1) y 1.239 bytes (versión 2).

Estas comprobaciones no ejecutan una carrera física completa. Después de probar el candidato, el usuario confirmó
que el pedal funciona perfectamente. Señaló que el indicador de marcha permanecía tenue durante la conducción.
La trayectoria de una repetición nueva con ese candidato no se confirmó por separado. Tampoco se certifican
calado/rearranque, desgaste, temperatura, coches de tracción integral ni fantasmas. El ralentí y el indicador de RPM
conservan límites del motor original.

### Indicador de marcha con embrague manual

El HUD consulta si el embrague tiene estado interno 1. El modo manual mantiene el estado 2 para calcular fricción
con ambas inercias, incluso con el pedal liberado; el renderer interpreta el booleano falso como opacidad al 50 %.
Se añade un punto de presentación en `0x0039E174`, después del getter original y antes de entregar su resultado al HUD.
Solo presenta el estado engranado para una marcha manual ya aplicada, pedal cuantizado 0 y propietario vigente.
Neutral y pedal pisado conservan el resultado original. La consulta no escribe RAM ni modifica el estado del
controlador; los otros consumidores del getter y la física permanecen iguales.

La derivación actual añade ocho inserciones en seis unidades. El usuario confirmó que el indicador funciona bien.

- El juego recompiló y pasaron `native_hshifter` y `native_wheel`; la fixture del controlador pasó 598.195 condiciones.
  Incluye los 255 valores no nulos del pedal, reversa frente a neutral, guardas, cambios de propietario/motor y consultas
  repetidas sin alterar RAM ni selección interna. Spec II pasó 36 comprobaciones de inactividad.
- Pasaron las 25 pruebas Python de la receta y las 8 del generador. Los seis parches fijados se aplicaron en limpio
  y coincidieron con las fuentes del candidato.
- El codec original mantuvo sus 4.394 comprobaciones sobre 730 cuadros. Los otros dos recorridos de 397 cuadros,
  con H y embrague apagados durante la reproducción, conservaron también el resultado del observador HUD,
  además de marcha, embrague, escritor, fricción y RPM. No cambió el tamaño de esos flujos comprimidos.

### Respuesta después de cambiar con embrague manual

La medición privada del RX-7 encontró dos intervalos de aproximadamente 0,51 y 0,58 segundos con pedal de embrague
liberado, acelerador solicitado/final al 100 % y más de 40 rad/s de diferencia entre motor y transmisión.
El limitador estaba apagado. La capacidad anterior seguía el par instantáneo y dejaba poco margen para sincronizar
las inercias al volver a acelerar. El usuario identificó el problema en **Manual clutch**; H con embrague automático
conserva su comportamiento anterior.

La política nueva establece un piso de capacidad igual a dos veces el pico de la curva de par del coche,
sin sustituir el solver de fricción. La curva observada del RX-7 tiene 15 puntos y un pico base de aproximadamente
291,44 en las unidades de par del juego. El margen de dos es una calibración del mod, no un dato del fabricante.
La validación comprueba conteo, punteros, rangos, valores finitos y orden de RPM. Los datos inválidos conservan
la capacidad anterior.

Las grabaciones nuevas usan metadatos manuales versión 3. Las versiones 1 y 2 siguen interpretándose con sus
políticas originales, incluso con los ajustes live apagados. El usuario confirmó que desapareció la demora y que
el embrague sigue siendo gradual. Después confirmó que la repetición de una carrera nueva reproduce bien la conducción.
Esta aceptación corresponde al candidato privado V3 con G29 en Bazzite y el RX-7 de la prueba; no valida todas
las geometrías, coches o modalidades de GT4 ni amplía el soporte de fantasmas.

La captura corta del candidato nuevo registró cinco cambios entre segunda y tercera y 2.939 muestras.
En las 2.289 muestras con embrague totalmente liberado, acelerador solicitado/final superior al 80 %, limitador
apagado y control del jugador, no se observó la diferencia superior a 40 rad/s de la captura anterior.
Las capturas pertenecen a conducciones distintas: este resultado respalda la prueba funcional, sin establecer
un tiempo universal de sincronización para todos los coches o cambios.

- El juego recompiló y pasaron `native_hshifter` y `native_wheel`; el controlador pasó 598.979 comprobaciones.
  Los casos nuevos distinguen el par exacto de V2 y V3, mantienen el piso al cambiar el par instantáneo y comprueban
  el fallback exacto con curva inválida. Spec II conserva sus 36 comprobaciones de inactividad.
- Las versiones de metadatos desconocidas se rechazan. No se añade ningún punto AOT: siguen siendo ocho inserciones
  en seis unidades, con el inventario original intacto.
- Pasaron las 26 pruebas Python de la receta y las 8 del generador. Los siete parches fijados se aplicaron en limpio
  y coincidieron con las fuentes compiladas.
- El codec original pasó 5.930 comprobaciones sobre 986 cuadros, incluyendo los 256 valores de pedal tanto en V2
  como en V3 y transiciones entre versiones. El flujo comprimido de esa secuencia ocupó 5.388 bytes.
  Los recorridos de módulo real y codec mantuvieron 397 cuadros por modo con ajustes live apagados: V1 ocupó 152 bytes
  y V3 1.239 bytes, con coincidencia de marcha, embrague, escritor, fricción, RPM e indicador HUD.


### Celica ST165, licencia B-11: tipo 4WD 3

El registro y la RAM de la sesión del usuario confirmaron MT, control disponible y rechazo del drivetrain.
El Celica usa tipo 3, diferente del tipo 5 del R34. El nuevo predictor conserva la integración nativa de
media y diferencia de ambos ejes. No se añaden inserciones AOT ni cambia el formato de partida.

- Comparación privada con las funciones originales: 41.630 casos y 374.670 comprobaciones sin fallos;
  velocidades y pares de ejes, motor y velocidad acoplada idénticos bit a bit. Incluye 11.880 proyecciones
  de parada de la media y 4.860 cortes de cruce de la diferencia.
- Pasaron `native_hshifter` (675.811 comprobaciones) y `native_wheel`. La matriz comprueba pedal, límites
  de deslizamiento, reversa, estado inválido, licencia y reproducción con ajustes desactivados.
- La allowlist conserva FR/FF V2/V3 y R34 V4; el tipo 3 requiere V5. Las versiones anteriores del Celica
  siguen sin intervenir, pues el ejecutable anterior había rechazado sus órdenes.
- El codec original conservó 9.002 comprobaciones sobre 1.498 cuadros, incluidos los 256 valores del pedal
  de V2 a V5. Los recorridos completos de módulo y codec pasaron 397 cuadros cada uno en V1, V3, V4 y V5,
  conservando marcha, pedal, escritor, par de fricción, RPM y HUD con las opciones apagadas al reproducir.
- El usuario confirmó «Funciono todo» tras las pruebas solicitadas de B-11 y su repetición nueva.
  Después informó otro coche sin cambios en B-12; su transmisión sigue pendiente de identificar.


### Peugeot 205 Turbo 16, licencia B-12: tipo 4WD 4

La lectura en pista confirmó MT, control del jugador y tipo 4 con transferencia central no implementada.
El predictor separado conserva su ley nativa; los cuatro headers de física anteriores permanecen idénticos.
No cambia el formato de partida ni añade inserciones AOT.

- Comparación privada con las funciones originales: 81.708 casos, 735.372 comprobaciones sin fallos;
  velocidades y pares de ejes, motor, velocidad de transmisión y bloqueo idénticos bit a bit. Incluye
  los vecinos del umbral, transferencia cero, límite fijo, ganancia unitaria, reversa, cargas y parada.
- Pasaron `native_hshifter` (696.820 comprobaciones), `native_wheel` y las 36 comprobaciones de inactividad
  de Spec II. Los casos nuevos comprueban los límites de pedal/deslizamiento y rechazo sin escrituras parciales.
- Tipo 4 exige V6. La matriz V2–V6 conserva FR/FF V2/V3, R34 V4 y Celica V5; los antiguos paquetes del Peugeot
  siguen inactivos. El caso de versión desconocida usa ahora 255, sin confundirla con V5 ya admitida.
- El codec original pasó 10.538 comprobaciones sobre 1.754 cuadros. Los recorridos completos pasaron 397 cuadros
  cada uno en V1, V3, V4, V5 y V6, conservando marcha, embrague, escritor, fricción, RPM y HUD con ajustes apagados.
- El usuario confirmó «Funciona todo bien» tras las pruebas solicitadas de B-12 y su repetición nueva.
  Esto no certifica las familias 4WD restantes.

### Primera interfaz online del launcher

El parche 0014 cambia únicamente interfaz, recursos y notas del launcher; las fuentes del juego y del generador AOT
son idénticas al candidato Peugeot aceptado. No se recompila ni se sustituye su programa de juego.

- WebKit: 72 comprobaciones por idioma en en-US y pt-BR, con capturas de portada, salas, Ranked, Rankings y diálogo
  de sala a 1280×720 y 960×600. Comprueban cambio de modo, retorno, persistencia, límite de seis, perfiles y puntos
  provisionales, almacenamiento fallido/recuperado, texto editable y ausencia de arranque offline desde Online.
- Regresión de portada: 51/51 comprobaciones en inglés y 58/58 en portugués; conserva selección de versión,
  instalación, noticias, créditos y navegación. Los modelos JS existentes conservan 277 comprobaciones por idioma.
- Las 1.031 claves de idioma y sus marcadores coinciden. Pasaron los seis contratos Rust de comandos, eventos y permisos,
  las 29 pruebas Python de la receta y la compilación Release del launcher.
- Los catorce parches fijados se aplicaron en limpio y reprodujeron ese árbol. En aquella primera interfaz, publicar
  sala y buscar carrera permanecían desactivados; no demostraba conectividad ni carreras entre equipos.

### Online mundial: directorio, cola y clasificación

La revisión de la misma interfaz separa el límite de seis participantes por sala/carrera del alcance mundial.
El directorio y la clasificación admiten múltiples páginas; el ranking no representa seis puestos de una sola carrera.

- WebKit: 107 comprobaciones por idioma, en en-US y pt-BR. Incluyen nueve salas independientes, clasificación de
  más de veinte pilotos, búsqueda por nombre y paginación, crear/entrar/invitar mediante un adaptador de prueba,
  rechazo de salas llenas/privadas/en carrera y capacidad máxima de seis por sala.
- La cola conserva perfil y estado al cambiar de sección o volver a Home. Solo acepta una partida válida del servicio;
  no expira ni inventa rivales por tiempo transcurrido. Se prueban cancelación, respuestas tardías, reconexión fuera
  de Online y rechazo de siete participantes. En producción espera al servicio, todavía ausente.
- Las regresiones asíncronas comprueban doble envío, respuesta que llega tras abrir otro diálogo y recuperación de
  Join tras una operación fallida y un cambio de página. Una sala activa ofrece invitar/salir, no crear otra mediante Edit.
- Capturas de portada, directorio, perfil, espera Ranked, clasificación y diálogo de sala a 1280×720 y 960×600;
  regresión de portada: 51/51 en inglés y 58/58 en portugués. Pasan 277 comprobaciones de modelos JS por idioma,
  con 1.085 claves de traducción y marcadores coincidentes.
- Pasan los seis contratos Rust y las 29 pruebas Python. Los catorce parches reproducen exactamente el árbol probado.
  Las fuentes del juego y del generador AOT siguen idénticas al Peugeot aceptado; no se recompila el juego.

Esto valida la interfaz y su contrato con datos de prueba, no carreras entre equipos ni una infraestructura mundial.
La [documentación Online](ONLINE.md) describe el servicio y la integración del juego todavía pendientes.
