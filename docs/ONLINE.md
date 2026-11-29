# Online mundial: interfaz del launcher

El modo Online está pensado para una comunidad mundial: muchas salas, una cola Ranked y una clasificación global.
**Seis limita los participantes de cada sala o carrera, incluido el anfitrión; no limita el directorio ni el ranking.**
Esta etapa implementa la interfaz y su contrato de integración. Todavía no hay servicio online, cuentas ni transporte
de carreras conectado. El launcher lo indica y no inventa salas, rivales, invitaciones ni resultados. La interfaz sigue
en inglés por defecto, con traducción portuguesa. Pertenece a la rama de desarrollo; el AppImage público T0.2 anterior
no contiene esta pantalla.

## Portada y navegación

Las flechas junto a Play alternan **Play / Play Online**, con el diseño del selector Normal / Spec II.
Play conserva el arranque local. Play Online abre **Lobbies, Ranked y Rankings**. El selector inferior mantiene
su función y los botones LB/RB en la portada. Dentro de Online, LB/RB cambia de sección; B/Escape vuelve a Home.
Install y el bloqueo mientras el juego está abierto conservan su comportamiento.

## Directorio mundial y salas personales

Lobbies muestra una lista de salas con búsqueda por nombre, circuito, ocupación, privacidad, estado y latencia.
El directorio tiene páginas de veinte filas; admite más de seis salas. Permite actualizar la lista, entrar en una
sala pública disponible, unirse mediante código o crear una sala e invitar amigos. Los códigos deben proceder del
servicio: la interfaz no los genera. Una sala llena, privada o en carrera no admite entrada directa desde la lista.
Un jugador debe abandonar su sala actual antes de crear otra o unirse a otra.

Create lobby permite configurar nombre, circuito, vueltas, privacidad y capacidad de **2 a 6 pilotos**. Sin servicio,
Save draft guarda solo un borrador local. Las acciones remotas quedan deshabilitadas y el directorio se muestra como
no disponible, en vez de afirmar que no existen salas en el mundo. Los borradores sobreviven al cambio de página;
si falla el almacenamiento local, se conservan durante la sesión. La capacidad también se valida al recuperarlos.

La lista inicial de circuitos es provisional. El transporte real deberá comprobar compatibilidad y capacidad de cada
pista. El [manual oficial de LAN de GT4](https://www.gran-turismo.com/local/jp/data1/pdf/gt4_lan.pdf) documenta el máximo
de seis y restricciones por circuito; la interfaz mundial no certifica todavía carreras de seis coches en cada pista.

## Ranked: búsqueda mundial persistente

El jugador elige tipo de coche (**Road / Race / Rally**), potencia en hp y peso en kg. La propuesta busca rivales
del mismo tipo, con **±15 % de potencia y ±10 % de relación potencia/peso**. Son reglas propias provisionales;
no se ha verificado la fórmula con la que GT4 Arcade elige sus rivales. El servidor tendrá que comprobar el coche,
sus mejoras, neumáticos y reglas: los valores del formulario todavía son una configuración local.

Find match fija ese perfil e inicia una solicitud que permanece activa al cambiar de pestaña o volver a Home.
No expira por un temporizador. Solo una respuesta válida del servicio puede declarar una partida encontrada,
con 2 a 6 participantes. Cancel search termina la solicitud y descarta respuestas tardías de intentos anteriores.
Si el servicio se desconecta, la solicitud espera y puede reanudarse al conectar, incluso fuera de la página Online.
La solicitud dura la sesión del launcher; cerrarlo la cancela.

En esta versión, sin servicio, se muestra **Waiting for online service**: la solicitud queda preparada localmente y
no contacta jugadores. **Searching worldwide** solo corresponde a un adaptador conectado que acepta la solicitud.
No se simula una partida encontrada ni se inicia el juego local para aparentar una carrera online.

## Rankings: clasificación global

Worldwide standings muestra posición global, piloto, puntos, victorias y carreras Ranked. La lista tiene páginas
de veinte pilotos y no se limita a seis ni a los miembros de una sala. El servicio será responsable de entregar
posiciones y resultados autorizados. Sin conexión, la tabla indica que espera al servicio.

La escala provisional por carrera es **15 / 12 / 10 / 8 / 6 / 4**, con cero por abandono o descalificación.
Es una explicación plegable de cómo una carrera aportaría puntos, no una tabla de seis pilotos globales.
Se proponen desempates por victorias y después por posiciones finales; las salas privadas no darían puntos.
La [guía oficial del campeonato de pilotos de F1](https://www.formula1.com/en/latest/article/the-beginners-guide-to-the-f1-drivers-championship.53MjXJzTDxQnfxfoCLnxNZ)
ilustra la idea de sumar puntos por resultado. Nuestra escala es propia, no la oficial de F1. Los puntos acumulados
también reflejan participación; un índice de habilidad para emparejar pilotos sigue siendo una decisión pendiente.

## Contrato y siguiente etapa

La interfaz acepta un adaptador opcional `GT4.onlineService`, ausente en producción. Expone estado de conexión,
salas, clasificación y sala actual, junto con operaciones para actualizar, crear, entrar, invitar, salir y gestionar
la cola Ranked. Las respuestas se validan antes de mostrarse. Las operaciones de sala evitan doble envío y no cierran
un diálogo posterior cuando una respuesta llega tarde. Los datos de demostración solo existen en las pruebas.

La paginación actual recorre los datos suministrados por el adaptador. Un servicio mundial real necesita cuentas,
autenticación, directorios paginados por el servidor, autoridad sobre salas y puntuaciones, reconexión y cancelación
de solicitudes. Las carreras necesitan además integración de red del juego, sincronización y pruebas entre equipos.
No se ha contratado ni desplegado un servidor.

`ui/dev/online-check.html?lang=en-US` y `?lang=pt-BR` comprueban la interfaz real, el directorio con más de seis salas,
la clasificación con más de veinte pilotos, las operaciones asíncronas y la cola entre páginas. Las capturas WebKit
comprueban 1280×720 y 960×600 en ambos idiomas. El juego aceptado, las partidas y los mods de volante permanecen intactos:
esta etapa recompila únicamente el launcher.
