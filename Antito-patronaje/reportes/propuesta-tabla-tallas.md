# Propuesta de tabla de tallas Kulpem — sistema de 3 morfotipos

**Fecha:** 08/12/2026
**Área:** Diseño y Patronaje — KulpemX
**Estado:** ✅ **APROBADA** (08/12/2026) — 14 tallas · Cobertura 100 % del dataset (376/376)
**Unidades:** centímetros (cm) para todas las medidas; kilogramos (kg) para el peso.

---

## 1. Resumen ejecutivo

Se recalcula la tabla de tallas usando la nueva clasificación de **3 morfotipos** definida en `reportes/propuesta-3-morfotipos.md`. El sistema queda en **14 tallas** (dentro del objetivo 12–15), organizadas en **4 líneas**:

| Línea | Códigos | Criterio de asignación (medida primaria) | n | % |
| :--- | :--- | :--- | ---: | ---: |
| **C** — Condrodistrófico | C40, C55 | Lomo (dorso largo) | 13 | 3,5 % |
| **E** — Ectomórfico | E40, E55, E70 | Pecho (tórax profundo) | 52 | 13,8 % |
| **M** — Mesomórfico regular | M40, M55, M70, M85, M100 | Pecho | 213 | 56,6 % |
| **MA** — Mesomórfico ancho | MA45, MA70, MA95, MA110 | Pecho (variante compacta/barrica) | 98 | 26,1 % |
| **Total** | **14 tallas** | | **376** | **100 %** |

**Decisiones clave resueltas:**
- **M92/M100:** la antigua talla alta abierta `M92` (desde 81,5 cm) se reemplaza por **M85 (74–86 cm)** y **M100 (86–104 cm)**. La ambigüedad se resuelve separando a los perros grandes proporcionados (M85) de los gigantes regulares (M100); los gigantes de tórax en barrica van a la línea ancha (MA95/MA110), no a M100.
- **Variantes anchas:** el análisis de ratios **sí justifica** una línea ancha dentro de Mesomórfico. Se crea la línea **MA** con 4 tallas (98 perros, 26,1 %).

---

## 2. Metodología

### 2.1 Datos utilizados
- `../base-marca/morfos/medidas.csv` — 376 registros, 20 columnas (raza, morfotipo, altura, lomo, pecho, cuello, cintura, peso y 12 ratios). Separador `;`, decimal `,`.
- Solo se inspeccionaron encabezados, dtypes, `shape` y `describe()` agregados; nunca se volcó el CSV completo al chat.

### 2.2 Clasificación de 3 morfotipos (verificada)
El CSV ya trae la clasificación de 3 cuerpos aplicada. Se **verificó** contra la regla del reporte:

```
Condrodistrófico  si  Lomo / Altura > 1,3
Ectomórfico       (etiqueta previa, sin cambios)
Mesomórfico       el resto
```

Resultado (coincide exactamente con `propuesta-3-morfotipos.md`):

| Morfotipo | n | % |
| :--- | ---: | ---: |
| Mesomórfico | 311 | 82,7 % |
| Ectomórfico | 52 | 13,8 % |
| Condrodistrófico | 13 | 3,5 % |
| **Total** | **376** | 100 % |

- 0 violaciones: los 13 condro tienen Lomo/Altura en [1,302; 2,000] y ningún Meso/Ecto supera 1,3.
- El registro "Otro" mencionado en el reporte **no está presente** en este CSV (376 filas, todas clasificadas).

### 2.3 Regla de variante ancha (dentro de Mesomórfico)
Se detectó una **bimodalidad clara** en el ratio **RPA = Pecho/Altura**:

| Sub-línea Meso | n | RPA (media ± sd) | RPL (media ± sd) |
| :--- | ---: | ---: | ---: |
| Regular | 213 | **1,209 ± 0,031** | 1,136 ± 0,068 |
| Ancho | 98 | **1,387 ± 0,044** | 1,265 ± 0,085 |

Regla aplicada (reproducible):

```
ancho  si  Pecho/Altura >= 1,34   (gap natural entre 1,31 y 1,37 en el histograma)
```

