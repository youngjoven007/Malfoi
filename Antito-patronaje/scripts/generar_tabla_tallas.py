# -*- coding: utf-8 -*-
"""
Genera la propuesta de tabla de tallas Kulpem (3 morfotipos) y el CSV resultante.

Solo LECTURA de ../base-marca/morfos/medidas.csv.
Escribe en 01-diseno-patronaje/reportes/.
"""
import pandas as pd
import numpy as np
import os
import unicodedata

BASE = r'C:\Users\diego caceres\Desktop\Ing. Andrés Salas Albornoz\Agent\KulpemX\base-marca\morfos\medidas.csv'
OUT_DIR = r'C:\Users\diego caceres\Desktop\Ing. Andrés Salas Albornoz\Agent\KulpemX\01-diseno-patronaje\reportes'

def sin_acentos(s):
    return unicodedata.normalize('NFKD', s).encode('ascii', 'ignore').decode('ascii')

# Nombres de morfotipo en CSV vs etiquetas de presentación
DISP = {'Condrodistrofico': 'Condrodistrófico', 'Ectomorfo': 'Ectomórfico', 'Mesomorfo': 'Mesomórfico'}

df = pd.read_csv(BASE, sep=';', decimal=',')
df.columns = [c.strip() for c in df.columns]
df['morfo'] = df['Morfotipo (Somatipo-disformia)'].str.strip().map(sin_acentos)
df['RPA'] = df['Pecho (cm)'] / df['Altura cruz (cm)']
df['L_A'] = df['Lomo (cm)'] / df['Altura cruz (cm)']

# --- Clasificación (ya aplicada en el CSV; se verifica) ---
# Condro: Lomo/Altura > 1.3  (0 violaciones esperadas)
# Ecto:   etiqueta previa Ectomorfo (sin cambios)
# Meso:   el resto
assert (df[df.morfo == 'Condrodistrofico'].L_A > 1.3).all()
assert ((df.morfo != 'Condrodistrofico') & (df.L_A > 1.3)).sum() == 0

# --- Variante ancha dentro de Mesomorfo (RPA >= 1.34) ---
meso = df[df.morfo == 'Mesomorfo'].copy()
meso['linea'] = np.where(meso.RPA >= 1.34, 'ancho', 'regular')
df.loc[meso.index, 'linea'] = meso['linea']
df['linea'] = df['linea'].fillna('')

# --- Definición de tallas: (código, morfotipo, línea, medida_primaria, min, max) ---
# medida primaria: 'pecho' para M/E/MA ; 'lomo' para C
SIZES = [
    # Condrodistrófico (lomo)
    ('C40',  'Condrodistrofico', '',        'lomo',  31.0, 46.0),
    ('C55',  'Condrodistrofico', '',        'lomo',  46.0, 65.0),
    # Ectomórfico (pecho)
    ('E40',  'Ectomorfo',        '',        'pecho', 32.0, 46.0),
    ('E55',  'Ectomorfo',        '',        'pecho', 46.0, 60.0),
    ('E70',  'Ectomorfo',        '',        'pecho', 60.0, 82.0),
    # Mesomórfico regular (pecho)
    ('M40',  'Mesomorfo',        'regular', 'pecho', 28.0, 50.0),
    ('M55',  'Mesomorfo',        'regular', 'pecho', 50.0, 62.0),
    ('M70',  'Mesomorfo',        'regular', 'pecho', 62.0, 74.0),
    ('M85',  'Mesomorfo',        'regular', 'pecho', 74.0, 86.0),
    ('M100', 'Mesomorfo',        'regular', 'pecho', 86.0, 104.0),
    # Mesomórfico ancho (pecho)
    ('MA45',  'Mesomorfo',       'ancho',   'pecho', 27.0, 50.0),
    ('MA70',  'Mesomorfo',       'ancho',   'pecho', 50.0, 85.0),
    ('MA95',  'Mesomorfo',       'ancho',   'pecho', 85.0, 100.0),
    ('MA110', 'Mesomorfo',       'ancho',   'pecho', 100.0, 120.0),
]

def asignar(row):
    for (cod, morfo, linea, med, lo, hi) in SIZES:
        if row['morfo'] != morfo:
            continue
        if linea != '' and row.get('linea') != linea:
            continue
        val = row['Pecho (cm)'] if med == 'pecho' else row['Lomo (cm)']
        if lo <= val < hi:
            return cod
    return None

df['talla'] = df.apply(asignar, axis=1)
print('Sin asignar:', df['talla'].isna().sum())
if df['talla'].isna().sum():
    print(df[df['talla'].isna()][['Raza', 'morfo', 'linea', 'Lomo (cm)', 'Pecho (cm)', 'Altura cruz (cm)']].to_string())

