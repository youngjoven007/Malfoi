# -*- coding: utf-8 -*-
"""
Análisis de datos para recalcular la tabla de tallas Kulpem con 3 morfotipos.
Lee ../base-marca/morfos/medidas.csv (solo lectura) y produce estadísticas
agregadas por morfotipo + análisis de variantes anchas. No modifica base-marca.
"""
import pandas as pd
import numpy as np

SRC = r'C:\Users\diego caceres\Desktop\Ing. Andrés Salas Albornoz\Agent\KulpemX\base-marca\morfos\medidas.csv'
df = pd.read_csv(SRC, sep=';', decimal=',')
df.columns = [c.strip() for c in df.columns]
df['morfo'] = df['Morfotipo (Somatipo-disformia)'].str.strip()
df['L_A'] = df['Lomo (cm)'] / df['Altura cruz (cm)']

MED = ['Altura cruz (cm)', 'Lomo (cm)', 'Pecho (cm)', 'Cuello (cm)', 'Cintura (cm)', 'Peso (kg)']
RAT = ['RPL', 'RPA', 'RPC', 'RPCu', 'RCL', 'RCuL', 'RAL', 'RCCu', 'RCA', 'RCuA', 'RP1', 'RP2']

def q(x):
    return x.quantile([0.05, 0.25, 0.50, 0.75, 0.95]).round(2)

print('===== n por morfotipo =====')
print(df['morfo'].value_counts().to_string())
print()

print('===== Medidas por morfotipo (min/p5/p25/med/p75/p95/max) =====')
for c in MED:
    g = df.groupby('morfo')[c].agg(
        n='count', min='min', p5=lambda s: s.quantile(0.05),
        p25=lambda s: s.quantile(0.25), med='median',
        p75=lambda s: s.quantile(0.75), p95=lambda s: s.quantile(0.95), max='max')
    print(f'--- {c} ---')
    print(g.round(2).to_string())
    print()

print('===== Ratios por morfotipo (min/p25/med/p75/max) =====')
for c in RAT:
    g = df.groupby('morfo')[c].agg(
        min='min', p25=lambda s: s.quantile(0.25), med='median',
        p75=lambda s: s.quantile(0.75), max='max')
    print(f'--- {c} ---')
    print(g.round(3).to_string())
    print()

print('===== Mesomorfo: análisis de variantes anchas (RPL = Pecho/Lomo) =====')
meso = df[df.morfo == 'Mesomorfo'].copy()
print('RPL deciles Meso:')
print(meso['RPL'].quantile(np.arange(0, 1.05, 0.05)).round(3).to_string())
print()
# RPA = Pecho/Altura, RAL = Altura/Lomo, RPCu = Pecho/Cuello
for c in ['RPA', 'RAL', 'RPCu', 'RCL', 'RCuL']:
    print(f'{c} deciles Meso:')
    print(meso[c].quantile(np.arange(0, 1.05, 0.05)).round(3).to_string())
    print()

print('===== Pecho vs Lomo scatter summary (Meso) =====')
print('corr(Pecho, Lomo) Meso:', round(meso['Pecho (cm)'].corr(meso['Lomo (cm)']), 3))
print('corr(Pecho, Altura) Meso:', round(meso['Pecho (cm)'].corr(meso['Altura cruz (cm)']), 3))
print('corr(Lomo, Altura) Meso:', round(meso['Lomo (cm)'].corr(meso['Altura cruz (cm)']), 3))
print('corr(Pecho, Altura) Ecto:', round(df[df.morfo=='Ectomorfo']['Pecho (cm)'].corr(df[df.morfo=='Ectomorfo']['Altura cruz (cm)']), 3))
print('corr(Lomo, Altura) Condro:', round(df[df.morfo=='Condrodistrófico']['Lomo (cm)'].corr(df[df.morfo=='Condrodistrófico']['Altura cruz (cm)']), 3))
