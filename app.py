"""
ESTIMADOR DE COSTOS PARAMÉTRICOS DE OBRA - APP WEB
CYSA Constructora Espacio y Forma
====================================================
Para correr localmente:
    pip install -r requirements.txt
    streamlit run app.py

Para publicar gratis (link público):
    1. Sube este archivo + requirements.txt a un repo de GitHub
    2. Entra a https://share.streamlit.io
    3. Conecta tu cuenta de GitHub y selecciona el repo
    4. Click "Deploy" -> te da un link tipo:
       https://tuapp.streamlit.app
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from fpdf import FPDF
from datetime import datetime
import io

# =========================================================
# CONFIGURACIÓN DE PÁGINA
# =========================================================
st.set_page_config(
    page_title="CYSA - Costos Paramétricos",
    page_icon="🏗️",
    layout="wide"
)

# =========================================================
# BASE DE DATOS DE COSTOS UNITARIOS (MXN/m2)
# Ajusta estos valores según tus índices actualizados
# =========================================================
COSTOS_UNITARIOS = {
    "vivienda":   {"economico": 7500,  "medio": 11500, "alto": 18000},
    "oficinas":   {"economico": 9500,  "medio": 14500, "alto": 22000},
    "comercial":  {"economico": 8500,  "medio": 13000, "alto": 20000},
    "industrial": {"economico": 6500,  "medio": 9500,  "alto": 14000},
    "escuela":    {"economico": 8000,  "medio": 12000, "alto": 17000},
    "hospital":   {"economico": 16000, "medio": 24000, "alto": 35000},
}

PARTIDAS = {
    "Preliminares y trazo":          0.03,
    "Cimentación":                   0.10,
    "Estructura":                    0.20,
    "Albañilería":                   0.15,
    "Instalación eléctrica":         0.08,
    "Instalación hidrosanitaria":    0.08,
    "Acabados":                      0.22,
    "Herrería, cancelería y vidrio": 0.07,
    "Pintura":                       0.04,
    "Limpieza y entrega":            0.03,
}

def factor_niveles(n):
    if n <= 1: return 1.00
    elif n <= 3: return 1.05
    elif n <= 6: return 1.10
    else: return 1.18

def calcular_escenario(tipo_obra, calidad, area_m2, niveles,
                        factor_ubicacion, pct_indirectos, pct_utilidad,
                        incluir_iva, iva):
    cu_base = COSTOS_UNITARIOS[tipo_obra][calidad]
    cu_ajustado = cu_base * factor_ubicacion * factor_niveles(niveles)
    costo_directo = cu_ajustado * area_m2
    costo_indirecto = costo_directo * pct_indirectos
    subtotal = costo_directo + costo_indirecto
    utilidad = subtotal * pct_utilidad
    subtotal_con_utilidad = subtotal + utilidad
    monto_iva = subtotal_con_utilidad * iva if incluir_iva else 0
    total = subtotal_con_utilidad + monto_iva
    return {
        "Escenario": calidad.capitalize(),
        "CU ajustado ($/m2)": round(cu_ajustado, 2),
        "Costo directo": round(costo_directo, 2),
        "Indirectos": round(costo_indirecto, 2),
        "Utilidad": round(utilidad, 2),
        "IVA": round(monto_iva, 2),
        "Total": round(total, 2),
        "Total $/m2": round(total / area_m2, 2),
    }

# =========================================================
# SIDEBAR - FORMULARIO DE ENTRADA
# =========================================================
st.sidebar.title("🏗️ Parámetros del Proyecto")

proyecto = st.sidebar.text_input("Nombre del proyecto", "Proyecto CYSA")
tipo_obra = st.sidebar.selectbox(
    "Tipo de obra",
    options=list(COSTOS_UNITARIOS.keys()),
    format_func=lambda x: x.capitalize()
)
area_m2 = st.sidebar.number_input("Área construida (m²)", min_value=1.0, value=250.0, step=10.0)
niveles = st.sidebar.number_input("Número de niveles", min_value=1, value=2, step=1)
factor_ubicacion = st.sidebar.slider("Factor de ubicación", 0.80, 1.30, 1.05, 0.01,
                                      help="Ajuste regional. 1.0 = referencia nacional")

st.sidebar.markdown("---")
pct_indirectos = st.sidebar.slider("% Indirectos", 0.0, 0.30, 0.15, 0.01)
pct_utilidad = st.sidebar.slider("% Utilidad", 0.0, 0.30, 0.12, 0.01)
incluir_iva = st.sidebar.checkbox("Incluir IVA (16%)", value=True)
iva = 0.16

calidad_ref = st.sidebar.selectbox(
    "Escenario de referencia (para desglose de partidas)",
    options=["economico", "medio", "alto"],
    index=1,
    format_func=lambda x: x.capitalize()
)

# =========================================================
# CÁLCULOS
# =========================================================
escenarios = ["economico", "medio", "alto"]
resultados = [
    calcular_escenario(tipo_obra, c, area_m2, niveles, factor_ubicacion,
                        pct_indirectos, pct_utilidad, incluir_iva, iva)
    for c in escenarios
]
df_escenarios = pd.DataFrame(resultados)

cu_ref = COSTOS_UNITARIOS[tipo_obra][calidad_ref] * factor_ubicacion * factor_niveles(niveles)
costo_directo_ref = cu_ref * area_m2
df_partidas = pd.DataFrame([
    {"Partida": p, "%": round(pct * 100, 1), "Monto": round(costo_directo_ref * pct, 2)}
    for p, pct in PARTIDAS.items()
]).sort_values("Monto", ascending=False).reset_index(drop=True)

# =========================================================
# ENCABEZADO
# =========================================================
st.title("🏗️ Estimador de Costos Paramétricos de Obra")
st.caption(f"**{proyecto}** | Tipo: {tipo_obra.capitalize()} | Área: {area_m2:,.0f} m² | Niveles: {niveles}")

col1, col2, col3 = st.columns(3)
total_medio = df_escenarios.loc[df_escenarios["Escenario"] == "Medio", "Total"].values[0]
total_min = df_escenarios["Total"].min()
total_max = df_escenarios["Total"].max()
col1.metric("Costo estimado (escenario medio)", f"${total_medio:,.0f}")
col2.metric("Rango mínimo (económico)", f"${total_min:,.0f}")
col3.metric("Rango máximo (alto)", f"${total_max:,.0f}")

st.markdown("---")

# =========================================================
# TABLA DE ESCENARIOS
# =========================================================
st.subheader("📊 Comparación de Escenarios")
st.dataframe(
    df_escenarios.style.format({
        "CU ajustado ($/m2)": "${:,.2f}",
        "Costo directo": "${:,.2f}",
        "Indirectos": "${:,.2f}",
        "Utilidad": "${:,.2f}",
        "IVA": "${:,.2f}",
        "Total": "${:,.2f}",
        "Total $/m2": "${:,.2f}",
    }),
    use_container_width=True
)

# =========================================================
# DASHBOARD - GRÁFICAS INTERACTIVAS (PLOTLY)
# =========================================================
st.markdown("---")
st.subheader("📈 Dashboard Visual")

g1, g2 = st.columns(2)

with g1:
    fig1 = px.bar(df_escenarios, x="Escenario", y="Total", text="Total",
                  title="Costo Total por Escenario", color="Escenario")
    fig1.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
    st.plotly_chart(fig1, use_container_width=True)

with g2:
    fig2 = px.bar(df_escenarios, x="Escenario", y="Total $/m2", text="Total $/m2",
                  title="Costo por m² según Escenario", color="Escenario")
    fig2.update_traces(texttemplate='$%{text:,.0f}', textposition='outside')
    st.plotly_chart(fig2, use_container_width=True)

g3, g4 = st.columns(2)

with g3:
    fig3 = px.pie(df_partidas, names="Partida", values="Monto",
                  title=f"Desglose por Partidas (escenario {calidad_ref})")
    st.plotly_chart(fig3, use_container_width=True)

with g4:
    fig4 = go.Figure()
    componentes = ["Costo directo", "Indirectos", "Utilidad", "IVA"]
    for comp in componentes:
        fig4.add_trace(go.Bar(name=comp, x=df_escenarios["Escenario"], y=df_escenarios[comp]))
    fig4.update_layout(barmode='stack', title="Composición del Costo por Escenario")
    st.plotly_chart(fig4, use_container_width=True)

# =========================================================
# TABLA DE PARTIDAS
# =========================================================
st.subheader(f"📋 Desglose de Partidas (escenario {calidad_ref})")
st.dataframe(
    df_partidas.style.format({"%": "{:.1f}%", "Monto": "${:,.2f}"}),
    use_container_width=True
)

# =========================================================
# EXPORTAR A EXCEL
# =========================================================
st.markdown("---")
st.subheader("⬇️ Exportar Resultados")

def generar_excel():
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='xlsxwriter') as writer:
        df_escenarios.to_excel(writer, sheet_name='Escenarios', index=False)
        df_partidas.to_excel(writer, sheet_name='Partidas', index=False)
    buffer.seek(0)
    return buffer

def generar_pdf():
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 16)
    pdf.cell(0, 10, "Estimación Paramétrica de Costos de Obra", ln=True, align="C")
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 8, f"Proyecto: {proyecto}", ln=True)
    pdf.cell(0, 8, f"Tipo de obra: {tipo_obra} | Área: {area_m2:,.0f} m2 | Niveles: {niveles}", ln=True)
    pdf.cell(0, 8, f"Fecha: {datetime.now().strftime('%d/%m/%Y')}", ln=True)
    pdf.ln(5)

    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 8, "Comparación de Escenarios", ln=True)
    pdf.set_font("Helvetica", "", 8)
    col_w = [22, 28, 28, 24, 22, 20, 26, 24]
    headers = list(df_escenarios.columns)
    pdf.set_fill_color(220, 220, 220)
    for h, w in zip(headers, col_w):
        pdf.cell(w, 7, h, border=1, fill=True)
    pdf.ln()
    for _, row in df_escenarios.iterrows():
        for val, w in zip(row, col_w):
            texto = f"{val:,.2f}" if isinstance(val, (int, float)) else str(val)
            pdf.cell(w, 7, texto, border=1)
        pdf.ln()

    pdf.ln(5)
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 8, f"Desglose de Partidas ({calidad_ref})", ln=True)
    pdf.set_font("Helvetica", "", 8)
    for h, w in zip(["Partida", "%", "Monto"], [90, 30, 40]):
        pdf.cell(w, 7, h, border=1, fill=True)
    pdf.ln()
    for _, row in df_partidas.iterrows():
        pdf.cell(90, 7, str(row["Partida"]), border=1)
        pdf.cell(30, 7, f"{row['%']:.1f}%", border=1)
        pdf.cell(40, 7, f"${row['Monto']:,.2f}", border=1)
        pdf.ln()

    return bytes(pdf.output(dest='S'))

col_a, col_b = st.columns(2)
with col_a:
    st.download_button(
        "📥 Descargar Excel",
        data=generar_excel(),
        file_name=f"costos_parametricos_{tipo_obra}.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
with col_b:
    st.download_button(
        "📥 Descargar PDF",
        data=generar_pdf(),
        file_name=f"costos_parametricos_{tipo_obra}.pdf",
        mime="application/pdf"
    )

st.markdown("---")
st.caption("Los costos unitarios son valores de referencia. Actualízalos en el código (COSTOS_UNITARIOS) con tus índices reales de CYSA.")
