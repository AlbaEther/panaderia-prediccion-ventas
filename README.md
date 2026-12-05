# MigaLab

## Análisis y predicción de ventas para planificar la producción de una panadería

MigaLab limpia y transforma registros de una panadería, muestra indicadores y gráficas interactivas y estima las piezas que podrían venderse por producto. La estimación apoya la planificación diaria para reducir sobrantes y evitar agotamientos.

El modelo predice **piezas vendidas**, usando producto, día de la semana, clima y precio unitario. Los datos incluidos son sintéticos y las métricas corresponden a ese conjunto de datos.

## Funcionalidades

- Importación de CSV mediante el proceso de limpieza y exportación de los datos procesados.
- Tratamiento de duplicados, nulos, registros inválidos y formatos de texto y fecha.
- Comparación de los datos originales y procesados en el dashboard.
- Seis KPI: piezas producidas, vendidas y sobrantes, ingresos, aprovechamiento e ingreso promedio por registro.
- Seis gráficas: barras, líneas, dona, caja y bigotes, dispersión e histograma.
- Tres filtros: producto, día de la semana y clima; descarga del reporte filtrado en CSV.
- Comparación automática de tres modelos y formulario de predicción conectado a la API.
- Ejecución con Docker Compose, dos réplicas de la API, balanceo mediante Nginx y recuperación automática.

## Tecnologías

| Tecnología | Uso |
|---|---|
| Python 3.11, Pandas y NumPy | Generación, importación, limpieza y transformación de datos |
| Streamlit, Plotly y PyArrow | Dashboard, visualizaciones y tablas |
| scikit-learn y Joblib | Entrenamiento, comparación y almacenamiento del modelo |
| FastAPI, Pydantic y Uvicorn | API y validación de las entradas |
| Requests | Comunicación entre el dashboard y la API |
| Nginx | Entrada a la API y balanceo entre réplicas |
| Docker y Docker Compose | Imágenes, servicios, red y montajes persistentes |
| Git y GitHub | Historial, ramas, Issues y Pull Requests |

Las dependencias de Python se encuentran en [requirements.txt](requirements.txt). PyArrow está fijado en la versión 17.0.0 para su compatibilidad con NumPy 1.26.4 y las tablas de Streamlit.

## Requisitos

- Git, si se obtiene el proyecto mediante clonación.
- Docker Desktop iniciado y configurado para contenedores Linux, con Docker Compose disponible.
- Conexión a Internet durante la primera construcción para descargar las imágenes y dependencias.

Python se ejecuta dentro de los contenedores. El repositorio incluye los datos procesados y el modelo entrenado para iniciar la aplicación directamente.

## Ejecución

### Obtener el proyecto

```bash
git clone https://github.com/AlbaEther/panaderia-prediccion-ventas.git
cd panaderia-prediccion-ventas
git switch develop
```

Si se descarga el ZIP, descomprimirlo y abrir la terminal en la carpeta que contiene `Dockerfile` y `docker-compose.yml`.

### Construir e iniciar los servicios

```bash
docker compose up -d --build --scale api=2 --wait
docker compose ps
```

Al finalizar deben aparecer cuatro contenedores saludables: uno de Streamlit, uno de Nginx y dos de FastAPI.