Resultado: **98 perros ancho (26,1 %)** y **213 regulares (56,6 %)**. El umbral 1,34 separa de forma no solapada los cuerpos "armónicos" (pecho ≈ 1,21× alzada) de los "compactos/de barrica" (pecho ≈ 1,38× alzada), que para un mismo pecho tienen **dorso y patas más cortos** — requieren corte distinto (mismo contorno de pecho, menor largo).

> Nota: esta re-derivación por ratio captura 98 perros, más que los 46 "Endomórficos" históricos del sistema de 4 cuerpos. Es esperable y deseable: el criterio de forma (tórax ≥ 1,34× alzada) es más relevante para el calce que la etiqueta somática previa, e incorpora también perros compactos que el sistema anterior etiquetaba como mesomorfos regulares.

### 2.4 Criterio de tallado (bivariado)
- **Medida primaria:** pecho (M, MA, E) o lomo (C). El número del código es el valor nominal de esa medida.
- **Medida secundaria:** alzada (altura a la cruz).
- Cada talla se define por el **cubo de la medida primaria** `[mín, máx)` contiguo (sin huecos ni solapes). Los rangos de las demás medidas son **bandas óptimas = media ± 1 desviación estándar (SD)** de los perros realmente asignados a esa talla (dispersión real observada, no ratios teóricos). El peso se reporta como rango observado (mín–máx).

### 2.5 Regla de asignación (reproducible)
Para cada perro: filtrar por morfotipo (+ línea regular/ancho si aplica) y asignar a la talla cuyo cubo de la medida primaria contenga el valor. Cobertura resultante: **376/376 (100 %)**.

---

## 3. Tabla de tallas completa

Todas las medidas en **cm**. "Óptimo" = media ± 1 SD de los perros asignados. La medida primaria se muestra como su cubo definitorio (no como banda).

| Código | Morfo / línea | Medida primaria (definitoria) | Alzada (óptimo) | Cuello (óptimo) | Lomo (óptimo) | Pecho (óptimo) | n | % | Peso (obs.) kg |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| C40 | Condrodistrófico | Lomo 31–46 | 23,0–27,6 | 21,8–28,9 | 31–46 | 33,8–43,5 | 6 | 1,60 | 2,4–7,4 |
| C55 | Condrodistrófico | Lomo 46–65 | 27,5–34,1 | 38,5–47,8 | 46–65 | 56,9–70,6 | 7 | 1,86 | 9,7–18,1 |
| E40 | Ectomórfico | Pecho 32–46 | 24,8–34,4 | 24,1–28,6 | 26,5–35,2 | 32–46 | 16 | 4,26 | 1,6–8,6 |
| E55 | Ectomórfico | Pecho 46–60 | 37,5–49,7 | 32,0–38,6 | 39,7–50,7 | 46–60 | 12 | 3,19 | 4,2–39,5 ⚠ |
| E70 | Ectomórfico | Pecho 60–82 | 57,9–73,2 | 44,2–51,9 | 59,7–74,4 | 60–82 | 24 | 6,38 | 17,5–31,4 |
| M40 | Mesomórfico regular | Pecho 28–50 | 29,2–40,3 | 23,7–33,3 | 30,9–41,8 | 28–50 | 34 | 9,04 | 2,6–18,2 |
| M55 | Mesomórfico regular | Pecho 50–62 | 44,9–50,2 | 35,3–40,2 | 47,4–54,8 | 50–62 | 40 | 10,64 | 11,3–26,9 |
| M70 | Mesomórfico regular | Pecho 62–74 | 54,8–60,3 | 42,7–49,1 | 58,4–65,4 | 62–74 | 77 | 20,48 | 19,1–41,5 |
| M85 | Mesomórfico regular | Pecho 74–86 | 61,5–68,2 | 47,6–56,2 | 65,5–73,4 | 74–86 | 55 | 14,63 | 19,4–51,0 |
| M100 | Mesomórfico regular | Pecho 86–104 | 69,1–81,5 | 59,3–75,6 | 70,8–85,5 | 86–104 | 7 | 1,86 | 37,7–86,7 |
| MA45 | Mesomórfico ancho | Pecho 27–50 | 25,1–31,4 | 22,7–27,9 | 26,3–33,6 | 27–50 | 20 | 5,32 | 4,8–11,5 |
| MA70 | Mesomórfico ancho | Pecho 50–85 | 39,4–55,1 | 37,4–56,2 | 41,7–59,2 | 50–85 | 29 | 7,71 | 8,0–42,5 |
| MA95 | Mesomórfico ancho | Pecho 85–100 | 63,5–69,2 | 63,5–69,2 | 68,3–76,5 | 85–100 | 33 | 8,78 | 38,8–75,0 |
| MA110 | Mesomórfico ancho | Pecho 100–120 | 73,0–82,4 | 73,0–82,4 | 78,9–88,7 | 100–120 | 16 | 4,26 | 50,0–107,5 |

