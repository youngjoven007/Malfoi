#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
dxf_a_pdf_1a1.py
================
Convierte un patrón DXF de Kulpem en PDF multipágina a escala 1:1, listo para
imprimir, recortar y pegar en casa (1 PDF por pieza).

Funcionamiento
--------------
1. Lee el DXF con ``ezdxf`` y separa las piezas:
   * CONTORNO principal  -> capa 1 (POLYLINE / LWPOLYLINE cerradas)
   * LÍNEAS INTERNAS y PIQUETES -> capas 2 y 3
   * MARCAS (hilo, taladros) -> capa 8
   * TEXTOS (nombre y cantidad) -> capas 5 y 6
2. Agrupa cada elemento (línea, círculo, texto...) con la pieza cuyo polígono
   le queda más próximo usando ``shapely`` (distancia 0 si está dentro).
3. Divide el bounding box de cada pieza en hojas con margen seguro y solape.
4. Dibuja con ``reportlab`` en puntos PDF exactos (1 mm = 72/25.4 pt), de modo
   que 1 mm de patrón = 1 mm de papel (escala 1:1 real, sin escalado del driver).

Cada hoja incluye:
   * cruces de registro en las 4 esquinas del área útil,
   * etiqueta de fila/columna + nombre de pieza (ej. ``ESPALDA - F1-C2``),
   * pie de página con formato, solape e instrucción de impresión.

En la primera hoja de cada pieza se agrega además un cuadrado de calibración de
50 x 50 mm (5 x 5 cm) para verificar la escala antes de cortar.

Uso
---
    python scripts/dxf_a_pdf_1a1.py <patron.dxf> [opciones]

Ejemplos
--------
    # Genera Carta y A4 en reportes/impresion-1a1/<nombre-dxf>/carta|a4/
    python scripts/dxf_a_pdf_1a1.py patrones-dxf/modificados/00/00-capa-impermeable-v1.dxf

    # Sólo Carta, en una carpeta concreta
    python scripts/dxf_a_pdf_1a1.py mi-patron.dxf -f carta -o reportes/impresion-1a1/mi-patron

Notas
-----
* El script NUNCA modifica el DXF de entrada (sólo lo lee).
* Las unidades del DXF se asumen en milímetros ($INSUNITS = 4). Si el archivo
  declara otra unidad se advierte por consola.
