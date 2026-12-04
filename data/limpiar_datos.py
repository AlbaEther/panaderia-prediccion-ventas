import pandas as pd
import numpy as np
import json

# Cargar datos crudos
df_raw = pd.read_csv("data/raw/ventas_sucias.csv")
filas_iniciales = len(df_raw)
duplicados_iniciales = int(df_raw.duplicated().sum())
nulos_iniciales = int(df_raw.isnull().sum().sum())

df = df_raw.copy()

# 1. Eliminar duplicados
df = df.drop_duplicates().reset_index(drop=True)

# 2. Tratar valores nulos iniciales en texto y precios
df["clima"] = df["clima"].fillna("Soleado")
df["precio_unitario"] = df.groupby("producto")["precio_unitario"].transform(
    lambda x: x.fillna(x.median())
)