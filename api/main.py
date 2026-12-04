from pathlib import Path
import json
import socket

import joblib
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, ConfigDict, Field


RAIZ = Path(__file__).resolve().parents[1]

modelo = joblib.load(RAIZ / "ml" / "modelo.pkl")

with (RAIZ / "ml" / "metricas_modelos.json").open(
    encoding="utf-8"
) as archivo:
    metricas = json.load(archivo)

categorias = (
    modelo.named_steps["prep"]
    .named_transformers_["categorias"]
    .categories_
)

opciones = {
    columna: [str(valor) for valor in valores]
    for columna, valores in zip(
        ["producto", "dia_semana", "clima"],
        categorias,
    )
}

app = FastAPI(
    title="API de prediccion de ventas - MigaLab",
    version="1.0.0",
)


class DatosEntrada(BaseModel):
    model_config = ConfigDict(extra="forbid")

    producto: str = Field(min_length=1)
    dia_semana: str = Field(min_length=1)
    clima: str = Field(min_length=1)
    precio_unitario: float = Field(gt=0, allow_inf_nan=False)


@app.get("/health")
def salud():
    return {
        "estado": "ok",
        "instancia": socket.gethostname(),
    }


@app.get("/opciones")
def consultar_opciones():
    return opciones


@app.get("/metricas")
def consultar_metricas():
    return metricas


@app.post("/predict")
def predecir(datos: DatosEntrada):
    entrada = datos.model_dump()

    for columna, valores in opciones.items():
        if entrada[columna] not in valores:
            raise HTTPException(
                status_code=422,
                detail=(
                    f"{columna} debe ser una de estas "
                    f"opciones: {valores}"
                ),
            )

    fila = pd.DataFrame(
        [entrada],
        columns=metricas["variables_entrada"],
    )

    prediccion = float(modelo.predict(fila)[0])

    return {
        "piezas_estimadas": max(0, round(prediccion)),
        "modelo": metricas["mejor_modelo"],
        "instancia": socket.gethostname(),
    }