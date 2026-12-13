# WaiMi

Asistente para la recepción y preparación de denuncias de siniestros de seguros.

Este repositorio implementa, por etapas, la capa de dominio y el futuro motor LLM que transforma la narración de un asegurado en un borrador estructurado para revisión humana.

## Alcance de la Etapa 1

La Etapa 1 implementa exclusivamente:

- Contratos Pydantic de entrada y salida.
- Enumeraciones del dominio.
- Validaciones de estructura, longitudes y coherencia.
- Pruebas automatizadas del contrato.

Todavía no se implementan el motor LLM, prompts definitivos, reintentos, medición de tokens o costos, API HTTP, frontend ni base de datos. La conexión con Gemini se valida únicamente mediante pruebas opt-in.

## Límites funcionales

- El sistema no determina cobertura, aprobación, rechazo ni liquidación de siniestros.
- No debe inventar información que el asegurado no haya proporcionado.
- Los datos faltantes se identifican; no se completan por suposición.
- Toda salida requiere revisión humana.

## Estructura

```text
waimi-agent/
├── README.md
├── pytest.ini
├── requirements.txt
├── requirements-dev.txt
├── .env.example
├── .gitignore
├── src/
│   ├── __init__.py
│   ├── proveedor_gemini.py
│   └── schemas.py
└── tests/
    ├── casos_prueba.json
    ├── conftest.py
    ├── test_gemini_integration.py
    └── test_schemas.py
```

`prompts/` y `src/motor.py` quedan reservados para la Etapa 2.

## Contrato

### Entrada

- `relato_cliente`: narración del asegurado, entre 3 y 5000 caracteres después de recortar espacios externos.
- `tipo_siniestro_declarado`: clasificación opcional declarada por el cliente.

### Salida

- `es_siniestro`: `True`, `False` o `None`. `None` se usa únicamente cuando no puede determinarse si el relato refiere a un siniestro.
- `estado_relato`: claridad de la narración (`claro`, `ambiguo`, `contradictorio`), independiente de la detección de siniestro.
- `tipo_siniestro`: `colision`, `robo`, `incendio`, `cristales`, `otro` o `no_identificado`.
- `relato_estructurado`: descripción fiel y ordenada, entre 1 y 1500 caracteres.
- `hechos_identificados`: hechos mencionados expresamente.
- `datos_faltantes`: datos que aportarían contexto, sin imponer requisitos universales.
- `requiere_revision_humana`: obligatorio y siempre `True` en esta etapa.
- `confianza`: estimación entre 0 y 1; no es una probabilidad calibrada.

### Reglas de coherencia

- Si `es_siniestro` es `False` o `None`, `tipo_siniestro` debe ser `no_identificado`.
- Si `es_siniestro` es `None`, `estado_relato` no puede ser `claro`.
- Un siniestro identificado puede tener `estado_relato` `ambiguo` o `contradictorio`.
- Los campos no declarados en el contrato se rechazan.

## Instalación y pruebas

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

La suite anterior es offline. Las pruebas de integración con Gemini se omiten salvo que se habiliten explícitamente.

## Integración real con Gemini (opt-in)

`src/proveedor_gemini.py` encapsula la llamada REST a Gemini y puede reutilizarse en la Etapa 2.

Configurá un `.env` local, que está ignorado por Git:

```text
GEMINI_API_KEY=tu_credencial
GEMINI_MODEL=gemini-flash-latest
```

Para ejecutar las pruebas reales:

```powershell
$env:RUN_GEMINI_INTEGRATION = "1"
python -m pytest -m integration -q
```

Estas pruebas validan:

- Conectividad con la API real.
- Que Gemini devuelva un JSON compatible con el contrato `Salida`.

Consumen cuota real y requieren conexión a internet. No se deben versionar `.env`, credenciales ni respuestas de la API.

## Estado

Etapa 1 implementada, más una prueba de integración opt-in con Gemini. El motor LLM, los prompts definitivos, los reintentos y la API HTTP no forman parte de esta entrega.
