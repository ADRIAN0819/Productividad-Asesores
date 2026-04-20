import streamlit as st
import pandas as pd
import io
import math

st.set_page_config(page_title="Productividad de Agentes", layout="wide")

def format_seconds_to_hhmmss(seconds):
    if pd.isna(seconds):
        return "00:00:00"
    try:
        seconds = float(seconds)
    except (ValueError, TypeError):
        return "00:00:00"
        
    if math.isnan(seconds):
        return "00:00:00"
    
    hh = int(seconds // 3600)
    mm = int((seconds % 3600) // 60)
    ss = int(seconds % 60)
    return f"{hh:02d}:{mm:02d}:{ss:02d}"

st.title("Generador de Productividad de Agentes 📊")
st.markdown("Sube tus archivos para generar, visualizar y descargar el reporte de productividad de agentes.")

col1, col2 = st.columns(2)

with col1:
    ag_file = st.file_uploader("Sube el archivo AG.xlsx", type=['xlsx', 'xls'])
    
with col2:
    resumen_file = st.file_uploader("Sube el archivo CSV de Resumen de rendimiento", type=['csv'])

if ag_file and resumen_file:
    if st.button("Generar Reporte de Productividad", type="primary"):
        with st.spinner("Procesando datos..."):
            try:
                # 1. Leer archivo AG
                df_ag = pd.read_excel(ag_file, header=None)
                lista_ag = df_ag[0].dropna().astype(str).tolist()
                lista_ag = [ag.strip() for ag in lista_ag if str(ag).strip()]
                
                # 2. Leer archivo resumen
                try:
                    df_resumen = pd.read_csv(resumen_file, sep=';', encoding='utf-8')
                except UnicodeDecodeError:
                    # Reset pointer and try different encoding
                    resumen_file.seek(0)
                    df_resumen = pd.read_csv(resumen_file, sep=';', encoding='latin1')

                # Validar columnas
                columnas_necesarias = ['Nombre del agente', 'Contestadas', 'Saliente', 'Manejo medio']
                faltan_cols = [col for col in columnas_necesarias if col not in df_resumen.columns]
                
                if faltan_cols:
                    st.error(f"Faltan las siguientes columnas en el CSV: {', '.join(faltan_cols)}")
                else:
                    # Función para extraer el AG
                    def extract_ag(nombre):
                        nombre_str = str(nombre)
                        for ag in lista_ag:
                            if ag in nombre_str:
                                return ag
                        return None
                        
                    df_resumen['AG_matched'] = df_resumen['Nombre del agente'].apply(extract_ag)
                    df_filtrado = df_resumen[df_resumen['AG_matched'].notnull()].copy()
                    
                    if df_filtrado.empty:
                        st.warning("No se encontraron coincidencias de AG en el archivo de resumen.")
                    else:
                        # Limpieza de AG
                        df_ag_clean = df_ag[[0, 1]].dropna(subset=[0]).rename(columns={0: 'AG', 1: 'Nombre'})
                        df_ag_clean['AG'] = df_ag_clean['AG'].astype(str).str.strip()
                        
                        # Unir datos
                        df_resultado = pd.merge(df_filtrado, df_ag_clean, left_on='AG_matched', right_on='AG', how='left')
                        
                        df_resultado['Contestadas'] = df_resultado['Contestadas'].fillna(0).astype(int)
                        df_resultado['Saliente'] = df_resultado['Saliente'].fillna(0).astype(int)
                        df_resultado['Manejo Medio'] = df_resultado['Manejo medio'].apply(format_seconds_to_hhmmss)
                        
                        df_resultado = df_resultado[['AG', 'Nombre', 'Saliente', 'Contestadas', 'Manejo Medio']]
                        
                        st.success("¡Datos procesados exitosamente!")
                        
                        # Guardar temporalmente en sesión para visualización y descarga
                        st.session_state['df_resultado'] = df_resultado
                        
            except Exception as e:
                st.error(f"Ocurrió un error al procesar los archivos: {str(e)}")

# Sección de visualización y descarga
if 'df_resultado' in st.session_state:
    df_resultado = st.session_state['df_resultado']
    
    st.subheader("Vista Previa (Puedes filtrar y ordenar las columnas dando clic en los encabezados)")
    st.dataframe(df_resultado, use_container_width=True, hide_index=True)
    
    # Preparar Excel para descargar
    buffer = io.BytesIO()
    with pd.ExcelWriter(buffer, engine='openpyxl') as writer:
        df_resultado.to_excel(writer, index=False, sheet_name='Productividad')
    
    st.download_button(
        label="📥 Descargar Productividad_Agentes.xlsx",
        data=buffer.getvalue(),
        file_name="Productividad_Agentes.xlsx",
        mime="application/vnd.ms-excel",
        type="primary"
    )
