"""Genera los diagramas de flujo de la práctica de estructuras de control
y los incrusta (como imágenes PNG) en las dos notebooks de la práctica.

Uso (solo el profe; requiere Graphviz instalado):
    python herramientas/diagramas_practica.py

Para cambiar un diagrama, editá su definición en DIAGRAMAS y volvé a ejecutar.
El script es idempotente: reemplaza los diagramas que ya estaban.

Cómo se define un diagrama (dict con dos claves):
  "nodos":   lista de (id, tipo, texto). Tipos:
                inicio / fin  -> óvalo
                proc          -> rectángulo (asignaciones, cálculos)
                dec           -> rombo (pregunta Sí/No)
                ciclo         -> rombo de ciclo (¿quedan valores? / condición del while)
  "flechas": lista de (desde, hasta) o (desde, hasta, etiqueta).
             Las etiquetas "Sí" y "No" se colorean solas.
             Una etiqueta que empieza con "~" es una flecha de vuelta al ciclo
             (se dibuja punteada); el resto del texto es la etiqueta.
"""

import base64
import json
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
NOTEBOOKS = {
    RAIZ / "clases" / "Practica_Estructuras_de_Control.ipynb": False,           # plegado
    RAIZ / "clases" / "Practica_Estructuras_de_Control_SOLUCIONES.ipynb": True,  # desplegado
}
ETIQUETA_CELDA = "diagrama-flujo"
DPI = 110

# --------------------------------------------------------------------------------------
# Estilo
# --------------------------------------------------------------------------------------
FUENTE = "Segoe UI"
ESTILOS = {
    "inicio": 'shape=box, style="rounded,filled", fillcolor="#DDF2E3", color="#2E7D32", penwidth=1.6',
    "fin":    'shape=box, style="rounded,filled", fillcolor="#DDF2E3", color="#2E7D32", penwidth=1.6',
    "proc":   'shape=box, style="filled", fillcolor="#E8F0FE", color="#1A73E8"',
    "dec":    'shape=diamond, style="filled", fillcolor="#FFF4D6", color="#C78A00", margin="0.02,0.02"',
    "ciclo":  'shape=hexagon, style="filled", fillcolor="#F3E8FD", color="#8E44AD"',
}
COLOR_SI, COLOR_NO = "#2E7D32", "#C62828"

