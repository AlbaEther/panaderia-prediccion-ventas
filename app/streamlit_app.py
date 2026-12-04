import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import requests
import joblib

st.set_page_config(page_title="Panadería - Ventas", page_icon="🥐", layout="wide")
st.title("Sistema de Análisis y Predicción de Producción — Panadería")
st.markdown("Planificación diaria de piezas para reducir sobrantes y evitar agotamientos.")

@st.cache_data
def cargar_datos():
    df = pd.read_csv("data/clean/ventas_limpias.csv")
    with open("data/clean/resumen_limpieza.json", "r", encoding="utf-8") as f:
        resumen = json.load(f)
    return df, resumen

df, resumen = cargar_datos()

with st.expander("Ver auditoría de limpieza de datos (Antes vs. Después)", expanded=False):
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Datos Crudos (Antes)")
        st.json(resumen["antes"])
    with col_b:
        st.subheader("Datos Procesados (Después)")
        st.json(resumen["despues"])

st.sidebar.header("Filtros Interactivos")
productos_sel = st.sidebar.multiselect("1. Producto:", sorted(df["producto"].unique()), default=sorted(df["producto"].unique()))
dias_sel = st.sidebar.multiselect("2. Día de la semana:", ["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"], default=["Lunes", "Martes", "Miercoles", "Jueves", "Viernes", "Sabado", "Domingo"])
climas_sel = st.sidebar.multiselect("3. Clima:", sorted(df["clima"].unique()), default=sorted(df["clima"].unique()))

df_filtrado = df[
    (df["producto"].isin(productos_sel)) &
    (df["dia_semana"].isin(dias_sel)) &
    (df["clima"].isin(climas_sel))
]

if df_filtrado.empty:
    st.warning("No hay registros con los filtros seleccionados.")
    st.stop()

st.subheader("Indicadores Clave de Producción y Ventas (KPIs)")
k1, k2, k3, k4, k5, k6 = st.columns(6)

total_producidas = int(df_filtrado["piezas_producidas"].sum())
total_vendidas = int(df_filtrado["piezas_vendidas"].sum())
total_sobrantes = int(df_filtrado["piezas_sobrantes"].sum())
ingresos_totales = float(df_filtrado["ingreso_total"].sum())
aprovechamiento_prom = float(df_filtrado["porcentaje_venta"].mean())
ticket_promedio = float(df_filtrado["ingreso_total"].mean())

k1.metric("Piezas Producidas", f"{total_producidas:,}")
k2.metric("Piezas Vendidas", f"{total_vendidas:,}")
k3.metric("Piezas Sobrantes", f"{total_sobrantes:,}", delta=f"-{total_sobrantes}", delta_color="inverse")
k4.metric("Ingresos Totales", f"${ingresos_totales:,.2f}")
k5.metric("Aprovechamiento Prom.", f"{aprovechamiento_prom:.1f}%")
k6.metric("Ingreso Prom. / Reg.", f"${ticket_promedio:,.2f}")
st.divider()

st.subheader("Análisis Visual de Demanda y Merma")
g1, g2 = st.columns(2)

with g1:
    df_prod = df_filtrado.groupby("producto")[["piezas_vendidas", "piezas_sobrantes"]].sum().reset_index()
    fig1 = px.bar(df_prod, x="producto", y=["piezas_vendidas", "piezas_sobrantes"], barmode="group", title="1. Vendidas vs. Sobrantes por Producto (Barras)")
    st.plotly_chart(fig1, use_container_width=True)

with g2:
    df_fecha = df_filtrado.groupby("fecha")["ingreso_total"].sum().reset_index()
    fig2 = px.line(df_fecha, x="fecha", y="ingreso_total", markers=True, title="2. Tendencia Diaria de Ingresos (Líneas)")
    st.plotly_chart(fig2, use_container_width=True)

g3, g4 = st.columns(2)
with g3:
    df_pie = df_filtrado.groupby("producto")["ingreso_total"].sum().reset_index()
    fig3 = px.pie(df_pie, names="producto", values="ingreso_total", hole=0.4, title="3. Participación de Ingresos (Dona)")
    st.plotly_chart(fig3, use_container_width=True)

with g4:
    fig4 = px.box(df_filtrado, x="dia_semana", y="piezas_vendidas", color="dia_semana", title="4. Dispersión por Día (Boxplot)")
    st.plotly_chart(fig4, use_container_width=True)

g5, g6 = st.columns(2)
with g5:
    fig5 = px.scatter(df_filtrado, x="piezas_producidas", y="piezas_vendidas", color="clima", size="precio_unitario", hover_data=["producto"], title="5. Producción vs. Venta por Clima (Dispersión)")
    st.plotly_chart(fig5, use_container_width=True)

with g6:
    fig6 = px.histogram(df_filtrado, x="nivel_demanda", color="nivel_demanda", title="6. Frecuencia de Nivel de Demanda (Histograma)")
    st.plotly_chart(fig6, use_container_width=True)

st.subheader("📥 Exportar Datos Filtrados")
csv_descarga = df_filtrado.to_csv(index=False).encode("utf-8")
st.download_button(
    label="Descargar reporte filtrado en CSV",
    data=csv_descarga,
    file_name="reporte_panaderia_filtrado.csv",
    mime="text/csv"
)