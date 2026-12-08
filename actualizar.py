"""Actualiza el material del curso desde GitHub.

Uso:
    python actualizar.py            (o ejecutar la notebook 00_ACTUALIZAR.ipynb)

Qué hace:
  * Descarga la última versión del curso.
  * Reemplaza los archivos de la carpeta clases/ (son los originales del profe).
  * Si modificaste algo dentro de clases/, primero lo guarda en mi_trabajo/respaldos/.
  * Copia a mi_trabajo/ las clases nuevas. Lo que ya está en mi_trabajo/ NUNCA se toca.

Solo usa la librería estándar de Python: no hace falta instalar nada.
"""

import argparse
import hashlib
import json
import os
import shutil
import sys
import tempfile
import urllib.error
import urllib.request
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional

URL_ZIP = "https://github.com/marcopuliti/Curso-de-Python/archive/refs/heads/main.zip"

RAIZ = Path(__file__).resolve().parent
CLASES = "clases"
MI_TRABAJO = RAIZ / "mi_trabajo"
ESTADO = RAIZ / ".curso_estado.json"


def _hash(ruta: Path) -> str:
    return hashlib.sha256(ruta.read_bytes()).hexdigest()


def _leer_estado() -> dict:
    try:
        return json.loads(ESTADO.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _copiar(origen: Path, destino: Path) -> None:
    """Copia de forma segura: escribe un temporal y después lo renombra."""
    destino.parent.mkdir(parents=True, exist_ok=True)
    temporal = destino.with_name(destino.name + ".tmp_actualizar")
    shutil.copyfile(origen, temporal)
    os.replace(temporal, destino)


def _descargar(url: str, destino: Path) -> None:
    pedido = urllib.request.Request(url, headers={"User-Agent": "curso-python-actualizar"})
    with urllib.request.urlopen(pedido, timeout=60) as resp, open(destino, "wb") as f:
        shutil.copyfileobj(resp, f)


def _archivos_del_zip(carpeta: Path) -> dict:
    """Devuelve {ruta relativa con '/': Path} de todos los archivos del curso."""
    raices = [p for p in carpeta.iterdir() if p.is_dir()]
    if len(raices) != 1:
        raise RuntimeError("El ZIP descargado no tiene el formato esperado.")
    raiz = raices[0]
    archivos = {}
    for p in raiz.rglob("*"):
        if p.is_file():
            rel = p.relative_to(raiz).as_posix()
            if rel.startswith(("mi_trabajo/", ".git/", "herramientas/")):
                continue
            archivos[rel] = p
    return archivos


def actualizar(url: str = URL_ZIP, zip_local: Optional[str] = None,
               forzar: bool = False) -> None:
    # Protección: en la carpeta del profe (un repo git) esto pisaría cambios sin subir.
    if (RAIZ / ".git").exists() and not forzar:
        print("Esta carpeta es un repositorio git (la copia del profe).")
        print("actualizar.py es para los alumnos: acá usá 'git pull'.")
        print("(Si igual querés ejecutarlo, usá: python actualizar.py --forzar)")
        return

    print("Buscando la última versión del curso...")
    with tempfile.TemporaryDirectory() as tmp:
        tmp = Path(tmp)
        archivo_zip = tmp / "curso.zip"

        # 1) Descargar y descomprimir en una carpeta temporal (si algo falla, no se toca nada).
        try:
            if zip_local:
                shutil.copyfile(zip_local, archivo_zip)
            else:
                _descargar(url, archivo_zip)
            with zipfile.ZipFile(archivo_zip) as z:
                z.extractall(tmp / "extraido")
            nuevos = _archivos_del_zip(tmp / "extraido")
            if not any(r.startswith(CLASES + "/") for r in nuevos):
                raise RuntimeError("la versión publicada no tiene la carpeta clases/")
        except urllib.error.URLError as e:
            print("\nNo pude descargar el curso. ¿Tenés conexión a internet?")
            if "CERTIFICATE_VERIFY_FAILED" in str(e):
                print("(En Mac: abrí la carpeta Aplicaciones > Python 3.x y ejecutá "
                      "'Install Certificates.command'.)")
            print(f"Detalle: {e}")
            print("No se modificó ningún archivo.")
            return
        except (OSError, zipfile.BadZipFile, RuntimeError) as e:
            print(f"\nAlgo salió mal al preparar la actualización: {e}")
            print("No se modificó ningún archivo.")
            return

        # 2) Aplicar los cambios.
        estado = _leer_estado()
        sello = datetime.now().strftime("%Y-%m-%d_%H%M%S")
        respaldos, actualizados, nuevas_en_trabajo = [], [], []
        recien_copiadas = set()

        for rel, origen in sorted(nuevos.items()):
            destino = RAIZ / rel
            hash_nuevo = _hash(origen)

            if destino.exists():
                hash_local = _hash(destino)
                if hash_local != hash_nuevo:
                    # ¿El alumno cambió este archivo desde la última actualización?
                    if estado.get(rel) != hash_local:
                        copia = MI_TRABAJO / "respaldos" / sello / rel
                        _copiar(destino, copia)
                        respaldos.append((rel, copia.relative_to(RAIZ).as_posix()))
                    _copiar(origen, destino)
                    actualizados.append(rel)
            else:
                _copiar(origen, destino)
                actualizados.append(rel)
            estado[rel] = hash_nuevo

            # Copia de trabajo del alumno: solo si todavía no existe.
            if rel.startswith(CLASES + "/"):
                propia = MI_TRABAJO / rel[len(CLASES) + 1:]
                if not propia.exists():
                    _copiar(origen, propia)
                    nuevas_en_trabajo.append(propia.relative_to(RAIZ).as_posix())
                    recien_copiadas.add(rel)

        ESTADO.write_text(json.dumps(estado, indent=2, ensure_ascii=False), encoding="utf-8")

    # 3) Resumen.
    print()
    if not (actualizados or nuevas_en_trabajo):
        print("Todo al día. No hay cambios nuevos.")
        return

    if nuevas_en_trabajo:
        print("Material nuevo listo para trabajar en mi_trabajo/:")
        for r in nuevas_en_trabajo:
            print(f"   + {r}")

    ya_tenias = [r for r in actualizados
                 if r.startswith(CLASES + "/") and r not in recien_copiadas]
    if ya_tenias:
        print("\nEl profe actualizó estas clases (tu copia en mi_trabajo/ no se tocó;")
        print("mirá la versión nueva en clases/):")
        for r in ya_tenias:
            print(f"   * {r}")

    if respaldos:
        print("\nAtención: habías modificado archivos fuera de mi_trabajo/.")
        print("Guardé tu versión antes de reemplazarlos:")
        for rel, copia in respaldos:
            print(f"   {rel}  ->  {copia}")

    print("\nListo. Recordá: programá siempre dentro de mi_trabajo/.")


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    parser = argparse.ArgumentParser(description="Actualiza el material del curso.")
    parser.add_argument("--url", default=URL_ZIP, help="URL del ZIP del curso")
    parser.add_argument("--zip", dest="zip_local", help="usar un ZIP local (para pruebas)")
    parser.add_argument("--forzar", action="store_true",
                        help="ejecutar aunque la carpeta sea un repositorio git")
    args = parser.parse_args()
    actualizar(args.url, args.zip_local, args.forzar)


if __name__ == "__main__":
    main()