# --------------------------------------------------------------------------------------
# Diagramas (clave = número de ejercicio). Siguen la resolución de la notebook SOLUCIONES.
# --------------------------------------------------------------------------------------
DIAGRAMAS = {
    2: {  # Año bisiesto
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("d400", "dec", "¿anio % 400 == 0?"),
            ("d100", "dec", "¿anio % 100 == 0?"),
            ("d4", "dec", "¿anio % 4 == 0?"),
            ("t1", "proc", "es_bisiesto = True"),
            ("f1", "proc", "es_bisiesto = False"),
            ("t2", "proc", "es_bisiesto = True"),
            ("f2", "proc", "es_bisiesto = False"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "d400"), ("d400", "t1", "Sí"), ("d400", "d100", "No"),
            ("d100", "f1", "Sí"), ("d100", "d4", "No"),
            ("d4", "t2", "Sí"), ("d4", "f2", "No"),
            ("t1", "f"), ("f1", "f"), ("t2", "f"), ("f2", "f"),
        ],
    },
    4: {  # Tipo de triángulo
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("dt", "dec", "¿algún lado ≥ suma\nde los otros dos?"),
            ("de", "dec", "¿a == b y b == c?"),
            ("di", "dec", "¿hay dos lados\niguales?"),
            ("pn", "proc", 'tipo = "no es triángulo"'),
            ("pe", "proc", 'tipo = "equilátero"'),
            ("pi", "proc", 'tipo = "isósceles"'),
            ("ps", "proc", 'tipo = "escaleno"'),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "dt"), ("dt", "pn", "Sí"), ("dt", "de", "No"),
            ("de", "pe", "Sí"), ("de", "di", "No"),
            ("di", "pi", "Sí"), ("di", "ps", "No"),
            ("pn", "f"), ("pe", "f"), ("pi", "f"), ("ps", "f"),
        ],
    },
    5: {  # Raíces de una cuadrática
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("pd", "proc", "d = b² − 4ac"),
            ("dpos", "dec", "¿d > 0?"),
            ("dcero", "dec", "¿d == 0?"),
            ("p2", "proc", "r1 = (−b − √d) / 2a\nr2 = (−b + √d) / 2a\nraices = [menor, mayor]"),
            ("p1", "proc", "raices = [−b / 2a]"),
            ("p0", "proc", "raices = [ ]"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "pd"), ("pd", "dpos"),
            ("dpos", "p2", "Sí"), ("dpos", "dcero", "No"),
            ("dcero", "p1", "Sí"), ("dcero", "p0", "No"),
            ("p2", "f"), ("p1", "f"), ("p0", "f"),
        ],
    },
    6: {  # Suma de los primeros n naturales (patrón acumulador)
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "suma = 0"),
            ("c", "ciclo", "for k in range(1, n + 1)\n¿quedan valores de k?"),
            ("pa", "proc", "suma = suma + k"),
            ("f", "fin", "Fin: suma tiene\nel resultado"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "pa", "Sí"), ("pa", "c", "~siguiente k"),
            ("c", "f", "No"),
        ],
    },
    10: {  # Divisores
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "divisores = [ ]"),
            ("c", "ciclo", "for d in range(1, n + 1)\n¿quedan valores de d?"),
            ("dd", "dec", "¿n % d == 0?"),
            ("pa", "proc", "divisores.append(d)"),
            ("pc", "proc", "cantidad = len(divisores)\nsuma_divisores = suma de la lista\n(otro for con acumulador)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "dd", "Sí"),
            ("dd", "pa", "Sí"), ("dd", "c", "~No"), ("pa", "c", "~siguiente d"),
            ("c", "pc", "No"), ("pc", "f"),
        ],
    },
    11: {  # Fibonacci
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "fib = [1, 1]"),
            ("c", "ciclo", "for k in range(n − 2)\n¿quedan vueltas?"),
            ("pa", "proc", "fib.append(fib[-1] + fib[-2])"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "pa", "Sí"), ("pa", "c", "~"), ("c", "f", "No"),
        ],
    },
    12: {  # Leibniz
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "suma = 0"),
            ("c", "ciclo", "for k in range(N)\n¿quedan valores de k?"),
            ("dp", "dec", "¿k es par?"),
            ("ps", "proc", "suma = suma + 1/(2k+1)"),
            ("pr", "proc", "suma = suma − 1/(2k+1)"),
            ("pf", "proc", "pi_aprox = 4 · suma"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "dp", "Sí"),
            ("dp", "ps", "Sí"), ("dp", "pr", "No"),
            ("ps", "c", "~"), ("pr", "c", "~"),
            ("c", "pf", "No"), ("pf", "f"),
        ],
    },
    14: {  # Suma, promedio, máximo y mínimo
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "suma = 0\nmaximo = datos[0]\nminimo = datos[0]"),
            ("c", "ciclo", "for x in datos\n¿quedan elementos?"),
            ("ps", "proc", "suma = suma + x"),
            ("dmax", "dec", "¿x > maximo?"),
            ("pmax", "proc", "maximo = x"),
            ("dmin", "dec", "¿x < minimo?"),
            ("pmin", "proc", "minimo = x"),
            ("pp", "proc", "promedio = suma / len(datos)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "ps", "Sí"), ("ps", "dmax"),
            ("dmax", "pmax", "Sí"), ("dmax", "dmin", "No"), ("pmax", "dmin"),
            ("dmin", "pmin", "Sí"), ("dmin", "c", "~No"), ("pmin", "c", "~"),
            ("c", "pp", "No"), ("pp", "f"),
        ],
    },
    21: {  # ¿Está ordenada?
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "primer_descenso = −1"),
            ("c", "ciclo", "for i in range(1, len(secuencia))\n¿quedan índices?"),
            ("dd", "dec", "¿secuencia[i] < secuencia[i−1]\ny todavía no encontré\nningún descenso?"),
            ("pd", "proc", "primer_descenso = i"),
            ("de", "dec", "¿primer_descenso == −1?"),
            ("pt", "proc", "es_creciente = True"),
            ("pf", "proc", "es_creciente = False"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "dd", "Sí"),
            ("dd", "pd", "Sí"), ("dd", "c", "~No"), ("pd", "c", "~"),
            ("c", "de", "No"), ("de", "pt", "Sí"), ("de", "pf", "No"),
            ("pt", "f"), ("pf", "f"),
        ],
    },
    22: {  # Sin repetidos
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "sin_repetidos = [ ]"),
            ("c", "ciclo", "for x in numeros\n¿quedan elementos?"),
            ("dd", "dec", "¿x not in sin_repetidos?"),
            ("pa", "proc", "sin_repetidos.append(x)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "dd", "Sí"),
            ("dd", "pa", "Sí"), ("dd", "c", "~No (ya estaba)"), ("pa", "c", "~"),
            ("c", "f", "No"),
        ],
    },
    23: {  # Segundo máximo en una sola pasada
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "maximo = notas[0]\nsegundo_maximo = None"),
            ("c", "ciclo", "for x in notas\n¿quedan elementos?"),
            ("d1", "dec", "¿x > maximo?"),
            ("p1", "proc", "segundo_maximo = maximo\nmaximo = x"),
            ("d2", "dec", "¿x < maximo y\n(segundo_maximo es None\no x > segundo_maximo)?"),
            ("p2", "proc", "segundo_maximo = x"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "d1", "Sí"),
            ("d1", "p1", "Sí"), ("d1", "d2", "No"),
            ("d2", "p2", "Sí"), ("d2", "c", "~No"),
            ("p1", "c", "~"), ("p2", "c", "~"),
            ("c", "f", "No"),
        ],
    },
    25: {  # Racha creciente más larga
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "racha_actual = 1\nracha_maxima = 1"),
            ("c", "ciclo", "for i in range(1, len(valores))\n¿quedan índices?"),
            ("d1", "dec", "¿valores[i] > valores[i−1]?"),
            ("p1", "proc", "racha_actual = racha_actual + 1"),
            ("p2", "proc", "racha_actual = 1\n(se corta la racha)"),
            ("d2", "dec", "¿racha_actual > racha_maxima?"),
            ("p3", "proc", "racha_maxima = racha_actual"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "d1", "Sí"),
            ("d1", "p1", "Sí"), ("d1", "p2", "No"), ("p1", "d2"), ("p2", "d2"),
            ("d2", "p3", "Sí"), ("d2", "c", "~No"), ("p3", "c", "~"),
            ("c", "f", "No"),
        ],
    },
    26: {  # Dígitos (patrón while que "consume" un número)
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "m = n\nsuma_digitos = 0\ncantidad_digitos = 0"),
            ("c", "ciclo", "while m > 0"),
            ("p1", "proc", "suma_digitos = suma_digitos + m % 10\ncantidad_digitos = cantidad_digitos + 1\nm = m // 10   (saco el último dígito)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "p1", "Sí"), ("p1", "c", "~"), ("c", "f", "No"),
        ],
    },
    27: {  # Collatz
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "m = n\npasos = 0\nmaximo_alcanzado = m"),
            ("c", "ciclo", "while m != 1"),
            ("dp", "dec", "¿m es par?"),
            ("pp", "proc", "m = m // 2"),
            ("pi", "proc", "m = 3·m + 1"),
            ("pc", "proc", "pasos = pasos + 1"),
            ("dm", "dec", "¿m > maximo_alcanzado?"),
            ("pm", "proc", "maximo_alcanzado = m"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "dp", "Sí"),
            ("dp", "pp", "Sí"), ("dp", "pi", "No"), ("pp", "pc"), ("pi", "pc"),
            ("pc", "dm"), ("dm", "pm", "Sí"), ("dm", "c", "~No"), ("pm", "c", "~"),
            ("c", "f", "No"),
        ],
    },
    28: {  # Euclides
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "x = a\ny = b"),
            ("c", "ciclo", "while y != 0"),
            ("p1", "proc", "resto = x % y\nx = y\ny = resto"),
            ("p2", "proc", "mcd = x\nmcm = a · b // mcd"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "p1", "Sí"), ("p1", "c", "~"),
            ("c", "p2", "No"), ("p2", "f"),
        ],
    },
    29: {  # Serie armónica
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "n_minimo = 0\nH = 0"),
            ("c", "ciclo", "while H <= 5\n(todavía no superé 5)"),
            ("p1", "proc", "n_minimo = n_minimo + 1\nH = H + 1 / n_minimo"),
            ("f", "fin", "Fin: n_minimo es el primer n\ncon H > 5"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "p1", "Sí"), ("p1", "c", "~"), ("c", "f", "No"),
        ],
    },
    30: {  # Bisección
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "iteraciones = 0"),
            ("c", "ciclo", "while b − a >= tolerancia"),
            ("pm", "proc", "m = (a + b) / 2"),
            ("dd", "dec", "¿f(m) = m² − 2 > 0?"),
            ("pb", "proc", "b = m\n(la raíz está en [a, m])"),
            ("pa", "proc", "a = m\n(la raíz está en [m, b])"),
            ("pc", "proc", "iteraciones = iteraciones + 1"),
            ("pr", "proc", "raiz = (a + b) / 2"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "pm", "Sí"), ("pm", "dd"),
            ("dd", "pb", "Sí"), ("dd", "pa", "No"), ("pb", "pc"), ("pa", "pc"),
            ("pc", "c", "~"), ("c", "pr", "No"), ("pr", "f"),
        ],
    },
    32: {  # Búsqueda binaria
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "izq = 0\nder = len(ordenada) − 1\nindice = −1"),
            ("c", "ciclo", "while izq <= der\ny todavía no lo encontré"),
            ("pm", "proc", "medio = (izq + der) // 2"),
            ("d1", "dec", "¿ordenada[medio]\n== buscado?"),
            ("p1", "proc", "indice = medio"),
            ("d2", "dec", "¿ordenada[medio]\n< buscado?"),
            ("p2", "proc", "izq = medio + 1\n(busco a la derecha)"),
            ("p3", "proc", "der = medio − 1\n(busco a la izquierda)"),
            ("f", "fin", "Fin: indice vale −1\nsi no estaba"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c"), ("c", "pm", "Sí"), ("pm", "d1"),
            ("d1", "p1", "Sí"), ("d1", "d2", "No"),
            ("d2", "p2", "Sí"), ("d2", "p3", "No"),
            ("p1", "c", "~"), ("p2", "c", "~"), ("p3", "c", "~"),
            ("c", "f", "No"),
        ],
    },
    35: {  # Primos menores que 100
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "primos = [ ]"),
            ("c1", "ciclo", "for n in range(2, 100)\n¿quedan candidatos?"),
            ("p1", "proc", "es_primo = True\nd = 2"),
            ("c2", "ciclo", "while d · d <= n"),
            ("dd", "dec", "¿n % d == 0?"),
            ("pf", "proc", "es_primo = False\nbreak"),
            ("pd", "proc", "d = d + 1"),
            ("dp", "dec", "¿es_primo?"),
            ("pa", "proc", "primos.append(n)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"), ("c1", "p1", "Sí"), ("p1", "c2"),
            ("c2", "dd", "Sí"), ("dd", "pf", "Sí"), ("dd", "pd", "No"), ("pd", "c2", "~"),
            ("c2", "dp", "No"), ("pf", "dp", "corta el while"),
            ("dp", "pa", "Sí"), ("dp", "c1", "~No"), ("pa", "c1", "~siguiente n"),
            ("c1", "f", "No"),
        ],
    },
    36: {  # Criba de Eratóstenes
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "marcas = [True] × (N + 1)\nmarcas[0] = marcas[1] = False\np = 2"),
            ("c1", "ciclo", "while p · p <= N"),
            ("dm", "dec", "¿marcas[p]?\n(p es primo)"),
            ("c2", "ciclo", "for multiplo in\nrange(p·p, N + 1, p)"),
            ("pm", "proc", "marcas[multiplo] = False"),
            ("pp", "proc", "p = p + 1"),
            ("pr", "proc", "primos = las posiciones k\ncon marcas[k] == True"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"), ("c1", "dm", "Sí"),
            ("dm", "c2", "Sí"), ("dm", "pp", "No"),
            ("c2", "pm", "Sí"), ("pm", "c2", "~"), ("c2", "pp", "No (terminé\nsus múltiplos)"),
            ("pp", "c1", "~"),
            ("c1", "pr", "No"), ("pr", "f"),
        ],
    },
    38: {  # Ternas pitagóricas
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "ternas = [ ]"),
            ("c1", "ciclo", "for a in range(1, 31)"),
            ("c2", "ciclo", "for b in range(a + 1, 31)"),
            ("c3", "ciclo", "for c in range(b + 1, 31)"),
            ("dd", "dec", "¿a² + b² == c²?"),
            ("pa", "proc", "ternas.append([a, b, c])"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"),
            ("c1", "c2", "Sí"), ("c2", "c3", "Sí"), ("c3", "dd", "Sí"),
            ("dd", "pa", "Sí"), ("dd", "c3", "~No"), ("pa", "c3", "~"),
            ("c3", "c2", "~No: siguiente b"), ("c2", "c1", "~No: siguiente a"),
            ("c1", "f", "No"),
        ],
    },
    41: {  # Producto de matrices
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "P = [ ]"),
            ("c1", "ciclo", "for i in range(filas de A)"),
            ("p1", "proc", "fila = [ ]"),
            ("c2", "ciclo", "for j in range(columnas de B)"),
            ("p2", "proc", "s = 0"),
            ("c3", "ciclo", "for k in range(columnas de A)"),
            ("p3", "proc", "s = s + A[i][k] · B[k][j]"),
            ("p4", "proc", "fila.append(s)"),
            ("p5", "proc", "P.append(fila)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"), ("c1", "p1", "Sí"), ("p1", "c2"),
            ("c2", "p2", "Sí"), ("p2", "c3"), ("c3", "p3", "Sí"), ("p3", "c3", "~"),
            ("c3", "p4", "No"), ("p4", "c2", "~"),
            ("c2", "p5", "No"), ("p5", "c1", "~"),
            ("c1", "f", "No"),
        ],
    },
    42: {  # Triángulo de Pascal
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "pascal = [[1]]"),
            ("c1", "ciclo", "for i in range(1, n)\n¿faltan filas?"),
            ("p1", "proc", "anterior = pascal[-1]\nfila = [1]"),
            ("c2", "ciclo", "for j in range(1, i)\n¿faltan elementos interiores?"),
            ("p2", "proc", "fila.append(anterior[j−1] + anterior[j])"),
            ("p3", "proc", "fila.append(1)\npascal.append(fila)"),
            ("f", "fin", "Fin"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"), ("c1", "p1", "Sí"), ("p1", "c2"),
            ("c2", "p2", "Sí"), ("p2", "c2", "~"),
            ("c2", "p3", "No"), ("p3", "c1", "~"),
            ("c1", "f", "No"),
        ],
    },
    43: {  # Burbuja
        "nodos": [
            ("i", "inicio", "Inicio"),
            ("p0", "proc", "intercambios = 0\nhubo_cambio = True"),
            ("c1", "ciclo", "while hubo_cambio"),
            ("p1", "proc", "hubo_cambio = False\n(empieza una pasada)"),
            ("c2", "ciclo", "for i in range(len(numeros) − 1)"),
            ("dd", "dec", "¿numeros[i] > numeros[i+1]?"),
            ("ps", "proc", "intercambiar numeros[i] y numeros[i+1]\nintercambios = intercambios + 1\nhubo_cambio = True"),
            ("f", "fin", "Fin: la lista está ordenada"),
        ],
        "flechas": [
            ("i", "p0"), ("p0", "c1"), ("c1", "p1", "Sí"), ("p1", "c2"),
            ("c2", "dd", "Sí"), ("dd", "ps", "Sí"), ("dd", "c2", "~No"), ("ps", "c2", "~"),
            ("c2", "c1", "~No: terminó la pasada"),
            ("c1", "f", "No"),
        ],
    },
}


