# Procedencia y licencias

Este repositorio contiene automatización original, parches y referencias a fuentes públicas fijadas. No incluye datos
ni código generado de Gran Turismo 4. Los compilados y descargas se mantienen localmente fuera del árbol publicado.

| Componente | Autoría / procedencia | Licencia / alcance |
|---|---|---|
| GT4Recomp | João Alano y colaboradores; [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) | MIT para el código propio; copia exacta en `LICENSES/GT4Recomp-MIT.txt` |
| Port Linux rc15 | [escarneiro/gt4-staticrecomp](https://github.com/escarneiro/gt4-staticrecomp) | Conserva la licencia y créditos de GT4Recomp |
| Arreglo de alarmas IOP | Ian Bertolucci, [PR #250](https://github.com/moesuito/gt4-staticrecomp/pull/250), commit `a7e6ff604abf361b7bca1d8f89c4558b405135ff` | Parche del proyecto GT4Recomp, MIT; el patch conserva autoría original |
| Integración y pruebas adicionales IOP | Cambios locales de esta receta | Bajo MIT, conservando avisos de los archivos originales |
| Runtime donante | [snuri00/ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp) | MIT para su código propio; sus dependencias mantienen sus avisos |
| SDL para G29 | [s8n/SDL-g29](https://github.com/s8n/SDL-g29), derivado de SDL | Zlib; copia en `LICENSES/SDL3-Zlib.txt` |
| Parches SDL de esta receta | Inicialización de input G29 y parámetro de iteraciones FFB | Zlib, conservando los avisos SDL; se incluyen únicamente los diffs |
| Vulkan-Headers | [KhronosGroup/Vulkan-Headers](https://github.com/KhronosGroup/Vulkan-Headers) | Conserva sus licencias upstream; solo se descarga para el build local |
| Steam Runtime SDK | [Valve Steam Runtime](https://gitlab.steamos.cloud/steamrt) | Herramienta externa, con sus propias licencias; no se redistribuye aquí |
| AppImage público de referencia | Release Linux rc15 de escarneiro | Descarga local verificada para obtener la interfaz y shaders; no se publica aquí |

GT4Recomp enumera sus dependencias adicionales en `native/THIRD_PARTY.md`. Entre ellas hay componentes con licencias
propias, incluidas MIT y LGPL; la licencia MIT de este repositorio no cambia esas condiciones. La receta usa CoreGS 2
nativo y no añade un GSdx ni un runtime de PCSX2 al ejecutable local.

El AppImage de referencia contiene ejecutables con código traducido del juego. Aunque sea una descarga pública, este
repositorio no los incorpora al Git ni genera una release binaria con ellos. El nuevo ejecutable se construye localmente
con la ISO del usuario. Las marcas, datos y código de Gran Turismo 4 pertenecen a sus titulares y no están cubiertos
por la licencia MIT de esta automatización.
