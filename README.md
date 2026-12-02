# ESimulator

Aplicación de escritorio para preparar el EGEL Plus en Ingeniería de Software (ISOFT). Funciona sin conexión en Windows.

## Empezar a estudiar

Descarga `ESimulator.exe` de [Releases](https://github.com/Valenciaadev/ESimulator/releases/latest) y ábrelo en Windows x64. La interfaz se adapta a Full HD (1920 × 1080) y QHD (2560 × 1440). Puedes practicar por área, alternar temas con la práctica mixta o iniciar un simulacro completo. En práctica, haz doble clic sobre una opción o pulsa «Comprobar» para ver la explicación. El simulacro muestra las explicaciones al entregar el último bloque.

| Bloque del simulacro | Reactivos | Tiempo |
| --- | ---: | ---: |
| Sesión 1 · Disciplinar I | 92 | 4 h 30 min |
| Sesión 2 · Disciplinar II | 51 | 2 h 30 min |
| Sesión 2 · Lenguaje y Comunicación | 60 | 2 h |
| **Total** | **203** | **9 h** |

Los cupos de sección, área y subárea siguen la [guía ISOFT de Ceneval, diciembre de 2026](https://online.flippingbook.com/view/916160717/). El reparto de 92 y 51 entre las dos partes disciplinares es una decisión de simulación proporcional al tiempo. Puedes avanzar manualmente después del receso. Cada intento toma una muestra del banco de **456 reactivos originales y variantes de práctica**, con tres opciones y una respuesta correcta.

- Marca reactivos, quita una selección o regresa a una pregunta dentro del bloque. El cronómetro se detiene al pausar y la pregunta se oculta hasta que reanudes.
- El progreso se guarda en el equipo. Cerrar la aplicación pausa un simulacro cronometrado. En un intento sin cronómetro puedes volver al inicio y continuar después. Al entregar, el historial conserva los 20 intentos más recientes.
- El diagnóstico muestra contestadas, correctas, erróneas y omitidas, aciertos por área y subáreas para reforzar. El porcentaje usa los reactivos del intento.
- En Accesibilidad puedes desactivar u ocultar el cronómetro, cambiar tema, ajustar el brillo de la aplicación y ampliar el texto. Usa Tab para navegar, Alt+A/B/C para responder, Alt+←/→ para cambiar de pregunta, Ctrl+P para pausar un simulacro cronometrado y F6 para enfocar el enunciado.

## Fuentes y biblioteca

La [investigación](docs/investigacion.md) documenta la comparación de guías, simuladores y materiales, los pesos por tema y las referencias técnicas. ESimulator es un proyecto independiente de preparación.

El banco público se distribuye en SQLite y sus fuentes editables están en `esimulator/data`. La biblioteca de PDF es local. Para crearla a partir de tus propios archivos, instala PyMuPDF y ejecuta el indexador desde la raíz del repositorio.

```powershell
py -3 -m pip install PyMuPDF
py -3 scripts/index_pdfs.py "C:\ruta\a\tus-guias"
```

La biblioteca permite buscar texto, filtrar por subárea y abrir el folio en el visor de PDF. Los folios sin texto extraíble se pueden abrir desde su documento. Los ajustes, intentos y la base privada se guardan en `%LOCALAPPDATA%\ESimulator`.

## Desarrollo

Para ejecutar el código se requiere Python 3.12 o posterior con Tkinter y SQLite. El simulador utiliza la biblioteca estándar de Python.

```powershell
py -3 main.py
py -3 scripts/build_bank.py
py -3 -m unittest discover -s tests -v
```

Para construir un ejecutable de Windows en `dist`, ejecuta estos comandos desde la raíz del repositorio.

```powershell
py -3 -m pip install pyinstaller
py -3 -m PyInstaller --noconfirm --clean --onefile --windowed --name ESimulator --add-data "esimulator/data/banco.sqlite3:esimulator/data" main.py
```
