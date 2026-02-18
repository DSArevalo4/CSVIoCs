# CSVIoCs

Streamlit app para formatear IOCs en CSV listo para usar.

## Uso

```bash
pip install streamlit pandas
streamlit run app.py
```

Pega tus IOCs (uno por línea), presiona **Procesar IOCs** y descarga `iocs_formateados.csv`.

## Formatos soportados

| Tipo | Ejemplo |
|------|---------|
| sha256 | `44d88612...` (64 hex) |
| sha1 | `da39a3ee...` (40 hex) |
| md5 | `d41d8cd9...` (32 hex) |
| url | `https://evil.com/payload` |
| domain | `malicious.com` |
| ip | `192.168.1.1` / IPv6 |
| email_sender | `evil@phishing.com` |

Soporta notación defangeada: `hxxps://`, `[.]`

## Output CSV

```
Type,Object,Description
url,https://evil.com,CIC nemesis
```
