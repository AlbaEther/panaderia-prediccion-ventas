import streamlit as st
import pandas as pd
import plotly.express as px
import json
import os
import requests
import joblib

st.set_page_config(page_title="Panadería - Ventas", page_icon="🥐", layout="wide")
st.title("🥐 Sistema de Análisis y Predicción de Producción — Panadería")
st.markdown("Planificación diaria de piezas para reducir sobrantes y evitar agotamientos.")

@st.cache_data
def cargar_datos():
    df = pd.read_csv("data/clean/ventas_limpias.csv")
    with open("data/clean/resumen_limpieza.json", "r", encoding="utf-8") as f:
        resumen = json.load(f)
    return df, resumen

df, resumen = cargar_datos()

with st.expander("🧹 Ver auditoría de limpieza de datos (Antes vs. Después)", expanded=False):
    col_a, col_b = st.columns(2)
    with col_a:
        st.subheader("Datos Crudos (Antes)")
        st.json(resumen["antes"])
    with col_b:
        st.subheader("Datos Procesados (Después)")
        st.json(resumen["despues"])