MEDIDAS = ['Altura cruz (cm)', 'Lomo (cm)', 'Pecho (cm)', 'Cuello (cm)', 'Peso (kg)']

filas = []
resumen = []
for (cod, morfo, linea, med, lo, hi) in SIZES:
    sub = df[df['talla'] == cod]
    n = len(sub)
    pct = 100.0 * n / len(df)
    med1_min, med1_max = lo, hi
    # medida2 = alzada (altura)
    alt = sub['Altura cruz (cm)']
    alt_min = max(0, alt.mean() - alt.std())
    alt_max = alt.mean() + alt.std()
    # otras medidas (media ± 1SD)
    def banda(col):
        s = sub[col]
        return (max(0.0, s.mean() - s.std()), s.mean() + s.std())

    lomo_min, lomo_max = banda('Lomo (cm)')
    pecho_min, pecho_max = banda('Pecho (cm)')
    cuello_min, cuello_max = banda('Cuello (cm)')
    # La medida primaria ya está fijada por el cubo de asignación: no se repite
    # como banda "óptima"; se integra de forma coherente (pecho_min/max = cubo).
    if med == 'pecho':
        pecho_min, pecho_max = lo, hi
    else:  # med == 'lomo'
        lomo_min, lomo_max = lo, hi
    peso_min, peso_max = (sub['Peso (kg)'].min(), sub['Peso (kg)'].max())

    filas.append({
        'codigo': cod, 'morfotipo': DISP[morfo], 'linea': linea,
        'medida1': med, 'medida1_min': med1_min, 'medida1_max': med1_max,
        'medida2': 'alzada', 'medida2_min': round(alt_min, 1), 'medida2_max': round(alt_max, 1),
        'cuello_min': round(cuello_min, 1), 'cuello_max': round(cuello_max, 1),
        'lomo_min': round(lomo_min, 1), 'lomo_max': round(lomo_max, 1),
        'pecho_min': round(pecho_min, 1), 'pecho_max': round(pecho_max, 1),
        'alzada_min': round(alt_min, 1), 'alzada_max': round(alt_max, 1),
        'n': n, 'pct': round(pct, 2),
        'peso_min': round(peso_min, 1), 'peso_max': round(peso_max, 1),
        # observados para el MD
        '_alt_obs': (round(alt.min(), 1), round(alt.max(), 1)),
        '_lomo_obs': (round(sub['Lomo (cm)'].min(), 1), round(sub['Lomo (cm)'].max(), 1)),
        '_pecho_obs': (round(sub['Pecho (cm)'].min(), 1), round(sub['Pecho (cm)'].max(), 1)),
        '_cuello_obs': (round(sub['Cuello (cm)'].min(), 1), round(sub['Cuello (cm)'].max(), 1)),
    })
    resumen.append((cod, morfo, linea, med, lo, hi, n, round(pct, 2),
                    round(alt.min(), 1), round(alt.max(), 1),
                    round(sub['Pecho (cm)'].min(), 1), round(sub['Pecho (cm)'].max(), 1),
                    round(sub['Lomo (cm)'].min(), 1), round(sub['Lomo (cm)'].max(), 1)))

out = pd.DataFrame(filas)
CSV = os.path.join(OUT_DIR, 'tabla-tallas-propuesta.csv')
cols = ['codigo', 'morfotipo', 'linea', 'medida1', 'medida1_min', 'medida1_max',
        'medida2', 'medida2_min', 'medida2_max',
        'cuello_min', 'cuello_max', 'lomo_min', 'lomo_max', 'pecho_min', 'pecho_max',
        'alzada_min', 'alzada_max', 'n', 'pct', 'peso_min', 'peso_max']
out[cols].to_csv(CSV, index=False, sep=',', decimal='.')
print('\nCSV escrito en:', CSV)
print('\n=== TABLA COMPLETA (bandas media±SD + observados) ===')
print(out.to_string(index=False))

print('\n=== n por morfotipo / linea ===')
print(df.groupby(['morfo', 'linea']).size().rename('n').to_string())
print('Total asignados:', df['talla'].notna().sum(), '/', len(df))

# Ratios por grupo
print('\n=== RATIOS POR GRUPO (media, sd, p25, med, p75) ===')
for (m, l), g in df.groupby(['morfo', 'linea']):
    print(f'--- {DISP[m]} / {l} (n={len(g)}) ---')
    for c in ['RPL', 'RPA', 'RAL', 'RPCu', 'RCuL']:
        print(f'  {c}: media={g[c].mean():.3f} sd={g[c].std():.3f} p25={g[c].quantile(.25):.3f} med={g[c].median():.3f} p75={g[c].quantile(.75):.3f}')
