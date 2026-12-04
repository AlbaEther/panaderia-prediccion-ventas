from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from pathlib import Path

import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder

RAIZ = Path(__file__).resolve().parents[1]
df = pd.read_csv(RAIZ / "data" / "clean" / "ventas_limpias.csv")

columnas_entrada = [
    "producto",
    "dia_semana",
    "clima",
    "precio_unitario",
]
objetivo = "piezas_vendidas"

faltantes = set(columnas_entrada + [objetivo]) - set(df.columns)
if faltantes:
    raise ValueError(f"Faltan columnas en el CSV: {sorted(faltantes)}")

if df[columnas_entrada + [objetivo]].isna().any().any():
    raise ValueError("Las entradas y el objetivo deben estar libres de nulos.")

X = df[columnas_entrada].copy()
y = df[objetivo].copy()

X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.20, random_state=42
)

preprocesador = ColumnTransformer(
    transformers=[
        (
            "categorias",
            OneHotEncoder(handle_unknown="ignore", sparse_output=False),
            ["producto", "dia_semana", "clima"],
        ),
        ("numeros", "passthrough", ["precio_unitario"]),
    ]
)

modelos = {
    "Linear Regression": LinearRegression(),
    "Random Forest": RandomForestRegressor(
        n_estimators=150,
        random_state=42,
    ),
    "Gradient Boosting": GradientBoostingRegressor(
        n_estimators=150,
        random_state=42,
    ),
}

modelos_entrenados = {}

for nombre, estimador in modelos.items():
    pipeline = Pipeline(
        steps=[
            ("prep", clone(preprocesador)),
            ("model", estimador),
        ]
    )

    pipeline.fit(X_train, y_train)
    modelos_entrenados[nombre] = pipeline

    print(f"Entrenado: {nombre}")

print(f"Registros: {len(df)}")
print(f"Entrenamiento: {len(X_train)}")
print(f"Prueba: {len(X_test)}")
print("Entradas:", ", ".join(columnas_entrada))
print("Objetivo:", objetivo)