> ⚠ El máximo de peso de E55 (39,5 kg) proviene de 2 registros "Poodle Miniatura" con peso implausible (ver §6).

**Cobertura acumulada:** 100 % (376 de 376 perros asignados). **Huecos/solapes:** ninguno; los cubos de cada línea son contiguos `[mín, máx)`.

---

## 4. Justificación de M92/M100 y variantes anchas

### 4.1 M92/M100
La tabla anterior cerraba la línea mesomórfica en `M92` (desde 81,5 cm, **sin límite superior**), mezclando en un solo cubo a perros de pecho 81,5 → 103,2 cm (21,7 cm de salto). La nueva tabla:
- **M85 (74–86 cm, n=55):** perros grandes proporcionados (Pastores, Setters, Retrievers, Boyeros, Schnauzer gigante, etc.).
- **M100 (86–104 cm, n=7):** los gigantes **regulares** (Lobero Irlandés, Dobermann, Mastín Español, Schnauzer Gigante Negro, Terrier Ruso Negro). Masa baja pero real: son el extremo de la distribución (máx pecho regular 103,2 cm). **No** se pliegan en M85 porque supondría un desfase de ~17 cm en el contorno.
- Los gigantes de tórax en barrica **no** van a M100: van a **MA95/MA110**, porque su forma es ancha (RPA ≥ 1,34), no regular.

### 4.2 Variantes anchas (línea MA)
El análisis de ratios **justifica** la separación (ver §2.3): la línea ancha tiene para el **mismo pecho** una **alzada y un lomo menores** que la regular (cuerpo compacto/de barrica). Ejemplo: pecho ~62–74 cm → regular tiene lomo 58–65 cm y alzada 55–60 cm; el ancho (MA70) cubre lomo 42–59 cm y alzada 39–55 cm. Sin la línea MA, los 98 perros compactos quedarían mal servidos: prendas de contorno correcto pero de dorso demasiado largo. La línea MA se dimensiona en **4 tallas** (MA45, MA70, MA95, MA110) que cubren desde perros compactos pequeños (Pug, Bulldog Francés, terriers) hasta molosos gigantes (Mastines, San Bernardo, Gran Danés).

---

## 5. Ratios por morfotipo (media ± SD, percentiles)

| Grupo | n | RPL (Pecho/Lomo) | RPA (Pecho/Altura) | RAL (Altura/Lomo) | RPCu (Pecho/Cuello) | RCuL (Cuello/Lomo) |
| :--- | ---: | :--- | :--- | :--- | :--- | :--- |
| Condrodistrófico | 13 | 1,142 ± 0,147 | **1,826 ± 0,332** | **0,768 ± 0,157** | 1,477 ± 0,083 | 0,776 ± 0,124 |
| Ectomórfico | 52 | 1,168 ± 0,110 | 1,184 ± 0,149 | 0,969 ± 0,061 | 1,473 ± 0,057 | 0,794 ± 0,089 |
| Meso regular | 213 | 1,136 ± 0,068 | **1,209 ± 0,031** | 0,931 ± 0,067 | 1,496 ± 0,079 | 0,760 ± 0,074 |
| Meso ancho | 98 | **1,265 ± 0,085** | **1,387 ± 0,044** | 0,926 ± 0,079 | 1,450 ± 0,131 | **0,879 ± 0,093** |

Percentiles de los ratios discriminantes:

| Grupo | RPA p25 / med / p75 | RPL p25 / med / p75 | RAL p25 / med / p75 |
| :--- | :--- | :--- | :--- |
| Condrodistrófico | 1,37 / 2,07 / 2,07 | 1,03 / 1,14 / 1,27 | 0,67 / 0,75 / 0,91 |
| Ectomórfico | 1,03 / 1,19 / 1,37 | 1,09 / 1,17 / 1,27 | 0,94 / 1,00 / 1,00 |
| Meso regular | 1,21 / 1,21 / 1,21 | 1,10 / 1,10 / 1,19 | 0,91 / 0,91 / 1,00 |
| Meso ancho | 1,37 / 1,38 / 1,38 | 1,24 / 1,28 / 1,30 | 0,90 / 0,93 / 0,98 |

