import pandas as pd
import json
from pathlib import Path


RAIZ = Path(__file__).resolve().parents[1]
DIAS_ES = {
    0: "Lunes", 1: "Martes", 2: "Miercoles", 3: "Jueves",
    4: "Viernes", 5: "Sabado", 6: "Domingo",
}


def convertir_fechas(valores):
    """Lee los formatos admitidos sin intercambiar el mes y el día."""
    texto = valores.astype("string").str.strip()
    fechas = pd.Series(pd.NaT, index=valores.index, dtype="datetime64[ns]")
    for formato in ("%Y-%m-%d", "%Y.%m.%d", "%d/%m/%Y"):
        pendientes = fechas.isna()
        fechas.loc[pendientes] = pd.to_datetime(
            texto.loc[pendientes], format=formato, errors="coerce"
        )
    return fechas


def contar_invalidos(datos):
    producidas = pd.to_numeric(datos["piezas_producidas"], errors="coerce")
    vendidas = pd.to_numeric(datos["piezas_vendidas"], errors="coerce")
    precio = pd.to_numeric(datos["precio_unitario"], errors="coerce")
    return int((
        (producidas <= 0) | (producidas > 1000)
        | (vendidas < 0) | (vendidas > producidas) | (precio <= 0)
    ).sum())


def auditar(datos):
    fechas = convertir_fechas(datos["fecha"])
    dias_esperados = fechas.dt.dayofweek.map(DIAS_ES)
    dias_actuales = datos["dia_semana"].astype("string").str.strip().str.title()
    return {
        "filas": len(datos),
        "duplicados": int(datos.duplicated().sum()),
        "nulos": int(datos.isnull().sum().sum()),
        "negativos_o_invalidos": contar_invalidos(datos),
        "fechas_invalidas": int(fechas.isna().sum()),
        "dias_inconsistentes": int(
            (fechas.notna() & dias_actuales.ne(dias_esperados).fillna(True)).sum()
        ),
    }

# Cargar datos crudos
df_raw = pd.read_csv(RAIZ / "data" / "raw" / "ventas_sucias.csv")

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

fechas = convertir_fechas(df["fecha"])
df["dia_semana"] = fechas.dt.dayofweek.map(DIAS_ES)
df["fecha"] = fechas.dt.strftime("%Y-%m-%d")

# Re-imputar precios por si había nombres en minúsculas antes de unificar
df["precio_unitario"] = df.groupby("producto")["precio_unitario"].transform(
    lambda x: x.fillna(x.median())
)

# 4. Filtrar registros inválidos y descartar filas con nulos restantes
df = df[(df["piezas_producidas"] > 0) & (df["piezas_producidas"] <= 1000)]
df = df[(df["piezas_vendidas"] >= 0) & (df["piezas_vendidas"] <= df["piezas_producidas"])]
df = df[df["precio_unitario"] > 0]
df = df.dropna().drop_duplicates().reset_index(drop=True)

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
carpeta_limpia = RAIZ / "data" / "clean"
carpeta_limpia.mkdir(parents=True, exist_ok=True)
df.to_csv(carpeta_limpia / "ventas_limpias.csv", index=False)

resumen = {
    "antes": auditar(df_raw),
    "despues": auditar(df)
}

with (carpeta_limpia / "resumen_limpieza.json").open("w", encoding="utf-8") as f:
    json.dump(resumen, f, indent=4, ensure_ascii=False)

print("Limpieza completada con éxito:")
print(json.dumps(resumen, indent=2, ensure_ascii=False))
