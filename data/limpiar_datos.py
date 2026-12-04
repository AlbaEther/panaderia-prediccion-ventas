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

# 3. Unificar formatos de texto y fechas
df["producto"] = df["producto"].astype(str).str.strip().str.title()
df["clima"] = df["clima"].astype(str).str.strip().str.title()
df["dia_semana"] = df["dia_semana"].astype(str).str.strip().str.title()

df["fecha"] = pd.to_datetime(df["fecha"], format="mixed", dayfirst=True).dt.strftime("%Y-%m-%d")

# Re-imputar precios por si había nombres en minúsculas antes de unificar
df["precio_unitario"] = df.groupby("producto")["precio_unitario"].transform(
    lambda x: x.fillna(x.median())
)

# 4. Filtrar registros negativos o absurdos y rellenar piezas vendidas nulas
df = df[(df["piezas_producidas"] > 0) & (df["piezas_producidas"] <= 1000)]
df = df[(df["piezas_vendidas"] >= 0) & (df["piezas_vendidas"] <= df["piezas_producidas"])]

df["piezas_vendidas"] = df.groupby(["producto", "dia_semana"])["piezas_vendidas"].transform(
    lambda x: x.fillna(x.median())
)
df = df.dropna().reset_index(drop=True)

df["piezas_producidas"] = df["piezas_producidas"].astype(int)
df["piezas_vendidas"] = df["piezas_vendidas"].astype(int)