# Curso de Python

Material del curso: clases y prácticas en formato notebook (`.ipynb`).

## Cómo está organizado

| Carpeta / archivo | Para qué es |
|---|---|
| `clases/` | Las notebooks originales del profe. Se reemplazan cada vez que actualizás. |
| `mi_trabajo/` | **Tu carpeta.** Se crea sola la primera vez que actualizás. Acá hacés los ejercicios. Nunca se borra ni se reemplaza. |
| `00_ACTUALIZAR.ipynb` | Descarga lo último del curso. |

> **Regla de oro: programá siempre dentro de `mi_trabajo/`.**
> Si por error editás algo en `clases/`, al actualizar se guarda una copia en `mi_trabajo/respaldos/` antes de reemplazarlo.

---

## Instalación (una sola vez)

### 1. Instalar Python
- Descargalo de <https://www.python.org/downloads/>.
- **Windows:** en la primera pantalla del instalador tildá **"Add python.exe to PATH"**.
- **Mac:** al terminar, abrí *Aplicaciones → Python 3.x* y hacé doble clic en `Install Certificates.command`.

### 2. Instalar VS Code
- Descargalo de <https://code.visualstudio.com/>.

### 3. Descargar el curso
1. En esta página de GitHub, botón verde **Code → Download ZIP**.
2. Descomprimí el ZIP donde quieras (por ejemplo en *Documentos*).
3. En VS Code: **File → Open Folder…** y elegí la carpeta descomprimida.
4. VS Code va a sugerir instalar las extensiones **Python** y **Jupyter**: aceptá.

### 4. Primera actualización
1. Abrí `00_ACTUALIZAR.ipynb` y apretá **Run All**.
2. La primera vez VS Code te pide elegir un *kernel*: elegí **Python Environments → Python 3.x**. Si te ofrece instalar `ipykernel`, aceptá.
3. Listo: aparece la carpeta `mi_trabajo/` con todas las clases.

---

## Antes de cada clase

Abrí `00_ACTUALIZAR.ipynb` y apretá **Run All**. El resultado te dice:

- qué clases **nuevas** se agregaron a `mi_trabajo/`;
- qué clases **cambió el profe** (la versión nueva queda en `clases/`; tu copia en `mi_trabajo/` no se toca);
- si hizo algún **respaldo** de cambios tuyos.

También se puede actualizar desde una terminal con `python actualizar.py`.

### Quiero la versión nueva de una clase que ya tenía
Tu copia en `mi_trabajo/` nunca se reemplaza sola. Si querés empezar de nuevo con la versión del profe, renombrá o borrá tu copia y volvé a actualizar: se copia la última versión.

---

## Ver las clases sin instalar nada
Hacé clic en cualquier archivo de la carpeta [`clases/`](clases/) acá en GitHub para leerlo en el navegador.

## Problemas frecuentes
- **"No pude descargar el curso"**: revisá la conexión a internet. En Mac, hacé el paso de `Install Certificates.command`.
- **No aparece ningún kernel**: instalá la extensión *Python* y reiniciá VS Code. Verificá que Python esté instalado abriendo una terminal y escribiendo `python --version` (en Mac, `python3 --version`).
