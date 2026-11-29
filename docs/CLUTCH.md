# Embrague manual experimental

Tuning 0.2 añade un embrague de fricción progresivo para el cambio en H de GT4 NTSC-U v2.00.
Se configura en **Wheel**, usa la calibración existente de **Clutch** y permanece desactivado por defecto.
Está incluido en el release 1.3.0-T0.2. El usuario confirmó que el pedal funciona perfectamente en la prueba
privada de Bazzite. También confirmó que la capacidad corregida elimina la demora al volver a acelerar, conserva
el acople gradual y reproduce correctamente una carrera nueva. Esta aceptación corresponde al candidato privado
probado con su G29 y RX-7; no certifica todos los coches o modos de GT4.

## Activación y uso

1. Usar juntos el launcher y el runtime nuevos. El runtime actual declara `manual-clutch-v1`,
   `manual-clutch-replay-v3` y las capacidades H.
2. En **Wheel**, asignar un eje analógico a **Clutch**. Comprobar recorrido completo, inversión, zona muerta y saturación.
   El G29 probado utiliza `axis:1` invertido; otros dispositivos pueden tener otra asignación.
3. Configurar y activar **H-pattern shifting · Experimental**, como explica [H_SHIFTER](H_SHIFTER.md).
4. Activar **Manual clutch** y abrir el juego con **Play**. Los cambios de configuración se aplican en el siguiente arranque.
5. Seleccionar transmisión **Manual** dentro de GT4. Para la primera prueba, usar el Mazda RX-7 de tracción trasera
   en Sunday Cup, Beginner Course, el mismo escenario de las comprobaciones anteriores.

Pisar el pedal abre el embrague; soltarlo aumenta progresivamente la capacidad de transmitir par. El modelo contempla
el deslizamiento entre motor y eje motriz, y aplica el mismo par con efectos opuestos sobre ambas inercias. No se limita
a bloquear o permitir el cambio ni a unir las RPM instantáneamente al soltar el último tramo del pedal.

Cambiar a otra marcha o salir de neutral exige al menos **204/255, aproximadamente 80 % del recorrido calibrado**.
Una orden sin suficiente pedal conserva la marcha aceptada. La misma marcha puede mantenerse al soltar el pedal.
Neutral siempre abre el embrague, incluso con el pedal suelto. Como GT4 no tiene un índice propio para neutral, el HUD
puede conservar la marcha atenuada. La reversa conserva la restricción de velocidad del modo H.

Con una marcha aceptada y el pedal completamente suelto, el HUD muestra el número con su opacidad normal.
Neutral y el pedal pisado conservan la indicación atenuada. Esta presentación no cambia el estado físico de fricción
del embrague ni las RPM del motor.

El embrague no sustituye los bloqueos de GT4 antes de la salida ni después de la meta. Tampoco exige añadir
un canal de embrague al Driving Force Pro virtual: este mod lee directamente el eje calibrado del dispositivo SDL.
Desactivar el modo manual devuelve H al embrague automático anterior; desactivar H también desactiva el modo manual.
El launcher rechaza un embrague manual sin eje analógico válido.

## Alcance y límites

La implementación FR/FF admite modelo de motor 0 y configuración de ruedas 0: cuatro ruedas, dos por eje.
El parche 0011 añade el sistema 4WD de tipo interno 5 medido en el Skyline GT-R R34: eje primario trasero,
acoplamiento central dependiente de velocidades, variante interna 0 y límite central 0. Comprueba además ambos
ejes activos, inercias válidas y la geometría original. Otras disposiciones 4WD o preparaciones con un diferencial
central distinto conservan el control original; este soporte no certifica todos los coches 4WD.
El parche 0012 añade el tipo interno 3 medido en el Celica GT-FOUR ST165 de la licencia B-11.
Su transmisión acopla el motor a la media de ambos ejes e integra por separado la diferencia entre ellos;
conserva los límites originales de parada y amortiguación. Usa el coeficiente de inercia diferencial nativo,
no una aproximación del sistema del R34. Requiere modelo y configuración de ruedas 0, variante 0,
ambos ejes activos y parámetros finitos válidos.
El parche 0013 añade el tipo interno 4 medido en el Peugeot 205 Turbo 16 de B-12: eje primario trasero,
transferencia central proporcional al par al impulsar y límite fijo en retención. Conserva la prioridad
original del control de desacople y del bloqueo central, incluido el caso de par cero. Requiere modelo y
configuración 0, variante 0, eje primario trasero, ambos ejes activos y parámetros válidos. No certifica
las familias 4WD restantes.
El parche 0010 identifica también las entradas de Arcade Time Trial y licencias, además de GT Mode y Arcade Single Race.

