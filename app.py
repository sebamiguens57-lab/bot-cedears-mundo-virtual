
import streamlit as st
import yfinance as yf
import pandas as pd
import plotly.graph_objects as go
import os
st.set_page_config(
    page_title="Mundo Virtual - CEDEARs",
    page_icon="📈",
    layout="wide"
)
ARCHIVO_OPERACIONES = "operaciones.csv"

def cargar_operaciones():
    if os.path.exists(ARCHIVO_OPERACIONES):
        return pd.read_csv(ARCHIVO_OPERACIONES).to_dict("records")
    return []

def guardar_operaciones(operaciones):
    pd.DataFrame(operaciones).to_csv(
        ARCHIVO_OPERACIONES,
        index=False
    )

ACTIVOS = {
    "Tesla": ("TSLA.BA", "TSLA"),
    "MercadoLibre": ("MELI.BA", "MELI"),
    "Google": ("GOOGL.BA", "GOOGL"),
    "Microsoft": ("MSFT.BA", "MSFT"),
    "NVIDIA": ("NVDA.BA", "NVDA")
}

@st.cache_data(ttl=300)
def obtener_datos(nombre):
    local, usa = ACTIVOS[nombre]

    for simbolo in [local, usa]:
        try:
            df = yf.Ticker(simbolo).history(
                period="6mo",
                interval="1d",
                auto_adjust=True
            )

            if not df.empty and len(df) >= 2:
                df = df.dropna(subset=["Close"]).copy()
                df["SMA20"] = df["Close"].rolling(20).mean()
                df["SMA50"] = df["Close"].rolling(50).mean()

                delta = df["Close"].diff()
                ganancias = delta.clip(lower=0).rolling(14).mean()
                perdidas = (-delta.clip(upper=0)).rolling(14).mean()
                rs = ganancias / perdidas.replace(0, float("nan"))
                df["RSI"] = 100 - (100 / (1 + rs))

                return df, simbolo

        except Exception:
            continue

    return pd.DataFrame(), None


st.title("📈 Mundo Virtual")
st.subheader("Analizador de CEDEARs")
st.caption("Análisis técnico y simulador de operaciones")

st.warning(
    "Herramienta experimental. Los datos pueden tener demoras. "
    "No constituye asesoramiento financiero ni envía órdenes reales."
)

if st.button("🔄 Actualizar cotizaciones"):
    st.cache_data.clear()

datos = {}
resumen = []

for nombre in ACTIVOS:
    df, simbolo = obtener_datos(nombre)

    if not df.empty:
        datos[nombre] = (df, simbolo)

        precio = float(df["Close"].iloc[-1])
        anterior = float(df["Close"].iloc[-2])
        variacion = (precio / anterior - 1) * 100
        rsi = df["RSI"].iloc[-1]
        sma20 = df["SMA20"].iloc[-1]
        sma50 = df["SMA50"].iloc[-1]

        resumen.append({
            "Activo": nombre,
            "Precio": round(precio, 2),
            "Variación %": round(variacion, 2),
            "RSI": round(rsi, 2) if pd.notna(rsi) else None,
            "Fuente": simbolo
        })

st.subheader("📊 Mercado")

if resumen:
    st.dataframe(
        pd.DataFrame(resumen),
        use_container_width=True,
        hide_index=True
    )
else:
    st.error("No se pudieron obtener cotizaciones. Intentá actualizar.")

st.divider()
st.subheader("🔍 Análisis individual")

