# Online: primera interfaz del launcher

Esta etapa prepara la navegación y las opciones del modo online. **Todavía no conecta carreras, publica salas,
empareja jugadores ni registra resultados reales.** La ventana lo indica y mantiene desactivados Open lobby y Find race.
La interfaz sigue en inglés por defecto y conserva su traducción portuguesa. Es parte de la rama de desarrollo;
el AppImage público T0.2 anterior no contiene esta pantalla.

## Portada y navegación

Las flechas a los lados de Play alternan **Play / Play Online**, con el mismo diseño que el selector Normal / Spec II.
Play conserva el arranque local. Play Online abre una pantalla propia con **Lobbies, Ranked y Rankings**.
El selector inferior mantiene su función y sus botones LB/RB en la portada. Dentro de Online, LB/RB cambia de sección;
B/Escape vuelve a la portada. Install y el bloqueo mientras el juego está abierto conservan su comportamiento.

## Salas personales

Create lobby abre un borrador con nombre, circuito, vueltas, privacidad y capacidad de **2 a 6 pilotos, incluido
el anfitrión**. Save draft guarda únicamente esos datos en el almacenamiento local del launcher. No crea una sala
remota ni inventa participantes. El límite también se comprueba al recuperar el borrador; modificar los datos
guardados para introducir siete pilotos no evita la validación.

La lista inicial de circuitos sirve para preparar la interfaz. El transporte real deberá comprobar además la
compatibilidad y capacidad de cada pista. El [manual oficial de LAN de GT4](https://www.gran-turismo.com/local/jp/data1/pdf/gt4_lan.pdf)
documenta el máximo de seis y restricciones por circuito; el menú no certifica todavía carreras de seis coches en cada pista.

## Ranked: rendimiento comparable

El perfil propuesto combina tipo de coche (**Road / Race / Rally**), potencia en hp y peso en kg. La primera
previsualización muestra rivales del mismo tipo, con **±15 % de potencia y ±10 % de relación potencia/peso**.
Son reglas propias provisionales, ajustables al definir la competición. No afirmamos haber reproducido la fórmula
con la que GT4 Arcade elige sus rivales: esa fórmula no quedó verificada por esta investigación.

Los valores introducidos son una configuración local de prueba. No se extraen todavía del garaje ni demuestran
qué coche usa el jugador. El servidor futuro tendrá que validar coche, mejoras, neumáticos y reglas de cada clase;
no podrá aceptar el perfil del cliente como resultado autorizado.

## Rankings: puntos de temporada

Se propone una clasificación por posiciones finales, separada de la clase y rendimiento del coche. La escala
inicial para seis participantes es **15 / 12 / 10 / 8 / 6 / 4**. La propuesta asigna cero a abandono o descalificación,
y desempata por victorias, luego segundos puestos y así sucesivamente. Las salas privadas no darían puntos de temporada.
La tabla se muestra como propuesta; el panel de resultados está vacío y no guarda puntuaciones ficticias.

Los campeonatos profesionales usan puntos por clasificación final; por ejemplo, la [guía oficial del campeonato
de pilotos de F1](https://www.formula1.com/en/latest/article/the-beginners-guide-to-the-f1-drivers-championship.53MjXJzTDxQnfxfoCLnxNZ)
explica su propio sistema. Nuestra escala de seis posiciones no es la escala oficial de F1. Los puntos acumulados
miden también participación: un índice de habilidad para elegir rivales sería una decisión posterior e independiente.

## Validación y siguiente etapa

`ui/dev/online-check.html?lang=en-US` y `?lang=pt-BR` ejercitan el modelo y la interfaz real con el backend de desarrollo:
capacidad seis, borradores, validación, navegación, cambio de modos, Install/Running y ausencia de arranque local desde Online.
Las capturas de WebKit comprueban 1280×720 y 960×600 en ambos idiomas.

El juego aceptado con los mods del volante permanece intacto; esta etapa recompila únicamente el launcher.
Las carreras reales necesitan aún servicio de salas/cuentas, integración de red del juego, sincronización,
validación de resultados y pruebas entre equipos. No se ha contratado ni desplegado ningún servidor.
