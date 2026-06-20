# CONN-CURE — Instrucciones de Configuración y Ejecución

## Paso 1: Obtener clave de API de Anthropic

1. Ve a https://console.anthropic.com
2. Crea una cuenta o inicia sesión
3. Navega a "API Keys"
4. Crea una nueva clave
5. Copia la clave (empieza con `sk-ant-...`)

## Paso 2: Configurar App Password de Gmail (para reportes por email)

1. Ve a tu cuenta Google: https://myaccount.google.com
2. Seguridad → Verificación en 2 pasos (debe estar activada)
3. Seguridad → Contraseñas de aplicaciones
4. Selecciona: Correo + Windows → Generar
5. Copia la contraseña de 16 caracteres

## Paso 3: Editar config.py

Abre: `c:\DATA_LEAD_EC\PA\multiagente_conn\config.py`

Reemplaza:
```python
ANTHROPIC_API_KEY = "sk-ant-PON_TU_CLAVE_AQUI"
# → con tu clave real

EMAIL_PASSWORD = "PON_TU_APP_PASSWORD_GMAIL"
# → con tu App Password de Gmail (16 caracteres sin espacios)
```

## Paso 4: Instalar dependencias

Abre PowerShell y ejecuta:
```powershell
cd c:\DATA_LEAD_EC\PA\multiagente_conn
pip install anthropic requests
```

## Paso 5: Verificar configuración

```powershell
python main.py --test
```

Debe mostrar todos los checks en verde ✅

## Paso 6: Ejecutar el sistema

### Opción A — Un solo ciclo completo (recomendado para empezar):
```powershell
python main.py
```

### Opción B — Modo 24/7 (ejecuta cada 4 horas automáticamente):
```powershell
python main.py --continuo
```
O simplemente haz doble click en `ejecutar_continuo.bat`

### Opción C — Ejecutar solo un agente específico:
```powershell
python main.py --agente 1   # Solo literatura
python main.py --agente 3   # Solo diseño ARNm
python main.py --agente 8   # Solo director (necesita contexto de otros)
```

## Dónde ver los resultados

Todos los resultados se guardan en:
```
c:\DATA_LEAD_EC\PA\multiagente_conn\results\sesiones\
```

Archivos generados por ciclo:
- `YYYYMMDD_HHMMSS_literatura_analisis.md` — Análisis de literatura
- `YYYYMMDD_HHMMSS_genomica_analisis.md` — Análisis genómico
- `YYYYMMDD_HHMMSS_arnm_diseno_completo.md` — Diseño ARNm
- `YYYYMMDD_HHMMSS_inmunologia_analisis.md` — Estrategia inmune
- `YYYYMMDD_HHMMSS_bioinformatica_analisis.md` — Análisis computacional
- `YYYYMMDD_HHMMSS_clinico_estrategia_regulatoria.md` — Plan regulatorio
- `YYYYMMDD_HHMMSS_farmacologia_analisis.md` — Drug repurposing
- `YYYYMMDD_HHMMSS_director_blueprint_definitivo.md` — BLUEPRINT FINAL

## Costo estimado por ciclo

- Cada ciclo completo usa ~8 llamadas al modelo claude-opus-4-7
- Cada llamada usa ~16,000 tokens de salida + ~10,000 de razonamiento
- Costo estimado por ciclo: ~$5-15 USD dependiendo del uso
- En modo continuo (4h): ~$30-90 USD/día

Para reducir costos, cambia en config.py:
```python
CLAUDE_MODEL = "claude-sonnet-4-6"   # más barato, algo menos potente
```

## Mantenimiento

El sistema guardará automáticamente todos los resultados.
Revisa periódicamente la carpeta results/ para ver los avances.

El email de reporte llegará a ale.zam.flo@gmail.com cada 8 horas con:
- Hallazgos más importantes del ciclo
- Acciones recomendadas
- Estado del progreso

## Contacto

Sistema desarrollado para investigación científica (hipótesis in silico) del
Síndrome de Conn (Hiperaldosteronismo Primario / APA).

El sistema utiliza exclusivamente APIs públicas y gratuitas para
fuentes de datos biológicos. La clave de Anthropic es el único
servicio de pago requerido.