if datos:
    activo = st.selectbox("Seleccionar CEDEAR", list(datos.keys()))
    df, simbolo = datos[activo]

    ultimo = df.iloc[-1]
    precio = float(ultimo["Close"])
    rsi = ultimo["RSI"]
    sma20 = ultimo["SMA20"]
    sma50 = ultimo["SMA50"]

    c1, c2, c3 = st.columns(3)
    c1.metric("Último precio", f"{precio:,.2f}")
    c2.metric("RSI (14)", f"{rsi:.2f}" if pd.notna(rsi) else "N/D")
    c3.metric("Fuente", simbolo)

    st.caption(
        "Los precios .BA corresponden al mercado local cuando "
        "hay datos disponibles. Si se utiliza el ticker de EE.UU., "
        "el precio está expresado en dólares."
    )

    figura = go.Figure()
    figura.add_trace(go.Scatter(
        x=df.index, y=df["Close"],
        name="Precio", line=dict(width=2)
    ))
    figura.add_trace(go.Scatter(
        x=df.index, y=df["SMA20"],
        name="Media 20 días"
    ))
    figura.add_trace(go.Scatter(
        x=df.index, y=df["SMA50"],
        name="Media 50 días"
    ))

    figura.update_layout(
        title=f"Evolución de {activo}",
        xaxis_title="Fecha",
        yaxis_title="Precio",
        height=400
    )
    st.plotly_chart(figura, use_container_width=True)

    st.subheader("🧠 Lectura técnica")

    if pd.notna(rsi) and pd.notna(sma20) and pd.notna(sma50):
        if precio > sma20 > sma50 and 45 <= rsi <= 70:
            st.success("Tendencia favorable según los indicadores.")
        elif rsi < 30:
            st.warning("RSI bajo: posible sobreventa. No garantiza rebote.")
        elif rsi > 70:
            st.warning("RSI elevado: posible sobrecompra.")
        elif precio < sma20 < sma50:
            st.error("Tendencia bajista según las medias.")
        else:
            st.info("Señal neutral: esperar más confirmaciones.")
    else:
        st.info("Todavía no hay suficientes datos para evaluar.")

st.divider()
st.subheader("💰 Simulador de operaciones")

st.caption("Calculá ganancias o pérdidas sin operar realmente.")

with st.form("simulador"):
    activo_sim = st.selectbox(
        "Activo",
        list(ACTIVOS.keys()),
        key="activo_sim"
    )

    compra = st.number_input(
        "Precio de compra",
        min_value=0.01,
        value=1000.0
    )

    venta = st.number_input(
        "Precio de venta",
        min_value=0.01,
        value=1010.0
    )

    cantidad = st.number_input(
        "Cantidad de CEDEARs",
        min_value=1,
        value=1
    )

    comision = st.number_input(
        "Comisión por operación (%)",
        min_value=0.0,
        max_value=10.0,
        value=0.4,
        step=0.1
    )

    calcular = st.form_submit_button("Calcular operación")

if calcular:
    inversion = compra * cantidad
    venta_total = venta * cantidad
    costo_compra = inversion * comision / 100
    costo_venta = venta_total * comision / 100

    resultado = venta_total - inversion - costo_compra - costo_venta
    porcentaje = resultado / inversion * 100

    st.metric("Resultado neto", f"$ {resultado:,.2f}")
    st.metric("Rentabilidad neta", f"{porcentaje:.2f}%")

    if resultado > 0:
        st.success("Operación simulada con ganancia.")
    elif resultado < 0:
        st.error("Operación simulada con pérdida.")
    else:
        st.info("Operación simulada sin ganancia ni pérdida.")
    if True:
        if "operaciones" not in st.session_state:
            st.session_state.operaciones = []

        st.session_state.operaciones.append({
            "Activo": activo_sim,
            "Compra": compra,
            "Venta": venta,
            "Cantidad": cantidad,
            "Resultado neto": round(resultado, 2)
        })  
        guardar_operaciones(st.session_state.operaciones)

st.divider()
st.subheader("📋 Registro de operaciones simuladas")

if "operaciones" not in st.session_state:
    st.session_state.operaciones = cargar_operaciones()

if st.session_state.operaciones:
    st.dataframe(
        pd.DataFrame(st.session_state.operaciones),
        use_container_width=True,
        hide_index=True
    )
else:
    st.info("Todavía no hay operaciones registradas.")

st.caption("Mundo Virtual | Analizador de CEDEARs | Versión inicial")