"""

from __future__ import annotations

import argparse
import math
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable, Sequence

# --------------------------------------------------------------------------- #
# Dependencias
# --------------------------------------------------------------------------- #
try:
    import ezdxf
    from ezdxf import path as ezpath
except ImportError:  # pragma: no cover
    sys.exit("ERROR: falta ezdxf.  Instalar con:  python -m pip install ezdxf")

try:
    from shapely.geometry import LineString, Point, Polygon, box
    from shapely.ops import unary_union
    from shapely.validation import make_valid
except ImportError:  # pragma: no cover
    sys.exit("ERROR: falta shapely.  Instalar con:  python -m pip install shapely")

try:
    from reportlab.lib.colors import Color, black
    from reportlab.pdfgen import canvas as pdfcanvas
except ImportError:  # pragma: no cover
    sys.exit("ERROR: falta reportlab.  Instalar con:  python -m pip install reportlab")


# --------------------------------------------------------------------------- #
# Constantes de trabajo
# --------------------------------------------------------------------------- #
MM_A_PT = 72.0 / 25.4  # 1 mm = 2.834645669 pt  (escala 1:1 exacta)

FORMATOS: dict[str, tuple[float, float]] = {
    # nombre: (ancho_mm, alto_mm)
    "carta": (215.9, 279.4),  # 8.5 x 11 in
    "a4": (210.0, 297.0),
}

CAPAS_CONTORNO = {"1"}
CAPAS_INTERNAS = {"2", "3"}
CAPAS_MARCAS = {"8"}
CAPAS_TEXTO = {"5", "6"}

# Espesores de línea en puntos PDF
LW_CONTORNO = 0.70
LW_INTERNA = 0.35
LW_MARCA = 0.35
LW_REGISTRO = 0.50
LW_MARCO = 0.25

GRIS = Color(0.45, 0.45, 0.45)
GRIS_CLARO = Color(0.70, 0.70, 0.70)

# Tolerancia (mm) para cerrar contornos cuyos extremos no coinciden exactamente
TOL_CIERRE = 0.05
# Distancia de aplanado (mm) para curvas/arcos al convertir a polilínea
TOL_APLANADO = 0.05
# Distancia máxima (mm) para considerar válida la asignación de un elemento
DIST_MAX_ASIGNACION = 60.0


# --------------------------------------------------------------------------- #
# Estructuras de datos
# --------------------------------------------------------------------------- #
@dataclass
class TextoDXF:
    x: float
    y: float
    texto: str
    alto: float
    rotacion: float
    negrita: bool


@dataclass
class Pieza:
    """Una pieza del patrón con sus elementos ya asignados."""

    nombre: str
    cantidad: str
    capa_origen: str
    poligono: Polygon
    contornos: list[list[tuple[float, float]]] = field(default_factory=list)
    internas: list[list[tuple[float, float]]] = field(default_factory=list)
    marcas: list[list[tuple[float, float]]] = field(default_factory=list)
    textos: list[TextoDXF] = field(default_factory=list)
    bbox: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0)

    # --- medidas derivadas -------------------------------------------------
    @property
    def ancho(self) -> float:
        return self.bbox[2] - self.bbox[0]

    @property
    def alto(self) -> float:
        return self.bbox[3] - self.bbox[1]

    @property
    def area(self) -> float:
        return float(self.poligono.area)


@dataclass
class Hoja:
    """Una hoja (tile) del mosaico de impresión."""

    fila: int  # 1 = fila inferior
    columna: int  # 1 = columna izquierda
    x0: float  # esquina inferior izquierda en coordenadas del patrón (mm)
    y0: float


# --------------------------------------------------------------------------- #
# Utilidades generales
# --------------------------------------------------------------------------- #
def slug(texto: str) -> str:
    """Convierte un nombre en un identificador apto para nombre de archivo."""
    sin_tildes = (
        unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode("ascii")
    )
    limpio = re.sub(r"[^a-zA-Z0-9]+", "-", sin_tildes).strip("-").lower()
    return limpio or "pieza"


def aplanar_entidad(entidad) -> list[list[tuple[float, float]]]:
    """
    Convierte una entidad DXF (POLYLINE, LINE, CIRCLE, ARC, SPLINE, LWPOLYLINE)
    en una o varias polilíneas de puntos (x, y) en mm.
    """
    subrutas: list[list[tuple[float, float]]] = []
    try:
        camino = ezpath.make_path(entidad)
    except Exception:
        camino = None

    if camino is not None:
        actual: list[tuple[float, float]] = []
        for v in camino.flattening(TOL_APLANADO):
            actual.append((float(v.x), float(v.y)))
        if len(actual) > 1:
            subrutas.append(actual)
        return subrutas

    tipo = entidad.dxftype()
    if tipo == "LINE":
        s, e = entidad.dxf.start, entidad.dxf.end
        subrutas.append([(float(s.x), float(s.y)), (float(e.x), float(e.y))])
    return subrutas


def geometria_shapely(puntos: Sequence[tuple[float, float]], cerrada: bool):
    if len(puntos) < 2:
        return None
    if cerrada and len(puntos) >= 3:
        try:
            pol = Polygon(puntos)
            if not pol.is_valid:
                pol = make_valid(pol)
            return pol
        except Exception:
            return LineString(puntos)
    return LineString(puntos)


def normalizar_poligono(puntos: Sequence[tuple[float, float]]) -> Polygon:
    """Polígono válido (a prueba de autointersecciones) para agrupar piezas."""
    pol = Polygon(puntos)
    if not pol.is_valid:
        pol = make_valid(pol)
    if pol.geom_type == "MultiPolygon":
        pol = max(pol.geoms, key=lambda g: g.area)
    if pol.geom_type != "Polygon":
        pol = pol.convex_hull
    if pol.is_empty:
        pol = Polygon(puntos).convex_hull
    return pol


def formatear_mm(valor: float) -> str:
    return f"{valor:.1f} mm".replace(".", ",")


# --------------------------------------------------------------------------- #
# Lectura y agrupación del DXF
# --------------------------------------------------------------------------- #
def leer_dxf(ruta: Path) -> tuple[object, object]:
    doc = ezdxf.readfile(str(ruta))
    return doc, doc.modelspace()


def extraer_piezas(msp, verbose: bool = True) -> list[Pieza]:
    """Lee el modelspace y arma las piezas agrupando por proximidad."""
    piezas: list[Pieza] = []
    pendientes: list[tuple[str, object]] = []  # (capa, entidad) sin asignar

    for ent in msp:
        capa = ent.dxf.layer
        es_texto = ent.dxftype() in ("TEXT", "MTEXT")
        if es_texto:
            pendientes.append((capa, ent))
            continue

        if capa in CAPAS_CONTORNO and ent.dxftype() in ("POLYLINE", "LWPOLYLINE"):
            subrutas = aplanar_entidad(ent)
            if not subrutas:
                continue
            # El contorno principal siempre se trata como área cerrada: los DXF
            # de moldería repiten el primer vértice al final.
            pol = normalizar_poligono(subrutas[0])
            piezas.append(
                Pieza(
                    nombre="",
                    cantidad="",
                    capa_origen=capa,
                    poligono=pol,
                    contornos=subrutas,
                    bbox=(
                        min(p[0] for p in subrutas[0]),
                        min(p[1] for p in subrutas[0]),
                        max(p[0] for p in subrutas[0]),
                        max(p[1] for p in subrutas[0]),
                    ),
                )
            )
        else:
            pendientes.append((capa, ent))

    if not piezas:
        raise ValueError(
            "No se encontró ninguna POLYLINE principal en las capas "
            f"{sorted(CAPAS_CONTORNO)}."
        )

    # --- Asignación por pieza más próxima ---------------------------------
    for capa, ent in pendientes:
        es_texto = ent.dxftype() in ("TEXT", "MTEXT")
        if es_texto:
            ins = ent.dxf.insert
            geom = Point(float(ins.x), float(ins.y))
            feats: list[list[tuple[float, float]]] = []
        else:
            feats = aplanar_entidad(ent)
            geoms = [g for g in (geometria_shapely(f, False) for f in feats) if g is not None]
            if not geoms:
                continue
            geom = unary_union(geoms)

        mejor, mejor_d = None, math.inf
        for pz in piezas:
            try:
                d = float(pz.poligono.distance(geom))
            except Exception:
                continue
            if d < mejor_d:
                mejor, mejor_d = pz, d
        if mejor is None:
            continue
        if mejor_d > DIST_MAX_ASIGNACION and verbose:
            print(
                f"  ! elemento de capa {capa} a {mejor_d:.1f} mm de la pieza más "
                f"cercana; se asigna igualmente."
            )

        if es_texto:
            if capa in CAPAS_TEXTO:
                texto = ent.dxf.text if ent.dxftype() == "TEXT" else ent.text
                alto = getattr(ent.dxf, "height", None) or 2.5
                mejor.textos.append(
                    TextoDXF(
                        x=float(ent.dxf.insert.x),
                        y=float(ent.dxf.insert.y),
                        texto=texto,
                        alto=float(alto),
                        rotacion=float(getattr(ent.dxf, "rotation", 0.0) or 0.0),
                        negrita=capa == "5",
                    )
                )
            continue

        destino = (
            "internas"
            if capa in CAPAS_INTERNAS
            else "marcas"
            if capa in CAPAS_MARCAS
            else None
        )
        if destino == "internas":
            mejor.internas.extend(feats)
        elif destino == "marcas":
            mejor.marcas.extend(feats)
        # capas no previstas: se ignoran (aviso)
        elif verbose and capa not in CAPAS_TEXTO:
            print(f"  ! capa {capa} no mapeada; se omite {ent.dxftype()}.")

    # --- Nombre y cantidad por pieza (texto más próximo al centroide) ------
    for pz in piezas:
        c = pz.poligono.representative_point()
        textos = sorted(pz.textos, key=lambda t: math.hypot(t.x - c.x, t.y - c.y))
        nombre = next((t for t in textos if t.negrita), None)
        cantidad = next((t for t in textos if not t.negrita), None)
        pz.nombre = (nombre.texto if nombre else "PIEZA").strip()
        pz.cantidad = (cantidad.texto if cantidad else "").strip()

    # Orden estable: piezas grandes primero
    piezas.sort(key=lambda p: (-p.area, p.nombre))
    _renumerar_sin_nombre(piezas)
    return piezas


def _extremos_casi_juntos(puntos: Sequence[tuple[float, float]]) -> bool:
    if len(puntos) < 3:
        return False
    return math.hypot(puntos[0][0] - puntos[-1][0], puntos[0][1] - puntos[-1][1]) <= TOL_CIERRE


def _renumerar_sin_nombre(piezas: list[Pieza]) -> None:
    vistos: dict[str, int] = {}
    for pz in piezas:
        base = pz.nombre or "PIEZA"
        vistos[base] = vistos.get(base, 0) + 1
        if vistos[base] > 1:
            pz.nombre = f"{base} {vistos[base]}"


# --------------------------------------------------------------------------- #
# Mosaico (tiling)
# --------------------------------------------------------------------------- #
def calcular_hojas(
    pieza: Pieza,
    ancho_hoja: float,
    alto_hoja: float,
    margen: float,
    solape: float,
) -> tuple[list[Hoja], float, float, int, int]:
    """Devuelve (hojas, ancho_util, alto_util, n_columnas, n_filas)."""
    ancho_util = ancho_hoja - 2 * margen
    alto_util = alto_hoja - 2 * margen
    paso_x = ancho_util - solape
    paso_y = alto_util - solape
    if paso_x <= 0 or paso_y <= 0:
        raise ValueError("El margen/solape no dejan área útil suficiente.")

    minx, miny, maxx, maxy = pieza.bbox
    ancho, alto = maxx - minx, maxy - miny

    n_col = _n_hojas(ancho, ancho_util, paso_x)
    n_fil = _n_hojas(alto, alto_util, paso_y)

    # Origen de cada columna/fila: el solape se reparte de forma uniforme, de
    # modo que el último tile termina justo en el borde de la pieza (sin papel
    # desperdiciado) y todas las uniones tienen el mismo ancho de solape.
    paso_x_real = (ancho - ancho_util) / (n_col - 1) if n_col > 1 else 0.0
    paso_y_real = (alto - alto_util) / (n_fil - 1) if n_fil > 1 else 0.0
    xs = [minx + i * paso_x_real for i in range(n_col)]
    ys = [miny + j * paso_y_real for j in range(n_fil)]

    # El solape efectivo nunca debe quedar por debajo del mínimo pedido
    solape_x = ancho_util - paso_x_real
    solape_y = alto_util - paso_y_real
    assert n_col == 1 or solape_x >= solape - 1e-6, "solape horizontal insuficiente"
    assert n_fil == 1 or solape_y >= solape - 1e-6, "solape vertical insuficiente"

    hojas: list[Hoja] = []
    for j in range(n_fil):  # fila 1 = abajo
        for i in range(n_col):
            hojas.append(Hoja(fila=j + 1, columna=i + 1, x0=xs[i], y0=ys[j]))
    return hojas, ancho_util, alto_util, n_col, n_fil


def _n_hojas(medida: float, util: float, paso: float) -> int:
    if medida <= util + 1e-9:
        return 1
    return 1 + int(math.ceil((medida - util) / paso - 1e-9))


# --------------------------------------------------------------------------- #
# Dibujo PDF
# --------------------------------------------------------------------------- #
class Dibujante:
    """Encapsula la conversión mm -> pt y el dibujo de cada hoja."""

    def __init__(
        self,
        pieza: Pieza,
        formato: str,
        margen: float,
        solape: float,
        n_hojas: int,
        ancho_util: float,
        alto_util: float,
    ) -> None:
        self.pieza = pieza
        self.formato = formato
        self.ancho_hoja, self.alto_hoja = FORMATOS[formato]
        self.margen = margen
        self.solape = solape
        self.n_hojas = n_hojas
        self.ancho_util = ancho_util
        self.alto_util = alto_util
        self._geom_pieza = self._preparar_geometria()

    # -- preparación -------------------------------------------------------
    def _preparar_geometria(self):
        """Unión de *trazos* de la pieza (no áreas) para medir tinta real."""
        partes = []
        for pts in self.pieza.contornos:
            if len(pts) >= 2:
                partes.append(LineString(pts))
        for pts in self.pieza.internas + self.pieza.marcas:
            if len(pts) >= 2:
                partes.append(LineString(pts))
        for t in self.pieza.textos:
            partes.append(LineString([(t.x, t.y), (t.x + t.alto, t.y)]))
        return unary_union(partes) if partes else None

    # -- conversión de coordenadas ----------------------------------------
    def _pt(self, x_mm: float, y_mm: float, hoja: Hoja) -> tuple[float, float]:
        return (
            (self.margen + (x_mm - hoja.x0)) * MM_A_PT,
            (self.margen + (y_mm - hoja.y0)) * MM_A_PT,
        )

    # -- primitivas --------------------------------------------------------
    @staticmethod
    def _polilinea(c, puntos_pt, cerrada: bool = False) -> None:
        if len(puntos_pt) < 2:
            return
        p = c.beginPath()
        p.moveTo(*puntos_pt[0])
        for xy in puntos_pt[1:]:
            p.lineTo(*xy)
        if cerrada:
            p.close()
        c.drawPath(p, stroke=1, fill=0)

    def _texto(
        self,
        c,
        texto: str,
        x_mm: float,
        y_mm: float,
        alto_mm: float,
        rotacion: float,
        hoja: Hoja,
        negrita: bool,
        color=black,
    ) -> None:
        if not texto.strip():
            return
        x_pt, y_pt = self._pt(x_mm, y_mm, hoja)
        c.saveState()
        c.translate(x_pt, y_pt)
        if rotacion:
            c.rotate(rotacion)
        c.setFont("Helvetica-Bold" if negrita else "Helvetica", alto_mm * MM_A_PT)
        c.setFillColor(color)
        c.drawString(0, 0, texto)
        c.restoreState()

    # -- hoja completa -----------------------------------------------------
    def dibujar_hoja(self, c, hoja: Hoja, indice: int, primera: bool) -> None:
        c.setLineJoin(1)
        c.setLineCap(0)
        c.setStrokeColor(black)
        c.setFillColor(black)

        self._dibujar_patron(c, hoja)
        self._dibujar_marco(c, hoja)
        self._dibujar_etiqueta(c, hoja, indice)
        if primera:
            self._dibujar_calibracion(c, hoja)

    # -- patrón ------------------------------------------------------------
    def _dibujar_patron(self, c, hoja: Hoja) -> None:
        c.saveState()
        util = c.beginPath()
        util.rect(
            self.margen * MM_A_PT,
            self.margen * MM_A_PT,
            self.ancho_util * MM_A_PT,
            self.alto_util * MM_A_PT,
        )
        c.clipPath(util, stroke=0)

        # líneas internas y piquetes
        c.setLineWidth(LW_INTERNA)
        for pts in self.pieza.internas:
            self._polilinea(c, [self._pt(x, y, hoja) for x, y in pts])

        # marcas (hilo, taladros, círculos)
        c.setLineWidth(LW_MARCA)
        for pts in self.pieza.marcas:
            self._polilinea(c, [self._pt(x, y, hoja) for x, y in pts])

        # contorno
        c.setLineWidth(LW_CONTORNO)
        for pts in self.pieza.contornos:
            cerrada = len(pts) > 2 and _extremos_casi_juntos(pts)
            self._polilinea(
                c, [self._pt(x, y, hoja) for x, y in pts], cerrada=cerrada
            )

        # textos del patrón
        for t in self.pieza.textos:
            self._texto(
                c,
                t.texto,
                t.x,
                t.y,
                t.alto,
                t.rotacion,
                hoja,
                negrita=t.negrita,
            )

        c.restoreState()

    # -- marco, registro y pie --------------------------------------------
    def _dibujar_marco(self, c, hoja: Hoja) -> None:
        m = self.margen
        x0, y0 = m * MM_A_PT, m * MM_A_PT
        x1 = (m + self.ancho_util) * MM_A_PT
        y1 = (m + self.alto_util) * MM_A_PT

        # marco tenue del área útil (guía de recorte)
        c.saveState()
        c.setStrokeColor(GRIS_CLARO)
        c.setLineWidth(LW_MARCO)
        c.setDash(3, 3)
        c.rect(x0, y0, x1 - x0, y1 - y0, stroke=1, fill=0)
        c.restoreState()

        # cruces de registro en las 4 esquinas del área útil
        c.saveState()
        c.setStrokeColor(black)
        c.setLineWidth(LW_REGISTRO)
        brazo = 5.0 * MM_A_PT
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            c.line(cx - brazo, cy, cx + brazo, cy)
            c.line(cx, cy - brazo, cx, cy + brazo)
        c.restoreState()

    def _dibujar_etiqueta(self, c, hoja: Hoja, indice: int) -> None:
        m = self.margen
        # Las cruces de registro ocupan 5 mm a cada lado de la esquina: el texto
        # se corre 8 mm para no chocar con ellas.
        desplaz = 8.0
        etiqueta = f"{self.pieza.nombre} - F{hoja.fila}-C{hoja.columna}"
        # margen superior
        c.saveState()
        c.setFillColor(black)
        c.setFont("Helvetica-Bold", 7.2)
        c.drawString(
            (m + desplaz) * MM_A_PT, (m + self.alto_util + 2.6) * MM_A_PT, etiqueta
        )
        c.setFont("Helvetica", 6.4)
        c.drawRightString(
            (m + self.ancho_util - desplaz) * MM_A_PT,
            (m + self.alto_util + 2.6) * MM_A_PT,
            f"hoja {indice}/{self.n_hojas}  ·  {self.formato.upper()}"
            f"  ·  1:1",
        )

        # margen inferior
        c.setFont("Helvetica", 5.4)
        c.setFillColor(GRIS)
        detalle = (
            f"Escala 1:1  ·  {self.formato.upper()} "
            f"{str(self.ancho_hoja).replace('.', ',')} x "
            f"{str(self.alto_hoja).replace('.', ',')} mm  ·  "
            f"margen {self.margen:g} mm  ·  solape min. {self.solape:g} mm  ·  "
            "imprimir al 100 % (sin ajustar a pagina)"
        )
        c.drawString((m + desplaz) * MM_A_PT, (m - 5.2) * MM_A_PT, detalle)
        c.restoreState()

    # -- calibración -------------------------------------------------------
    def _dibujar_calibracion(self, c, hoja: Hoja) -> None:
        """Cuadrado de 50 x 50 mm en la esquina del área útil con menos tinta."""
        lado = 50.0
        pad = 4.0
        m = self.margen
        libre = self.ancho_util - lado - 2 * pad > 0 and self.alto_util - lado - 2 * pad > 0

        # esquinas candidatas (en mm, relativas al área útil)
        candidatos = [
            (pad, pad),
            (pad, self.alto_util - lado - pad),
            (self.ancho_util - lado - pad, pad),
            (self.ancho_util - lado - pad, self.alto_util - lado - pad),
        ]
        if not libre:
            candidatos = [(max(0, (self.ancho_util - lado) / 2), max(0, (self.alto_util - lado) / 2))]

        mejor, menor_tinta = candidatos[0], math.inf
        if self._geom_pieza is not None:
            for cx, cy in candidatos:
                caja = box(
                    hoja.x0 + cx, hoja.y0 + cy,
                    hoja.x0 + cx + lado, hoja.y0 + cy + lado,
                )
                try:
                    tinta = float(self._geom_pieza.intersection(caja).length)
                except Exception:
                    tinta = math.inf
                if tinta < menor_tinta:
                    mejor, menor_tinta = (cx, cy), tinta
        cx, cy = mejor

        x0 = (m + cx) * MM_A_PT
        y0 = (m + cy) * MM_A_PT
        s = lado * MM_A_PT

        c.saveState()
        # fondo blanco sólo si la zona está libre (no se oculta patrón)
        if menor_tinta <= 1e-6:
            c.setFillColor(Color(1, 1, 1))
            c.rect(x0, y0, s, s, stroke=0, fill=1)
        c.setStrokeColor(black)
        c.setLineWidth(0.6)
        c.rect(x0, y0, s, s, stroke=1, fill=0)
        # retícula interna de control (5 x 5 cm cuadriculados en 1 cm)
        c.setStrokeColor(GRIS_CLARO)
        c.setLineWidth(0.2)
        c.setDash(2, 2)
        for k in range(1, 5):
            d = k * 10 * MM_A_PT
            c.line(x0 + d, y0, x0 + d, y0 + s)
            c.line(x0, y0 + d, x0 + s, y0 + d)
        c.restoreState()

        # rótulo (con halo blanco para que sea legible sobre el patrón)
        self._texto_halo(c, "50 x 50 mm", x0 + s / 2, y0 + s / 2 + 1.2,
                         "Helvetica-Bold", 6.0)
        self._texto_halo(c, "si no mide 5 x 5 cm, revisar escala",
                         x0 + s / 2, y0 + s / 2 - 2.4, "Helvetica", 4.6)

    @staticmethod
    def _texto_halo(c, txt: str, cx: float, cy: float, font: str, size: float) -> None:
        """Texto centrado con halo blanco para que se lea sobre el patrón."""
        x = cx - c.stringWidth(txt, font, size) / 2
        d = size * 0.10
        c.saveState()
        c.setFont(font, size)
        c.setFillColor(Color(1, 1, 1))
        for dx, dy in (
            (-d, 0), (d, 0), (0, -d), (0, d),
            (-d, -d), (d, d), (-d, d), (d, -d),
        ):
            c.drawString(x + dx, cy + dy, txt)
        c.setFillColor(black)
        c.drawString(x, cy, txt)
        c.restoreState()


# --------------------------------------------------------------------------- #
# Generación de un formato
# --------------------------------------------------------------------------- #
def generar_formato(
    piezas: Sequence[Pieza],
    formato: str,
    carpeta: Path,
    margen: float,
    solape: float,
    solo: str | None,
    verbose: bool = True,
) -> list[tuple[str, int]]:
    """Genera un PDF por pieza en `carpeta`. Devuelve [(archivo, n_hojas)]."""
    carpeta.mkdir(parents=True, exist_ok=True)
    resumen: list[tuple[str, int]] = []

    for idx, pieza in enumerate(piezas, start=1):
        if solo and solo.lower() not in pieza.nombre.lower():
            continue
        hojas, ancho_util, alto_util, n_col, n_fil = calcular_hojas(
            pieza, *FORMATOS[formato], margen, solape
        )
        dib = Dibujante(
            pieza, formato, margen, solape, len(hojas), ancho_util, alto_util
        )

        nombre_archivo = f"{idx:02d}-{slug(pieza.nombre)}-{formato}.pdf"
        destino = carpeta / nombre_archivo

        ancho_pt = FORMATOS[formato][0] * MM_A_PT
        alto_pt = FORMATOS[formato][1] * MM_A_PT
        c = pdfcanvas.Canvas(
            str(destino),
            pagesize=(ancho_pt, alto_pt),
            pageCompression=1,
            invariant=0,
        )
        c.setTitle(f"{pieza.nombre} - escala 1:1 - {formato.upper()}")
        c.setAuthor("Kulpem - Diseño y Patronaje")
        c.setSubject(
            f"Patrón imprimible 1:1 ({formato.upper()}), {len(hojas)} hoja(s)"
        )
        c.setCreator("dxf_a_pdf_1a1.py")

        for n, hoja in enumerate(hojas, start=1):
            dib.dibujar_hoja(c, hoja, n, primera=(n == 1))
            c.showPage()
        c.save()

        resumen.append((nombre_archivo, len(hojas)))
        if verbose:
            print(
                f"  [ok] {nombre_archivo:52s} {len(hojas):3d} hoja(s)  "
                f"({n_col} col x {n_fil} fil)  "
                f"pieza {formatear_mm(pieza.ancho)} x {formatear_mm(pieza.alto)}"
            )
    return resumen


def escribir_indice(
    carpeta: Path, formato: str, resumen: Sequence[tuple[str, int]], margen: float, solape: float
) -> None:
    total = sum(n for _, n in resumen)
    lineas = [
        f"# Impresión 1:1 — {formato.upper()}",
        "",
        f"- Hoja: {FORMATOS[formato][0]:g} × {FORMATOS[formato][1]:g} mm",
        f"- Margen seguro: {margen:g} mm · Solape mínimo: {solape:g} mm",
        "- Escala: 1:1 exacta (1 mm = 72/25.4 pt)",
        f"- Archivos: {len(resumen)} · Hojas totales: {total}",
        "",
        "| Archivo | Hojas |",
        "| --- | --- |",
    ]
    lineas += [f"| `{a}` | {n} |" for a, n in resumen]
    lineas += [
        "",
        "Imprimir al 100 % (tamaño real), sin «ajustar a la página».",
        "Verificar el cuadrado de calibración de 50 × 50 mm en la primera hoja",
        "de cada pieza antes de cortar. Al unir hojas, alinear las cruces de",
        "registro de las esquinas y usar la banda de solape (mínimo "
        f"{solape:g} mm; en piezas que apenas exceden la hoja el solape es mayor).",
        "",
        "Orden de hojas: F1 = fila inferior y el número de columna crece hacia",
        "la derecha (C1, C2, ...), igual que se lee el patrón en CAD (y hacia arriba).",
        "",
    ]
    (carpeta / "_indice.md").write_text("\n".join(lineas), encoding="utf-8")


# --------------------------------------------------------------------------- #
# CLI
# --------------------------------------------------------------------------- #
def main(argv: Iterable[str] | None = None) -> int:
    ap = argparse.ArgumentParser(
        description=(
            "Convierte un DXF de patrón en PDF multipágina a escala 1:1 "
            "(1 PDF por pieza)."
        )
    )
    ap.add_argument("dxf", type=Path, help="Archivo .dxf de entrada (no se modifica)")
    ap.add_argument(
        "-o",
        "--salida",
        type=Path,
        default=None,
        help=(
            "Carpeta de salida. Por defecto: "
            "reportes/impresion-1a1/<nombre-dxf>/"
        ),
    )
    ap.add_argument(
        "-f",
        "--formato",
        choices=sorted(FORMATOS) + ["ambos"],
        default="ambos",
        help="Formato de hoja (por defecto: ambos)",
    )
    ap.add_argument("--margen", type=float, default=10.0, help="Margen seguro en mm (10)")
    ap.add_argument("--solape", type=float, default=10.0, help="Solape entre hojas en mm (10)")
    ap.add_argument("--pieza", default=None, help="Filtrar piezas por texto del nombre")
    ap.add_argument("--quiet", action="store_true", help="Sin mensajes de progreso")
    args = ap.parse_args(list(argv) if argv is not None else None)

    ruta = args.dxf
    if not ruta.is_file():
        print(f"ERROR: no existe el archivo {ruta}", file=sys.stderr)
        return 2

    verbose = not args.quiet
    if verbose:
        print(f"Leyendo {ruta}")

    doc, msp = leer_dxf(ruta)
    unidades = doc.header.get("$INSUNITS", 0)
    if unidades not in (0, 4) and verbose:
        print(
            f"  ! $INSUNITS = {unidades} (no es 4=mm). Se asume milímetros igualmente."
        )

    piezas = extraer_piezas(msp, verbose=verbose)
    if verbose:
        print(f"Piezas detectadas: {len(piezas)}")
        for pz in piezas:
            print(
                f"  - {pz.nombre:<32s} {formatear_mm(pz.ancho)} x "
                f"{formatear_mm(pz.alto)}  "
                f"({len(pz.internas)} líneas, {len(pz.marcas)} marcas, "
                f"{len(pz.textos)} textos)  cantidad: {pz.cantidad or '-'}"
            )

    base = args.salida or (Path("reportes") / "impresion-1a1" / ruta.stem)
    formatos = sorted(FORMATOS) if args.formato == "ambos" else [args.formato]

    for fmt in formatos:
        destino = base if args.formato != "ambos" else base / fmt
        if verbose:
            print(f"\nFormato {fmt.upper()} -> {destino}")
        resumen = generar_formato(
            piezas, fmt, destino, args.margen, args.solape, args.pieza, verbose
        )
        if resumen:
            escribir_indice(destino, fmt, resumen, args.margen, args.solape)
        if verbose and resumen:
            print(f"  Total: {len(resumen)} PDF, {sum(n for _, n in resumen)} hojas.")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
