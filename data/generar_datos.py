import pandas as pd
import numpy as np
import random
from datetime import datetime, timedelta

np.random.seed(42)
random.seed(42)

productos = {
    "Concha": {"precio": 12.0, "base": 85},
    "Bolillo": {"precio": 3.5, "base": 220},
    "Cuernito": {"precio": 15.0, "base": 60},
    "Dona Chocolate": {"precio": 18.0, "base": 50},
    "Oreja": {"precio": 14.0, "base": 45},
    "Pan de Muerto": {"precio": 25.0, "base": 40},
}

climas = ["Soleado", "Nublado", "Lluvioso", "Frio"]
dias_es = ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"]

fecha_inicio = datetime(2026, 1, 1)
registros = []

for i in range(60):  # 60 días * 6 productos = 360 registros
    fecha_actual = fecha_inicio + timedelta(days=i)
    dia_semana = dias_es[fecha_actual.weekday()]
    clima = random.choice(climas)
    es_fin_semana = 1 if fecha_actual.weekday() >= 5 else 0

    for prod, info in productos.items():
        factor = 1.0
        if es_fin_semana:
            factor += 0.25
        if clima in ["Lluvioso", "Frio"]:
            factor += 0.20

        piezas_producidas = int(info["base"] * factor + np.random.randint(-10, 15))
        demanda = int(piezas_producidas * np.random.uniform(0.75, 1.05))
        piezas_vendidas = min(piezas_producidas, demanda)

        # Formatos de fecha inconsistentes a propósito
        if i % 10 == 0:
            fecha_str = fecha_actual.strftime("%d/%m/%Y")
        elif i % 15 == 0:
            fecha_str = fecha_actual.strftime("%Y.%m.%d")
        else:
            fecha_str = fecha_actual.strftime("%Y-%m-%d")

        # Espacios y mayúsculas/minúsculas raras a propósito
        prod_sucio = f" {prod.lower()} " if i % 12 == 0 else prod

        registros.append({
            "fecha": fecha_str,
            "producto": prod_sucio,
            "dia_semana": dia_semana,
            "clima": clima,
            "precio_unitario": info["precio"],
            "piezas_producidas": piezas_producidas,
            "piezas_vendidas": piezas_vendidas
        })

df = pd.DataFrame(registros)

# Inyectar nulos (~5%)
for col in ["clima", "precio_unitario", "piezas_vendidas"]:
    idx_nulos = df.sample(frac=0.05, random_state=42).index
    df.loc[idx_nulos, col] = np.nan

# Inyectar negativos y outliers
df.loc[5, "piezas_vendidas"] = -15
df.loc[22, "piezas_producidas"] = -40
df.loc[48, "piezas_vendidas"] = 9999

# Inyectar 15 duplicados
duplicados = df.sample(n=15, random_state=42)
df = pd.concat([df, duplicados], ignore_index=True)

df.to_csv("data/raw/ventas_sucias.csv", index=False)
print(f"Dataset crudo generado con {len(df)} registros.")