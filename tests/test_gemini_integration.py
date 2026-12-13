"""Pruebas opt-in contra la API real de Gemini."""

from __future__ import annotations

import json
from typing import Any

import pytest

from src.proveedor_gemini import ClienteGemini
from src.schemas import EstadoRelato, Salida, TipoSiniestro

pytestmark = pytest.mark.integration

ESQUEMA_SALIDA_GEMINI: dict[str, Any] = {
    "type": "object",
    "properties": {
        "es_siniestro": {"type": "boolean", "nullable": True},
        "estado_relato": {
            "type": "string",
            "enum": [estado.value for estado in EstadoRelato],
        },
        "tipo_siniestro": {
            "type": "string",
            "enum": [tipo.value for tipo in TipoSiniestro],
        },
        "relato_estructurado": {"type": "string"},
        "hechos_identificados": {
            "type": "array",
            "items": {"type": "string"},
        },
        "datos_faltantes": {
            "type": "array",
            "items": {"type": "string"},
        },
        "requiere_revision_humana": {"type": "boolean"},
        "confianza": {"type": "number"},
    },
    "required": [
        "es_siniestro",
        "estado_relato",
        "tipo_siniestro",
        "relato_estructurado",
        "hechos_identificados",
        "datos_faltantes",
        "requiere_revision_humana",
        "confianza",
    ],
    "propertyOrdering": [
        "es_siniestro",
        "estado_relato",
        "tipo_siniestro",
        "relato_estructurado",
        "hechos_identificados",
        "datos_faltantes",
        "requiere_revision_humana",
        "confianza",
    ],
}

PROMPT_CONTRATO = """\
Sos un asistente de recepción de denuncias de siniestros.
Devolvé únicamente un objeto JSON que cumpla el esquema indicado.
No inventes información que no esté en el relato.
Si un dato no fue mencionado, no lo completes: agregalo a datos_faltantes.
El campo requiere_revision_humana debe ser true.
Para este relato, identificá si es un siniestro, su tipo, la claridad del relato,
un resumen fiel, los hechos mencionados y los datos faltantes.

Relato:
"Ayer a la tarde, mientras estaba detenido en un semáforo, otro auto me chocó por detrás. Se rompió el paragolpes trasero. No hubo heridos."
"""


def test_gemini_genera_texto(cliente_gemini: ClienteGemini) -> None:
    texto = cliente_gemini.generar_texto("Respondé únicamente con la palabra OK.")
    assert "OK" in texto.upper()


def test_gemini_devuelve_contrato_salida_valido(
    cliente_gemini: ClienteGemini,
) -> None:
    datos = cliente_gemini.generar_json(
        PROMPT_CONTRATO,
        esquema=ESQUEMA_SALIDA_GEMINI,
    )

    # Se valida como JSON para reproducir el camino real del contrato.
    salida = Salida.model_validate_json(json.dumps(datos, ensure_ascii=False))

    assert salida.es_siniestro is True
    assert salida.tipo_siniestro is TipoSiniestro.COLISION
    assert salida.requiere_revision_humana is True
    assert salida.relato_estructurado
    assert 0.0 <= salida.confianza <= 1.0