# --------------------------------------------------------------------------------------
# Generación
# --------------------------------------------------------------------------------------
def _esc(texto: str) -> str:
    return texto.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")


def a_dot(diagrama: dict) -> str:
    tipos = {nid: tipo for nid, tipo, _ in diagrama["nodos"]}
    flechas = [(f[0], f[1], f[2] if len(f) > 2 else "") for f in diagrama["flechas"]]

    lineas = [
        "digraph G {",
        f'  graph [rankdir=TB, nodesep=0.45, ranksep=0.4, pad=0.25, bgcolor="white", '
        f'fontname="{FUENTE}"];',
        f'  node [fontname="{FUENTE}", fontsize=12, margin="0.15,0.06", penwidth=1.3];',
        f'  edge [fontname="{FUENTE}", fontsize=11, color="#555555", arrowsize=0.7, penwidth=1.2];',
    ]
    for nid, tipo, texto in diagrama["nodos"]:
        lineas.append(f'  {nid} [label="{_esc(texto)}", {ESTILOS[tipo]}];')

    for desde, hasta, etiqueta in flechas:
        attrs = []
        vuelta = etiqueta.startswith("~")
        if vuelta:
            etiqueta = etiqueta[1:]
            attrs += ['style="dashed"', 'color="#8E44AD"']
        elif tipos[desde] == "ciclo" and etiqueta.startswith("No"):
            attrs.append("tailport=e")  # salida del ciclo por la derecha
        if etiqueta:
            color = (COLOR_SI if etiqueta.startswith("Sí")
                     else COLOR_NO if etiqueta.startswith("No") else "#555555")
            attrs += [f'label=" {_esc(etiqueta)} "', f'fontcolor="{color}"']
        lineas.append(f"  {desde} -> {hasta} [{', '.join(attrs)}];")

    # Lo que sigue a un ciclo se dibuja debajo de todo su cuerpo: flechas invisibles
    # desde cada nodo que vuelve al ciclo hacia el nodo de salida del ciclo.
    for ciclo in [n for n, t in tipos.items() if t == "ciclo"]:
        cuerpo = [d for d, h, e in flechas if h == ciclo and e.startswith("~")]
        salidas = [h for d, h, e in flechas if d == ciclo and e.startswith("No")]
        for s in salidas:
            for nodo in cuerpo:
                if nodo != s:
                    lineas.append(f"  {nodo} -> {s} [style=invis];")
    # El "Fin" siempre abajo de todo.
    fines = [n for n, t in tipos.items() if t == "fin"]
    if fines:
        lineas.append(f"  {{rank=sink; {'; '.join(fines)}}}")
    lineas.append("}")
    return "\n".join(lineas)


