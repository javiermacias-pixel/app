import streamlit as st
import pandas as pd
import plotly.express as px
from pathlib import Path

DATA_FILE = "data.csv"


@st.cache_data
def load_data():
    """Carga los datos desde CSV si existe, si no crea un DataFrame vacío."""
    file = Path(DATA_FILE)
    if file.exists():
        df = pd.read_csv(file, parse_dates=["Fecha"])
    else:
        df = pd.DataFrame(
            columns=["Tipo", "Fecha", "Categoría", "Descripción", "Importe"]
        )
        df["Fecha"] = pd.to_datetime(df["Fecha"])
    return df


def save_data(df):
    df.to_csv(DATA_FILE, index=False)


def main():
    st.set_page_config(page_title="Finanzas personales", layout="wide")
    st.title("💰 Finanzas personales con Streamlit")

    # Cargar datos
    df = load_data()

    # --- FORMULARIO NUEVO MOVIMIENTO ---
    st.subheader("Añadir movimiento")
    with st.form("nuevo_movimiento"):
        col1, col2 = st.columns(2)
        with col1:
            tipo = st.selectbox("Tipo", ["Ingreso", "Gasto"])
            fecha = st.date_input("Fecha")
            importe = st.number_input("Importe", min_value=0.0, step=1.0, format="%.2f")
        with col2:
            categoria = st.selectbox(
                "Categoría",
                [
                    "Salario",
                    "Alquiler",
                    "Supermercado",
                    "Ocio",
                    "Transporte",
                    "Otros",
                ],
            )
            descripcion = st.text_input("Descripción", "")

        submitted = st.form_submit_button("Guardar movimiento")

    if submitted:
        if importe <= 0:
            st.error("El importe debe ser mayor que 0.")
        else:
            nuevo = pd.DataFrame(
                {
                    "Tipo": [tipo],
                    "Fecha": [pd.to_datetime(fecha)],
                    "Categoría": [categoria],
                    "Descripción": [descripcion],
                    "Importe": [importe],
                }
            )
            df = pd.concat([df, nuevo], ignore_index=True)
            save_data(df)
            st.success("✅ Movimiento guardado correctamente.")
            st.experimental_rerun()

    st.markdown("---")

    # --- FILTROS EN SIDEBAR ---
    st.sidebar.header("Filtros")

    if not df.empty:
        min_date = df["Fecha"].min().date()
        max_date = df["Fecha"].max().date()
    else:
        min_date = max_date = pd.Timestamp.today().date()

    fecha_desde, fecha_hasta = st.sidebar.date_input(
        "Rango de fechas", [min_date, max_date]
    )

    tipo_filtro = st.sidebar.selectbox("Tipo", ["Todos", "Ingreso", "Gasto"])
    categorias = st.sidebar.multiselect(
        "Categorías", options=df["Categoría"].unique().tolist(), default=None
    )

    # Aplicar filtros
    if not df.empty:
        mask = (df["Fecha"].dt.date >= fecha_desde) & (
            df["Fecha"].dt.date <= fecha_hasta
        )

        if tipo_filtro != "Todos":
            mask &= df["Tipo"] == tipo_filtro

        if categorias:
            mask &= df["Categoría"].isin(categorias)

        df_filtrado = df[mask].copy()
    else:
        df_filtrado = df.copy()

    # --- RESUMEN NUMÉRICO ---
    st.subheader("Resumen")

    if df_filtrado.empty:
        st.info("No hay datos para los filtros seleccionados.")
    else:
        ingresos = df_filtrado.loc[df_filtrado["Tipo"] == "Ingreso", "Importe"].sum()
        gastos = df_filtrado.loc[df_filtrado["Tipo"] == "Gasto", "Importe"].sum()
        balance = ingresos - gastos

        col1, col2, col3 = st.columns(3)
        col1.metric("Total ingresos", f"{ingresos:,.2f} €")
        col2.metric("Total gastos", f"{gastos:,.2f} €")
        col3.metric("Balance", f"{balance:,.2f} €")

        # --- TABLA DE MOVIMIENTOS ---
        st.subheader("Movimientos")
        st.dataframe(
            df_filtrado.sort_values("Fecha", ascending=False),
            use_container_width=True,
        )

        # --- GRÁFICOS ---
        st.subheader("Gráficos")

        # Gastos por categoría
        gastos_df = df_filtrado[df_filtrado["Tipo"] == "Gasto"]
        if not gastos_df.empty:
            by_cat = gastos_df.groupby("Categoría")["Importe"].sum().reset_index()
            fig_cat = px.bar(
                by_cat,
                x="Categoría",
                y="Importe",
                title="Gastos por categoría",
            )
            st.plotly_chart(fig_cat, use_container_width=True)
        else:
            st.info("No hay gastos en el periodo filtrado.")

        # Evolución mensual del balance
        df_filtrado["Mes"] = df_filtrado["Fecha"].dt.to_period("M").dt.to_timestamp()
        ingresos_mes = (
            df_filtrado[df_filtrado["Tipo"] == "Ingreso"]
            .groupby("Mes")["Importe"]
            .sum()
        )
        gastos_mes = (
            df_filtrado[df_filtrado["Tipo"] == "Gasto"].groupby("Mes")["Importe"].sum()
        )
        balance_mes = (ingresos_mes - gastos_mes).reset_index()
        balance_mes.columns = ["Mes", "Balance"]

        if not balance_mes.empty:
            fig_bal = px.bar(
                balance_mes,
                x="Mes",
                y="Balance",
                title="Balance mensual",
            )
            st.plotly_chart(fig_bal, use_container_width=True)
        else:
            st.info("No hay datos suficientes para el gráfico de balance mensual.")


if __name__ == "__main__":
    main()