El predictor 4WD considera velocidades, cargas e inercias de ambos ejes, la reducción del acoplamiento al girar,
la apertura del centro al retener y los bloqueos y límites originales. Calcula un par de embrague acotado por el
pedal y lo entrega a GT4: el juego conserva la distribución de fuerza y la integración de ambos ejes.
No se suman las inercias indiscriminadamente ni se impone un reparto fijo de 50/50. La búsqueda del par comprueba
sus candidatos antes de aceptarlos para evitar sobrepasar la sincronización al cambiar de rama del bloqueo central.
El predictor usa la misma aritmética de PS2 que el runtime; una decisión de bloqueo no depende del redondeo del host.
La aritmética FR/FF anterior permanece sin cambios.

El par de fricción usa la relación firmada de la marcha, ambas inercias y la carga del eje motriz del juego.
Su capacidad actual tiene un piso nominal de dos veces el pico de la curva de par del coche. Conserva además la
envolvente del par de motor y embrague nativos cuando sea mayor. Ese margen es una calibración del mod, no una
especificación del embrague de cada vehículo. Evita que un embrague totalmente liberado permanezca patinando porque
su capacidad apenas supera el par instantáneo del motor. No fuerza un salto de RPM ni elimina la reacción de las inercias.
Si el descriptor de la curva es inválido, conserva el cálculo anterior. Las curvas deben tener de 1 a 1.024 puntos
finitos, posiciones de RPM estrictamente crecientes y un pico de par positivo. No se presupone la ubicación de sus arrays.
El efecto de mejoras de potencia, condición del motor y NOS sobre esta calibración no está certificado para todos los coches.
El pedal se cuantiza a 256 valores, iguales en directo y en reproducción.

El ralentí y el indicador de RPM mantienen el comportamiento original de GT4. No se han añadido calado persistente,
arranque del motor, temperatura ni desgaste. Aunque la velocidad física del motor pueda caer, no se certifica
una simulación de calado: el control original recupera el ralentí al desacoplar. Tampoco se simula daño del sincronizador
por intentar cambiar sin pedal; se rechaza la selección.

## Repeticiones

Las carreras nuevas con embrague manual guardan posición H y recorrido del pedal en la extensión versión 3 del paquete
de control nativo. La reproducción usa esos valores grabados aunque H y el embrague estén apagados en Wheel o no haya
volante conectado. Las repeticiones H versión 1 siguen usando el embrague automático anterior. Las manuales versión 2
conservan exactamente su capacidad de fricción previa; no se les aplica el piso nominal de la versión 3.

Las carreras FR/FF nuevas conservan el formato versión 3. El soporte 4WD del parche 0011 graba versión 4,
que requiere `manual-clutch-awd-v1` y `manual-clutch-replay-v4`. Las versiones 2 y 3 grabadas antes con un coche 4WD
continúan sin intervenir: aunque contenían datos de pedal, aquel runtime rechazaba su física. Aplicarles ahora el
modelo nuevo cambiaría la conducción de esas repeticiones. La versión 4 tampoco activa física nueva en coches FR/FF.
El tipo 3 del Celica usa versión 5, con `manual-clutch-center-v1` y `manual-clutch-replay-v5`.
Solo se permiten FR/FF con V2/V3, tipo 5 con V4 y tipo 3 con V5. Los paquetes anteriores del Celica
permanecen inactivos: aquel ejecutable no aplicó sus órdenes manuales y activarlas alteraría la repetición.
El tipo 4 del Peugeot usa versión 6, con `manual-clutch-transfer-v1` y `manual-clutch-replay-v6`.
Únicamente el par tipo 4/V6 aplica esa física. Sus versiones anteriores permanecen inactivas; los demás
tipos conservan las versiones y el comportamiento documentados arriba.