def _buscar_dot() -> str:
    dot = shutil.which("dot")
    if dot:
        return dot
    candidato = Path(r"C:\Program Files\Graphviz\bin\dot.exe")
    if candidato.exists():
        return str(candidato)
    sys.exit("No encontré Graphviz ('dot'). Instalalo con: winget install Graphviz.Graphviz")


def renderizar(dot_exe: str, fuente_dot: str, destino: Path) -> bytes:
    subprocess.run([dot_exe, "-Tpng", f"-Gdpi={DPI}", "-o", str(destino)],
                   input=fuente_dot.encode("utf-8"), check=True)
    try:  # opcional: con Pillow, paleta de 64 colores -> PNG mucho más liviano
        from PIL import Image
        with Image.open(destino) as img:
            reducida = img.convert("RGB").quantize(colors=64)
        reducida.save(destino, optimize=True)
    except ImportError:
        pass
    return destino.read_bytes()


def celda_diagrama(num: int, png: bytes, desplegado: bool) -> dict:
    nombre = f"ejercicio_{num:02d}.png"
    abre = "<details open>" if desplegado else "<details>"
    resumen = ("📊 Diagrama de flujo" if desplegado
               else "🔍 <b>Pista:</b> ver diagrama de flujo (abrilo solo si te trabás)")
    return {
        "attachments": {nombre: {"image/png": base64.b64encode(png).decode("ascii")}},
        "cell_type": "markdown",
        "id": f"diagrama-ej{num:02d}",
        "metadata": {"tags": [ETIQUETA_CELDA]},
        "source": [
            f"{abre}\n",
            f"<summary>{resumen}</summary>\n",
            "\n",
            f"![Diagrama de flujo del ejercicio {num}](attachment:{nombre})\n",
            "\n",
            "</details>",
        ],
    }


