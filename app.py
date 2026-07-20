import streamlit as st
import re
import pandas as pd
from io import StringIO
import numpy as np

# ---------------------------------------------------------------------------
# Configuración de la página
# ---------------------------------------------------------------------------
st.set_page_config(page_title="IOC Formatter", page_icon="🛡️", layout="centered")
st.title("🛡️ IOC Formatter")
st.caption("Pega tus IOCs, procésalos y descarga el CSV listo para usar.")

# ---------------------------------------------------------------------------
# Funciones de normalización y detección
# ---------------------------------------------------------------------------

def defang_to_real(ioc: str) -> str:
    """Convierte notación defangeada a texto real."""
    # Limpiar caracteres extra al inicio
    ioc = re.sub(r'^[\]\[]+', '', ioc)
    
    # Reemplazar esquemas defangeados
    ioc = ioc.replace("hxxps[://]", "https://")
    ioc = ioc.replace("hxxp[://]", "http://")
    ioc = ioc.replace("hxxps://", "https://")
    ioc = ioc.replace("hxxp://", "http://")
    
    # Limpiar el patrón ][http:// o ][https:// (texto basura antes del protocolo real)
    ioc = re.sub(r'\]\[https?://', '', ioc)
    
    # Reemplazar notaciones con corchetes
    ioc = ioc.replace("[.]", ".")
    ioc = ioc.replace("[:]", ":")
    ioc = ioc.replace("[@]", "@")
    
    # Limpiar corchetes extra después del protocolo
    ioc = re.sub(r'(https?://)\]', r'\1', ioc)
    
    # Limpiar corchetes aislados
    ioc = ioc.replace("][", "")
    ioc = ioc.replace("[", "")
    ioc = ioc.replace("]", "")
    
    return ioc


def detect_type(ioc: str) -> str:
    """Detecta automáticamente el tipo de IOC."""

    # SHA256: exactamente 64 caracteres hexadecimales
    if re.fullmatch(r"[0-9a-fA-F]{64}", ioc):
        return "sha256"

    # SHA1: exactamente 40 caracteres hexadecimales
    if re.fullmatch(r"[0-9a-fA-F]{40}", ioc):
        return "sha1"

    # MD5: exactamente 32 caracteres hexadecimales
    if re.fullmatch(r"[0-9a-fA-F]{32}", ioc):
        return "md5"

    # URL: comienza con http:// o https://
    if re.match(r"https?://", ioc, re.IGNORECASE):
        return "url"

    # Correo electrónico
    if re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", ioc):
        return "email_sender"

    # IPv6: contiene al menos dos ':' consecutivos o patrón típico de IPv6
    if re.fullmatch(
        r"([0-9a-fA-F]{1,4}:){1,7}[0-9a-fA-F]{1,4}"
        r"|([0-9a-fA-F]{1,4}:){1,7}:"
        r"|(:[0-9a-fA-F]{1,4}){1,7}"
        r"|::([fF]{4}(:0{1,4})?:)?(25[0-5]|(2[0-4]|1?[0-9])?[0-9])"
        r"(\.(25[0-5]|(2[0-4]|1?[0-9])?[0-9])){3}"
        r"|([0-9a-fA-F]{1,4}:){1,4}"
        r":(25[0-5]|(2[0-4]|1?[0-9])?[0-9])(\.(25[0-5]|(2[0-4]|1?[0-9])?[0-9])){3}"
        r"|::",
        ioc,
    ):
        return "ip"

    # IPv4
    if re.fullmatch(
        r"((25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)\.){3}(25[0-5]|2[0-4]\d|1\d{2}|[1-9]?\d)",
        ioc,
    ):
        return "ip"

    # Dominio: al menos un punto, sin espacios, sin / (no es URL sin esquema)
    if re.fullmatch(r"[a-zA-Z0-9]([a-zA-Z0-9\-\.]*[a-zA-Z0-9])?\.[a-zA-Z]{2,}", ioc):
        return "domain"

    # Tipo desconocido — se incluye igual para no perder el IOC
    return "unknown"


def process_iocs(raw_text: str, description: str) -> pd.DataFrame:
    """
    Procesa el texto crudo:
    1. Divide por líneas.
    2. Normaliza cada IOC (defang → real).
    3. Detecta el tipo.
    4. Construye el DataFrame con columnas Type, Object, Description.
    """
    rows = []
    for line in raw_text.splitlines():
        ioc = line.strip()
        if not ioc:          # Ignorar líneas vacías
            continue
        ioc_clean = defang_to_real(ioc)
        ioc_type  = detect_type(ioc_clean)
        rows.append({
            "Type":        ioc_type,
            "Object":      ioc_clean,
            "Description": description,
        })
    return pd.DataFrame(rows, columns=["Type", "Object", "Description"])


# ---------------------------------------------------------------------------
# Interfaz de usuario
# ---------------------------------------------------------------------------

raw_input = st.text_area(
    label="📋 Pega aquí tus IOCs (uno por línea):",
    height=300,
    placeholder=(
        "Ejemplos:\n"
        "hxxps://malicious[.]example[.]com/payload\n"
        "44d88612fea8a8f36de82e1278abb02f\n"
        "192.168.1.1\n"
        "evil@phishing.com"
    ),
)

description_input = st.text_input(
    label="📝 Descripción para todos los IOCs:",
value="IOCS procesados",
    help="Esta descripción se escribirá en la columna Description del CSV.",
)

# Botón principal
if st.button("⚙️ Procesar IOCs", type="primary"):
    if not raw_input.strip():
        st.warning("⚠️ El área de texto está vacía. Pega al menos un IOC.")
    elif not description_input.strip():
        st.warning("⚠️ La descripción está vacía. Escribe una descripción antes de procesar.")
    else:
        df = process_iocs(raw_input, description_input.strip())

        st.success(f"✅ Se procesaron **{len(df)}** IOC(s).")
        
        # Aplicar estilos: resaltar en rojo los "unknown"
        def highlight_unknown(row):
            if row['Type'] == 'unknown':
                return ['background-color: red; color: white'] * len(row)
            return [''] * len(row)
        
        styled_df = df.style.apply(highlight_unknown, axis=1)
        st.dataframe(styled_df, use_container_width=True)

        # Generar CSV en memoria
        csv_buffer = StringIO()
        df.to_csv(csv_buffer, index=False)
        csv_bytes = csv_buffer.getvalue().encode("utf-8")

        st.download_button(
            label="⬇️ Descargar iocs_formateados.csv",
            data=csv_bytes,
            file_name="iocs_formateados.csv",
            mime="text/csv",
        )
