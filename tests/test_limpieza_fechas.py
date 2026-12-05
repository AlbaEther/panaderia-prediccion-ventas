import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import pandas as pd


RAIZ = Path(__file__).resolve().parents[1]


class LimpiezaFechasTest(unittest.TestCase):
    def test_formatos_ambiguos_dias_invalidos_y_duplicados(self):
        casos = [
            ("Concha", "2026-01-02", "Viernes"),
            ("Bolillo", "02/01/2026", "Viernes"),
            ("Cuernito", "2026.01.03", "Sabado"),
            ("Oreja", "2026-02-01", "Equivocado"),
            ("Dona", "31/02/2026", "Miercoles"),
            ("Pan", "sin fecha", "Lunes"),
        ]
        filas = [{
            "fecha": fecha,
            "producto": producto,
            "dia_semana": dia,
            "clima": "Soleado",
            "precio_unitario": 12.0,
            "piezas_producidas": 100,
            "piezas_vendidas": 80,
        } for producto, fecha, dia in casos]
        filas.append(filas[0].copy())

        with tempfile.TemporaryDirectory() as temporal:
            carpeta = Path(temporal)
            (carpeta / "data" / "raw").mkdir(parents=True)
            script = carpeta / "data" / "limpiar_datos.py"
            shutil.copy2(RAIZ / "data" / "limpiar_datos.py", script)
            pd.DataFrame(filas).to_csv(
                carpeta / "data" / "raw" / "ventas_sucias.csv", index=False
            )
            subprocess.run(
                [sys.executable, str(script)], cwd=carpeta,
                check=True, capture_output=True, text=True,
            )
            limpio = pd.read_csv(carpeta / "data" / "clean" / "ventas_limpias.csv")
            esperado = {
                "Concha": ("2026-01-02", "Viernes"),
                "Bolillo": ("2026-01-02", "Viernes"),
                "Cuernito": ("2026-01-03", "Sabado"),
                "Oreja": ("2026-02-01", "Domingo"),
            }
            obtenido = {
                fila.producto: (fila.fecha, fila.dia_semana)
                for fila in limpio.itertuples()
            }
            self.assertEqual(obtenido, esperado)
            self.assertEqual(len(limpio), 4)
            with (carpeta / "data" / "clean" / "resumen_limpieza.json").open(
                encoding="utf-8"
            ) as archivo:
                resumen = json.load(archivo)
            self.assertEqual(resumen["antes"]["fechas_invalidas"], 2)
            self.assertEqual(resumen["antes"]["duplicados"], 1)
            self.assertEqual(resumen["despues"]["fechas_invalidas"], 0)
            self.assertEqual(resumen["despues"]["dias_inconsistentes"], 0)


if __name__ == "__main__":
    unittest.main()
