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

# 5. Cuatro transformaciones automatizadas
# Transformación 1: Piezas sobrantes (merma)
df["piezas_sobrantes"] = df["piezas_producidas"] - df["piezas_vendidas"]

# Transformación 2: Ingreso total ($)
df["ingreso_total"] = (df["piezas_vendidas"] * df["precio_unitario"]).round(2)

# Transformación 3: Porcentaje de aprovechamiento (%)
df["porcentaje_venta"] = ((df["piezas_vendidas"] / df["piezas_producidas"]) * 100).round(2)

# Transformación 4: Clasificación de nivel de demanda
df["nivel_demanda"] = pd.cut(
    df["porcentaje_venta"],
    bins=[-1, 80, 95, 101],
    labels=["Baja (Sobrante alto)", "Óptima", "Alta (Riesgo agotamiento)"]
)

# 6. Exportar CSV limpio y resumen comparativo antes/después
df.to_csv("data/clean/ventas_limpias.csv", index=False)

resumen = {
    "antes": {
        "filas": filas_iniciales,
        "duplicados": duplicados_iniciales,
        "nulos": nulos_iniciales,
        "negativos_o_invalidos": int(
            (df_raw["piezas_vendidas"] < 0).sum() +
            (df_raw["piezas_producidas"] < 0).sum() +
            (df_raw["piezas_vendidas"] > 1000).sum()
        )
    },
    "despues": {
        "filas": len(df),
        "duplicados": int(df.duplicated().sum()),
        "nulos": int(df.isnull().sum().sum()),
        "negativos_o_invalidos": 0
    }
}

with open("data/clean/resumen_limpieza.json", "w", encoding="utf-8") as f:
    json.dump(resumen, f, indent=4, ensure_ascii=False)

print("Limpieza completada con éxito:")
print(json.dumps(resumen, indent=2, ensure_ascii=False))