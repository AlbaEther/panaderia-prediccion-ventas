# Contenedores y arquitectura de MigaLab

MigaLab ejecuta el dashboard de Streamlit, la API de FastAPI y Nginx mediante Docker Compose. Las pruebas locales del 4 de diciembre de 2026 comprobaron el balanceo entre dos réplicas de la API y su recuperación automática después de terminar el proceso principal. La sección de Kubernetes y AWS describe una propuesta de despliegue.

## Arquitectura local con Docker Compose

![Arquitectura local de Docker Compose](arquitectura-docker.png)

El usuario abre el dashboard y consulta los datos procesados. Para mostrar las métricas, obtener las opciones y generar una predicción, el dashboard envía peticiones a Nginx. Nginx distribuye las peticiones entre las réplicas de la API. Cada réplica carga el mismo modelo entrenado y devuelve la estimación junto con su identificador de instancia.

| Servicio | Responsabilidad | Acceso desde el equipo |
|---|---|---|
| `app` | Dashboard, filtros, indicadores, gráficas, descarga CSV y formulario de predicción | `http://localhost:8502` |
| `nginx` | Entrada a la API y balanceo entre réplicas | `http://localhost:8001` |
| `api` | Validación de entradas, métricas y predicción con el modelo guardado | Puerto interno 8000 |

La red `panaderia` conecta los servicios. Dentro de ella, el dashboard utiliza `API_URL=http://nginx`. El modelo estima `piezas_vendidas` a partir de producto, día de la semana, clima y precio unitario.

### Almacenamiento persistente

- El montaje `./data/clean:/app/data/clean` mantiene el CSV limpio y el resumen de limpieza en el equipo.
- El montaje `./ml:/app/ml:ro` permite que las réplicas lean el mismo modelo y las mismas métricas desde la carpeta del proyecto.

Los archivos permanecen en el equipo al recrear los contenedores. El modelo se carga al iniciar cada API; después de reemplazarlo se deben reiniciar las réplicas para cargar la nueva versión.

### Comprobaciones de salud y reinicio

