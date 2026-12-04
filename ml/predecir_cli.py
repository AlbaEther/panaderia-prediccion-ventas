from pathlib import Path
import math

import joblib
import pandas as pd


RAIZ = Path(__file__).resolve().parents[1]


def elegir_opcion(titulo, opciones):
    print(f"\n{titulo}")
    for numero, opcion in enumerate(opciones, start=1):
        print(f"{numero}. {opcion}")

    while True:
        try:
            numero = int(input("Elige el numero de una opcion: "))
            if 1 <= numero <= len(opciones):
                return str(opciones[numero - 1])
        except ValueError:
            pass
        print("Ingresa un numero de la lista.")


def main():
    ruta_modelo = RAIZ / "ml" / "modelo.pkl"
    if not ruta_modelo.is_file():
        raise SystemExit(
            "No se encontro el modelo. Ejecuta primero ml/train.py."
        )

    modelo = joblib.load(ruta_modelo)
    categorias = (
        modelo.named_steps["prep"]
        .named_transformers_["categorias"]
        .categories_
    )

    print("PREDICCION DE VENTAS DE PANADERIA")
    producto = elegir_opcion("Producto", categorias[0])
    dia_semana = elegir_opcion("Dia de la semana", categorias[1])
    clima = elegir_opcion("Clima", categorias[2])

    while True:
        try:
            precio = float(
                input("\nPrecio unitario: ").strip().replace(",", ".")
            )
            if math.isfinite(precio) and precio > 0:
                break
        except ValueError:
            pass
        print("Ingresa un precio numerico mayor que cero.")

    entrada = pd.DataFrame([{
        "producto": producto,
        "dia_semana": dia_semana,
        "clima": clima,
        "precio_unitario": precio,
    }])

    prediccion = float(modelo.predict(entrada)[0])
    piezas_estimadas = max(0, round(prediccion))

    print(
        f"\nProducto: {producto} | "
        f"Dia: {dia_semana} | Clima: {clima}"
    )
    print(f"Precio unitario: {precio:.2f}")
    print(f"Venta estimada: {piezas_estimadas} piezas.")


if __name__ == "__main__":
    main()