Una carrera nueva FR/FF con embrague manual necesita un runtime compatible con `manual-clutch-replay-v3` para reproducir ese comportamiento.
No se cambia el contenedor nativo de la repetición ni el formato de la tarjeta. Un runtime anterior puede abrir el archivo,
pero no reproducirá correctamente los controles nuevos. Las repeticiones H de antes del arreglo de registro no pueden
recuperar las órdenes perdidas. Los fantasmas usan otro grabador y quedan fuera de la validación.

## Primera comprobación física

- Con primera aceptada y pedal totalmente pisado, acelerar debe elevar RPM sin impulsar el coche mediante el embrague.
- Soltar gradualmente el pedal debe transmitir fuerza de forma progresiva.
- Intentar otra marcha sin pisarlo debe conservar la selección anterior; pisándolo debe permitir el salto directo.
- Neutral debe desacoplar incluso con el pedal suelto.
- Comprobar también salida, meta, reinicio de carrera, dirección, acelerador, freno y FFB.
- Grabar una carrera nueva y ver su repetición completa; comprobar trayectoria y marchas con los mods desactivados
  en los ajustes de reproducción.

Las pruebas de compilación, física aislada y codec se detallan en [TESTING](TESTING.md). No sustituyen esta conducción.


## Verificación de la ampliación 4WD

El 28 de noviembre de 2026 se comparó el predictor de producción con la función original de GT4 en 120.340 casos
privados, con 842.380 comprobaciones sin fallos: velocidades y pares de ambos ejes, bloqueo central, velocidad del
motor y residual motor/transmisión. La igualdad numérica fue exacta; algunas representaciones de cero difieren en signo.
La prueba incluyó cargas asimétricas, reversa, par negativo, límites de bloqueo, marcadores de parada por rueda,
atenuación y distintos pasos temporales. No demuestra por sí sola la conducción de todos los coches o configuraciones.
Las pruebas del módulo comprueban también límites de par/pedal, versiones anteriores, capacidad V3 y reproducción V4.

La prueba física posterior en Bazzite con Logitech G29 y Skyline GT-R R34 en Arcade Single Race/MT fue aceptada
por el usuario: cambios H, embrague progresivo y respuesta del acelerador funcionan correctamente. Una repetición
nueva conserva trayectoria y marchas. Esta aceptación corresponde a la configuración medida del R34; otras variantes
4WD o modificaciones del diferencial central siguen fuera del alcance certificado.


## Corrección del Celica en B-11

La medición de B-11 identificó el Celica ST165 como tipo interno 3. El registro mostraba
`manual-clutch-drivetrain-unavailable`: la licencia entregaba control MT al jugador, pero el mod todavía
rechazaba su transmisión. Al estar activado Manual clutch, ese rechazo impedía también el cambio H.

El predictor añadido se comparó con las funciones originales de fuerza y velocidad de transmisión en
41.630 casos privados, con 374.670 comprobaciones sin fallos. Velocidades y pares de ambos ejes, motor
y velocidad acoplada coincidieron bit a bit. Incluyó reversa, cargas asimétricas, ganancia cero, pasos
variables y los límites de parada y de amortiguación de la diferencia. Los modelos FR/FF y R34 anteriores
permanecen intactos. El usuario confirmó «Funciono todo» después de las pruebas solicitadas de conducción
y repetición en B-11. Esa aceptación cubre el Celica medido; no certifica todas las transmisiones 4WD.
Después informó el mismo rechazo en B-12: la medición identificó el Peugeot 205 Turbo 16 como tipo 4.


## Corrección del Peugeot en B-12

La lectura en pista confirmó transmisión MT y entrada del jugador disponibles, con tipo interno 4.
El rechazo procedía de una familia de transmisión todavía no implementada. El predictor nuevo conserva
el reparto y la integración nativos; no reutiliza la ley de acoplamiento del R34 ni la del Celica.

Se comparó con las funciones originales en 81.708 casos privados, con 735.372 comprobaciones sin fallos:
velocidades y pares de ejes, motor, velocidad de transmisión y bloqueo coincidieron bit a bit. Incluyó
los vecinos del umbral de desacople, ganancia unitaria, par cero y negativo, reversa, bloqueo, cargas y
parada. El usuario confirmó «Funciona todo bien» después de las pruebas solicitadas de B-12
y su repetición nueva. Esa aceptación cubre el Peugeot medido.
