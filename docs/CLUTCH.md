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

La primera implementación admite los coches con disposición interna FR o FF, modelo de motor 0 y configuración
de ruedas 0: cuatro ruedas, dos por eje. Comprueba esos datos antes de intervenir; las demás configuraciones ceden
al control original. La tracción integral y otras geometrías no están admitidas por el embrague manual.
La medición del Skyline GT-R R34 en Arcade Single Race confirmó una disposición 4WD de tipo interno 5;
no equivale a la ruta FR. Con Manual clutch activado se conserva el control original, incluidas las marchas.
Para usar la palanca H con ese coche, desactiva Manual clutch y conserva el embrague automático nativo.
El código del parche 0010 amplía los modos de entrada a licencias y Arcade Time Trial, manteniendo estos límites físicos.
La identificación del jugador conserva el alcance `RaceSinglePlayer` del modo H; no se extiende a todos los modos.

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

Una carrera nueva con embrague manual necesita un runtime compatible con `manual-clutch-replay-v3` para reproducir ese comportamiento.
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