def es_celda_diagrama(celda: dict) -> bool:
    return ETIQUETA_CELDA in celda.get("metadata", {}).get("tags", [])


def insertar(ruta: Path, imagenes: dict, desplegado: bool) -> int:
    texto = ruta.read_text(encoding="utf-8")
    nb = json.loads(texto)
    celdas = [c for c in nb["cells"] if not es_celda_diagrama(c)]  # limpiar los anteriores
    nuevas, insertados = [], 0
    for celda in celdas:
        nuevas.append(celda)
        if celda["cell_type"] != "markdown":
            continue
        m = re.match(r"###\s.*Ejercicio (\d+)\b", "".join(celda["source"]))
        if m and int(m.group(1)) in imagenes:
            num = int(m.group(1))
            nuevas.append(celda_diagrama(num, imagenes[num], desplegado))
            insertados += 1
    nb["cells"] = nuevas
    # Respetar el fin de línea que ya tenía el archivo (CRLF o LF) para no ensuciar el diff.
    fin_linea = "\r\n" if b"\r\n" in ruta.read_bytes()[:200] else "\n"
    ruta.write_text(json.dumps(nb, indent=1, ensure_ascii=False), encoding="utf-8",
                    newline=fin_linea)
    return insertados


def main() -> None:
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except AttributeError:
        pass
    dot_exe = _buscar_dot()
    salida_png = "--png" in sys.argv  # guarda también los PNG en herramientas/png/ para revisarlos
    imagenes = {}
    with tempfile.TemporaryDirectory() as tmp:
        for num, diagrama in sorted(DIAGRAMAS.items()):
            destino = Path(tmp) / f"ejercicio_{num:02d}.png"
            imagenes[num] = renderizar(dot_exe, a_dot(diagrama), destino)
            if salida_png:
                carpeta = Path(__file__).parent / "png"
                carpeta.mkdir(exist_ok=True)
                shutil.copyfile(destino, carpeta / destino.name)
    for ruta, desplegado in NOTEBOOKS.items():
        n = insertar(ruta, imagenes, desplegado)
        print(f"{ruta.name}: {n} diagramas")


if __name__ == "__main__":
    main()
