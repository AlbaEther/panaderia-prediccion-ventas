import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder
from sklearn.base import clone
from sklearn.pipeline import Pipeline
from sklearn.linear_model import LinearRegression
from sklearn.ensemble import RandomForestRegressor, GradientBoostingRegressor
from pathlib import Path
import numpy as np
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.model_selection import KFold, cross_val_score
import json
import joblib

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


resultados = []
validacion = KFold(n_splits=5, shuffle=True, random_state=42)

for nombre, pipeline in modelos_entrenados.items():
    errores_validacion = -cross_val_score(
        pipeline,
        X_train,
        y_train,
        cv=validacion,
        scoring="neg_root_mean_squared_error",
        error_score="raise",
    )

    y_pred = pipeline.predict(X_test)

    resultados.append({
        "modelo": nombre,
        "RMSE_validacion": float(errores_validacion.mean()),
        "MAE": float(mean_absolute_error(y_test, y_pred)),
        "RMSE": float(np.sqrt(mean_squared_error(y_test, y_pred))),
        "R2": float(r2_score(y_test, y_pred)),
    })

mejor_resultado = min(
    resultados,
    key=lambda fila: (fila["RMSE_validacion"], fila["modelo"]),
)

mejor_nombre = mejor_resultado["modelo"]
mejor_modelo = modelos_entrenados[mejor_nombre]

carpeta_ml = RAIZ / "ml"
carpeta_ml.mkdir(parents=True, exist_ok=True)

ruta_modelo = carpeta_ml / "modelo.pkl"
ruta_metricas = carpeta_ml / "metricas_modelos.json"

joblib.dump(mejor_modelo, ruta_modelo)

resumen = {
    "mejor_modelo": mejor_nombre,
    "criterio_seleccion": "menor RMSE_validacion",
    "variables_entrada": columnas_entrada,
    "variable_objetivo": objetivo,
    "registros_entrenamiento": len(X_train),
    "registros_prueba": len(X_test),
    "metricas": resultados,
}

with ruta_metricas.open("w", encoding="utf-8") as archivo:
    json.dump(
        resumen,
        archivo,
        ensure_ascii=False,
        indent=4,
        allow_nan=False,
    )

print(f"\nModelo guardado: {ruta_modelo}")
print(f"Metricas guardadas: {ruta_metricas}")

print("\nCOMPARACION DE MODELOS")
print(pd.DataFrame(resultados).round(4).to_string(index=False))
print("\nModelo seleccionado:", mejor_nombre)
print("Criterio: menor RMSE en validacion cruzada del entrenamiento.")

print(f"Registros: {len(df)}")
print(f"Entrenamiento: {len(X_train)}")
print(f"Prueba: {len(X_test)}")
print("Entradas:", ", ".join(columnas_entrada))
print("Objetivo:", objetivo)