Compose espera a que las dependencias estén saludables: primero la API, después Nginx y finalmente el dashboard. Las comprobaciones usan `/health` para la API y `/_stcore/health` para Streamlit. La política `restart: unless-stopped` permite reiniciar el contenedor cuando termina su proceso principal. El estado `unhealthy` informa un problema de salud; por sí solo no equivale a la salida del proceso que activa esa política. Véase la [documentación de políticas de reinicio de Docker](https://docs.docker.com/engine/containers/start-containers-automatically/).

## Pruebas de escalado y balanceo

Desde la raíz del proyecto se levantan dos réplicas:

```bash
docker compose up -d --build --scale api=2 --wait
docker compose ps
```

Se observaron cuatro contenedores saludables: `app-1`, `nginx-1`, `api-1` y `api-2`, con el prefijo del proyecto `panaderia-prediccion-ventas`.

Para comprobar el balanceo se enviaron seis solicitudes:

```bash
for i in {1..6}; do
  curl -fsS -w '\n' \
    -H 'Content-Type: application/json' \
    -d '{"producto":"Concha","dia_semana":"Lunes","clima":"Soleado","precio_unitario":12}' \
    http://localhost:8001/predict
done
```

| Instancia observada | Solicitudes atendidas | Piezas estimadas por solicitud |
|---|---:|---:|
| `98ee4ba834da` | 3 | 78 |
| `9c00662f6af6` | 3 | 78 |

Las respuestas alternaron entre ambas instancias. Esto comprueba que Nginx distribuyó peticiones de predicción entre dos réplicas funcionales. Los identificadores corresponden a esta ejecución y pueden variar al recrear los contenedores.

## Prueba de recuperación automática

Se registró el estado inicial de `api-1`:

```bash
docker inspect --format 'reinicios={{.RestartCount}} | estado={{.State.Status}} | salud={{.State.Health.Status}}' panaderia-prediccion-ventas-api-1
```

Después se simuló una terminación controlada del proceso principal mediante `SIGINT`, enviado desde dentro del contenedor:

```bash
docker exec panaderia-prediccion-ventas-api-1 python -c "import os, signal; os.kill(1, signal.SIGINT)"
```

Tras esperar unos diez segundos se repitió la consulta, sin ejecutar un comando de arranque manual.

| Momento | Contador de reinicios | Estado | Salud |
|---|---:|---|---|
| Antes de terminar el proceso | 0 | `running` | `healthy` |
| Después de la recuperación | 1 | `running` | `healthy` |

Una nueva petición al servicio a través de Nginx devolvió 78 piezas para la misma entrada de prueba. El contador y el retorno al estado saludable comprobaron el reinicio automático de `api-1`.

En un ensayo previo con un contenedor temporal, `docker kill` lo dejó detenido con contador cero. Para esta demostración se utilizó la terminación del proceso desde dentro del contenedor, distinguiéndola de las paradas manuales descritas por Docker.

## Propuesta de arquitectura con Kubernetes

![Propuesta de Kubernetes en Amazon EKS](arquitectura-kubernetes.png)

La propuesta distribuye dos réplicas de la API entre dos nodos trabajadores. Las líneas continuas muestran el recorrido de las peticiones y la conexión al almacenamiento; las discontinuas representan administración de réplicas y montajes. Los archivos `.mmd` de esta carpeta contienen las fuentes editables de los diagramas.

| Elemento | Configuración propuesta | Función |
|---|---|---|
| Nodos | Dos Worker Nodes Linux | Alojar los Pods; repartir las réplicas de la API entre ambos nodos |
| Pods | Un Pod de Streamlit y dos Pods de FastAPI | Ejecutar los contenedores de la aplicación |
| Deployment `app` | Una réplica | Mantener el dashboard en ejecución |
| Deployment `api` | Dos réplicas | Mantener dos Pods de predicción |
| Service `app` | `ClusterIP`, puerto 8501 | Dar acceso interno al dashboard desde la entrada del clúster |
| Service `api` | `ClusterIP`, puerto 8000 | Ofrecer una dirección estable y distribuir conexiones a los Pods de API disponibles |
| Entrada | Ingress y AWS Application Load Balancer | Exponer el dashboard mediante HTTP o HTTPS |
| Almacenamiento | PVC `ReadWriteMany` con un PV de Amazon EFS | Compartir datos, modelo y métricas entre los Pods |

Los [Deployments](https://kubernetes.io/docs/concepts/workloads/controllers/deployment/) declaran la cantidad deseada de réplicas. Los [Services](https://kubernetes.io/docs/concepts/services-networking/service/) permiten acceder a los Pods mediante una dirección estable. El dashboard usaría `API_URL=http://api:8000`; el Service de la API asumiría el balanceo interno que Nginx realiza en Compose.

Se configuraría una regla de distribución entre nodos para separar los dos Pods de API. Las sondas `readinessProbe` y `livenessProbe` consultarían `/health`; en Streamlit consultarían `/_stcore/health`. La primera controla cuándo el Pod puede recibir tráfico y la segunda permite detectar un contenedor que necesita reiniciarse. Estas funciones se describen en la [documentación de sondas de Kubernetes](https://kubernetes.io/docs/tasks/configure-pod-container/configure-liveness-readiness-startup-probes/).

## Propuesta de despliegue en AWS

Se seleccionó AWS por sus servicios de registro de imágenes, Kubernetes administrado, balanceo y almacenamiento compartido.

1. **Publicar las imágenes en Amazon ECR.** Construir las imágenes desde el `Dockerfile`, asignarles una etiqueta de versión y publicarlas en el registro. [Amazon ECR](https://docs.aws.amazon.com/AmazonECR/latest/userguide/what-is-ecr.html) almacena imágenes que los nodos pueden descargar.
2. **Preparar Amazon EKS.** Crear un clúster con dos nodos trabajadores Linux y permisos para descargar las imágenes. [Amazon EKS](https://docs.aws.amazon.com/eks/latest/userguide/what-is-eks.html) proporciona Kubernetes administrado.
3. **Preparar el almacenamiento compartido.** Configurar Amazon EFS y su controlador CSI. Crear el volumen persistente y el PVC compartido, y colocar el CSV limpio, el resumen de limpieza, el modelo y sus métricas antes de iniciar la aplicación. El [controlador EFS CSI](https://docs.aws.amazon.com/eks/latest/userguide/efs-csi.html) permite montar EFS como almacenamiento persistente de los Pods.
4. **Crear Deployments y Services.** Usar una réplica para Streamlit y dos para FastAPI. Montar los datos en `/app/data/clean` y el modelo en `/app/ml`, mediante subdirectorios del volumen compartido. Configurar `API_URL`, las sondas y la distribución entre nodos.
5. **Configurar la entrada al dashboard.** Instalar AWS Load Balancer Controller y definir el Ingress. El controlador configura el [Application Load Balancer](https://docs.aws.amazon.com/eks/latest/userguide/alb-ingress.html) que recibe las peticiones externas.
6. **Validar el despliegue.** Comprobar Pods disponibles, acceso al dashboard, predicciones, almacenamiento y recuperación de réplicas. Comparar las salidas con las pruebas locales documentadas.

Esta propuesta cubre el diseño solicitado para Kubernetes y nube. Las pruebas ejecutadas corresponden al entorno local de Docker Compose.

## Evidencias para el PDF y el video

Incluir capturas de los cuatro contenedores saludables, las seis respuestas de balanceo, los contadores antes y después de la recuperación, y una predicción desde el dashboard con la tabla de métricas visible. Los dos diagramas PNG de esta carpeta pueden incorporarse al documento final. En el video deben demostrarse las operaciones y sus resultados reales.