| Acceso | Dirección |
|---|---|
| Dashboard | [http://localhost:8502](http://localhost:8502) |
| Documentación interactiva de la API | [http://localhost:8001/docs](http://localhost:8001/docs) |
| Estado de la API a través de Nginx | [http://localhost:8001/health](http://localhost:8001/health) |

Los puertos publicados en el equipo son **8502 y 8001**. Los puertos 8501 y 8000 se utilizan dentro de los contenedores.

### Consultar registros y detener la aplicación

Para consultar los registros:

```bash
docker compose logs --tail=100 app api nginx
```

Para detener y retirar los contenedores y su red:

```bash
docker compose down
```

Los datos y el modelo permanecen en las carpetas del proyecto porque se montan desde el equipo.

## Datos y limpieza

El conjunto sintético se genera con [data/generar_datos.py](data/generar_datos.py), utilizando semillas fijas para reproducir los resultados. Representa seis productos durante 60 días, del 1 de enero al 1 de marzo de 2026, e incorpora errores intencionales para demostrar su tratamiento.

| Indicador | Datos originales | Datos procesados |
|---|---:|---:|
| Registros | 375 | 339 |
| Duplicados exactos | 15 | 0 |
| Valores nulos, contados por celda | 99 | 0 |
| Registros numéricos inválidos | 3 | 0 |

El CSV procesado contiene **339 registros y 11 columnas**. El archivo de entrada usa `fecha`, `producto`, `dia_semana`, `clima`, `precio_unitario`, `piezas_producidas` y `piezas_vendidas`.

El proceso de [limpieza](data/limpiar_datos.py) elimina duplicados, completa clima y precios cuando corresponde y descarta filas sin información suficiente o con valores inválidos. Normaliza texto y acepta las fechas `AAAA-MM-DD`, `AAAA.MM.DD` y `DD/MM/AAAA`. El día de la semana se obtiene de la fecha y la auditoría comprueba que ambos coincidan.

Se calculan cuatro transformaciones de negocio:

1. `piezas_sobrantes = piezas_producidas - piezas_vendidas`.
2. `ingreso_total = piezas_vendidas * precio_unitario`.
3. `porcentaje_venta = piezas_vendidas / piezas_producidas * 100`.
4. `nivel_demanda`, clasificado a partir del porcentaje de venta.

Los resultados se guardan en [ventas_limpias.csv](data/clean/ventas_limpias.csv) y la comparación antes/después en [resumen_limpieza.json](data/clean/resumen_limpieza.json). La auditoría procesada incluye cero fechas inválidas y cero días de la semana inconsistentes.

Para importar otro CSV mediante el proceso, colocar una copia en `data/raw/ventas_sucias.csv` con las siete columnas de entrada y los formatos indicados, y ejecutar la limpieza y el entrenamiento descritos abajo.

## Aprendizaje automático

- **Entradas:** `producto`, `dia_semana`, `clima` y `precio_unitario`.
- **Objetivo:** `piezas_vendidas`, problema de regresión.
- **Partición:** 80 % para entrenamiento, 271 registros; 20 % para prueba, 68 registros, con `random_state=42`.
- **Preprocesamiento:** codificación de las categorías mediante OneHotEncoder dentro de cada Pipeline.
- **Selección:** menor RMSE en validación cruzada de cinco particiones del entrenamiento.

Las métricas de prueba se calculan sobre la partición reservada. Los resultados incluidos son:

| Modelo | RMSE validación | MAE prueba | RMSE prueba | R² prueba |
|---|---:|---:|---:|---:|
| Linear Regression | 17.9121 | 12.2540 | 17.6041 | 0.9368 |
| Random Forest | 15.6145 | 11.6769 | 16.7141 | 0.9430 |
| **Gradient Boosting** | **15.0351** | 12.2403 | 18.2125 | 0.9323 |

El seleccionado es **Gradient Boosting**, por su menor RMSE de validación. El Pipeline completo se almacena en `ml/modelo.pkl` y la comparación en [ml/metricas_modelos.json](ml/metricas_modelos.json). La tabla también se muestra en el dashboard.

La evaluación usa una partición aleatoria de datos sintéticos; estos resultados describen ese conjunto y esa partición.

## Obtener una predicción

En el dashboard, abrir la sección **Estimar ventas diarias**, elegir producto, día y clima, ingresar el precio y pulsar **Calcular venta estimada**.

También se puede usar la API:

```bash
curl -fsS -w '\n' \
  -H 'Content-Type: application/json' \
  -d '{"producto":"Concha","dia_semana":"Lunes","clima":"Soleado","precio_unitario":12}' \
  http://localhost:8001/predict
```

Con el modelo incluido, esa entrada produce **78 piezas estimadas**. La respuesta identifica el modelo y el contenedor que atendió la solicitud. Las predicciones se calculan cargando el modelo entrenado; el redondeo convierte el resultado a piezas enteras con un mínimo de cero.

| Método | Ruta | Función |
|---|---|---|
| GET | `/health` | Consultar el estado y la instancia |
| GET | `/opciones` | Consultar categorías admitidas por el modelo |
| GET | `/metricas` | Obtener el modelo seleccionado y las métricas |
| POST | `/predict` | Validar los cuatro campos y calcular la predicción |

## Regenerar datos y entrenar nuevamente

Este procedimiento es opcional para ejecutar la versión incluida. Los comandos siguientes son para Bash, incluido Git Bash en Windows, y se ejecutan desde la raíz del proyecto después de construir los servicios.

Primero obtener la ruta del proyecto y la imagen de la API:

```bash
RUTA_PROYECTO="$(pwd -W 2>/dev/null || pwd)"
IMAGEN_API="$(docker compose images -q api | head -n 1)"
```

Para volver a generar el conjunto sintético, reemplazando el CSV original:

```bash
MSYS_NO_PATHCONV=1 docker run --rm --mount "type=bind,source=$RUTA_PROYECTO,target=/app" "$IMAGEN_API" python data/generar_datos.py
```

Para limpiar el CSV y entrenar los tres modelos:

```bash
MSYS_NO_PATHCONV=1 docker run --rm --mount "type=bind,source=$RUTA_PROYECTO,target=/app" "$IMAGEN_API" python data/limpiar_datos.py
MSYS_NO_PATHCONV=1 docker run --rm --mount "type=bind,source=$RUTA_PROYECTO,target=/app" "$IMAGEN_API" python ml/train.py
```

Después reiniciar las API y el dashboard para cargar los archivos actualizados:

```bash
docker compose restart api app
docker compose ps
```

Esperar a que los servicios vuelvan al estado `healthy`. Si se utiliza otro conjunto de datos, las métricas y las predicciones pueden cambiar.

## Pruebas y documentación

La prueba de regresión de fechas verifica los tres formatos, fechas imposibles, consistencia del día de la semana y eliminación de duplicados. Con las variables del apartado anterior definidas:

```bash
MSYS_NO_PATHCONV=1 docker run --rm --mount "type=bind,source=$RUTA_PROYECTO,target=/app" "$IMAGEN_API" python -m unittest discover -s tests -v
```

La [documentación de arquitectura y pruebas](docs/arquitectura-nube.md) incluye los comandos y resultados de escalado, balanceo y recuperación, así como la propuesta de implementación en Kubernetes y AWS.

- [Diagrama de Docker Compose](docs/arquitectura-docker.png).
- [Diagrama de Kubernetes con nodos, Pods, Deployments, Services y réplicas](docs/arquitectura-kubernetes.png).
- [Reparto de trabajo](docs/reparto-trabajo.md).

La implementación comprobada utiliza Docker Compose. Kubernetes y AWS se presentan como propuesta de arquitectura.

## Estructura del proyecto

```text
api/             API de FastAPI
app/             Dashboard de Streamlit
data/raw/        CSV original
data/clean/      CSV procesado y auditoría
data/            Scripts de generación y limpieza
ml/              Entrenamiento, predicción por terminal, modelo y métricas
nginx/           Configuración del balanceador
docs/            Arquitectura, diagramas, pruebas y reparto de trabajo
tests/           Prueba de regresión de la limpieza
Dockerfile       Imagen personalizada de Python
docker-compose.yml  Servicios, red y montajes
requirements.txt Dependencias de Python
```

## Equipo y repositorio

- Pedro Sebastián Alba Garcia.
- Juan David Domínguez Mota.

El trabajo se integra mediante Pull Requests hacia `develop`. El historial y las evidencias de participación se consultan en el [repositorio de GitHub](https://github.com/AlbaEther/panaderia-prediccion-ventas).
