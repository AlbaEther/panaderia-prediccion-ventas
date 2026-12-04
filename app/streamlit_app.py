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