- **Condro** queda aislado por **RPA alto** (tórax ≫ alzada, patas cortas) y **RAL bajo** (cuerpo "acostado").
- **Meso regular vs ancho** se separan por **RPA (1,21 vs 1,39)** y **RPL (1,14 vs 1,27)** sin solape de bandas ±1 SD.
- **Ecto** se distingue por **RAL ≈ 1,0** (alzada ≈ lomo, patas largas) y tórax moderado (RPA 1,18).

---

## 6. Advertencias de calce y patronaje

1. **Masa concentrada en M70 (77 perros, 20,5 %):** el dataset sobre-representa razas medianas-grandes (Pastores, Setters, Retrievers, Labradores). Si el negocio lo requiere, M70 podría subdividirse en M65 (62–68) y M74 (68–74) sin superar 15 tallas; se mantuvo unido para respetar el objetivo de 12–15 y evitar una talla M65 con poca masa (23).
2. **Tallas de cola con masa baja pero real:** C40 (6), C55 (7) y M100 (7). Están justificadas por huecos naturales en lomo (condro: gap de 40,5→51 cm) y por el extremo gigante regular (86–103 cm). No deben eliminarse; solo advertir su bajo volumen.
3. **Calidad del dato "Cuello":** en **82 de 376 registros (21,8 %)** el valor de cuello es **idéntico a la alzada** (proxy, no medición real de contorno de cuello). Esto distorsiona las bandas de cuello, sobre todo en MA95/MA110 (donde cuello = alzada). **Recomendación:** verificar/medir cuello en origen antes de fijar contornos de cuello para las tallas anchas gigantes.
4. **Outliers de peso en E55:** dos registros "Poodle Miniatura" declaran 36,2 y 39,5 kg (implausible para la raza). Inflan el máximo de peso de E55 (39,5 kg). Revisar en origen; el resto de pesos es coherente (gigantes >80 kg: Mastín Inglés 107,5, Gran Danés 106,3, Mastín Español 86,7 — valores legítimos).
5. **E40 con alzada bimodal:** en el cubo de pecho 32–46 cm conviven ectos toy (Poodle Toy, Chihuahua, Papillon, alzada 22–32) y pequeños lebreles (Galgo Italiano, alzada ~37–38). La banda de alzada 24,8–34,4 es ancha; considerar si E40 debe dividirse por alzada en una futura iteración (hoy solo 16 perros).
6. **Margen de costura y elasticidad:** aplicar los márgenes de `fichas-tecnicas/` al construir moldes; la línea MA (ancha) necesita **holgura torácica extra sin alargar dorso** (mismo principio que el antiguo Endomórfico), y la línea C necesita **sisas altas y despejadas** para extremidades cortas.

---

## 7. Notas de trazabilidad

- **Archivos leídos (solo lectura):**
  - `reportes/propuesta-3-morfotipos.md`
  - `../base-marca/morfos/def-morfo-ratios.md`
  - `../base-marca/morfos/medidas.csv`
  - `../base-marca/tallas/asignacion-talla.md`
  - `../base-marca/tallas/tallas.csv`
- **Scripts generados (dentro de `01-diseno-patronaje/scripts/`):**
  - `scripts/analisis_tallas_3morfos.py` — inspección y estadísticos agregados.
  - `scripts/generar_tabla_tallas.py` — clasificación, asignación de tallas, cálculo de bandas y generación del CSV.
- **Entregable CSV:** `reportes/tabla-tallas-propuesta.csv` (separador `,`, decimal `.`).
- **Supuestos documentados:**
  - Umbral de variante ancha: `Pecho/Altura ≥ 1,34`.
  - Medida primaria: pecho (M/MA/E) o lomo (C); secundaria: alzada.
  - Bandas "óptimas" = media ± 1 SD; peso = rango observado (mín–máx), sin filtrar outliers.
- No se modificó ningún archivo de `../base-marca/` ni de `patrones-dxf/`.
