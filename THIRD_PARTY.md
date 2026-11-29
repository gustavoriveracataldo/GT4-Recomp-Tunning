# Procedencia y licencias

Este repositorio contiene automatización original, parches y referencias a fuentes públicas fijadas. No incluye datos
ni código generado de Gran Turismo 4. Los compilados y descargas se mantienen localmente fuera del árbol publicado.

| Componente | Autoría / procedencia | Licencia / alcance |
|---|---|---|
| GT4Recomp | João Alano y colaboradores; [moesuito/gt4-staticrecomp](https://github.com/moesuito/gt4-staticrecomp) | MIT para el código propio; copia exacta en `LICENSES/GT4Recomp-MIT.txt` |
| Port Linux rc15 | [escarneiro/gt4-staticrecomp](https://github.com/escarneiro/gt4-staticrecomp) | Conserva la licencia y créditos de GT4Recomp |
| Arreglo de alarmas IOP | Ian Bertolucci, [PR #250](https://github.com/moesuito/gt4-staticrecomp/pull/250), commit `a7e6ff604abf361b7bca1d8f89c4558b405135ff` | Parche del proyecto GT4Recomp, MIT; el patch conserva autoría original |
| Integración del launcher | Preparación local del programa dentro del flujo de ISO existente; parche `0003-native-launcher-local-build.patch` | MIT; conserva avisos y autoría del launcher upstream |
| Integración y pruebas adicionales IOP | Cambios locales de esta receta | Bajo MIT, conservando avisos de los archivos originales |
| Runtime donante | [snuri00/ps2-web-recomp](https://github.com/snuri00/ps2-web-recomp) | MIT para su código propio; sus dependencias mantienen sus avisos |
| Aritmética del predictor 4WD | Adaptación de `runtime/include/ps2/fpu.hpp` del runtime donante fijado | MIT, Copyright © 2026 Samir Nuri; aviso completo conservado en `native/clutch_guest_float.hpp` dentro del parche |
| SDL para G29 | [s8n/SDL-g29](https://github.com/s8n/SDL-g29), derivado de SDL | Zlib; copia en `LICENSES/SDL3-Zlib.txt` |
| Parches SDL de esta receta | Inicialización de input G29 y parámetro de iteraciones FFB | Zlib, conservando los avisos SDL; se incluyen únicamente los diffs |
| Runtime AppImage | [AppImage/type2-runtime](https://github.com/AppImage/type2-runtime), revisión fijada en `installer/runtime.lock.json` | MIT y avisos de sus bibliotecas; copia en `LICENSES/AppImage-runtime-MIT.txt` |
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

El release incluye un launcher genérico compilado desde las fuentes MIT del port Linux y la receta de preparación.
No incorpora los ejecutables de GT4 o Spec II del AppImage de referencia. El runtime AppImage conserva sus avisos de
musl, libfuse, squashfuse, libzstd y zlib; las fuentes y licencias originales constan en su archivo de licencia.
Los avisos de las dependencias Rust del launcher y de su biblioteca estándar están en
[`LICENSES/launcher-dependencies.txt`](LICENSES/launcher-dependencies.txt), con versiones, fuentes y checksums.
Ese inventario incluye dependencias de compilación como conjunto adicional; no todas se enlazan al programa final.

La etapa experimental de cambio en H aprovecha la investigación de transmisión de luanantony en el
[PR #255 de GT4Recomp](https://github.com/moesuito/gt4-staticrecomp/pull/255), commit
`b4f0fab222f85ec00f63a84348714f6c7c7fd123`. La adaptación mantiene la licencia MIT del proyecto y documenta
sus diferencias y comprobaciones en [H_SHIFTER](docs/H_SHIFTER.md).
