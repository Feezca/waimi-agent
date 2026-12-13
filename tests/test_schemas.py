"""Pruebas del contrato Pydantic correspondiente a la Etapa 1."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import ValidationError

from src.schemas import (
    LONGITUD_MAXIMA_RELATO,
    LONGITUD_MAXIMA_RELATO_ESTRUCTURADO,
    LONGITUD_MINIMA_RELATO,
    EstadoRelato,
    Entrada,
    Salida,
    TipoSiniestro,
)

CASOS = json.loads(
    Path(__file__).with_name("casos_prueba.json").read_text(encoding="utf-8")
)


def validar_json(modelo: type[Entrada] | type[Salida], payload: dict[str, Any]):
    """Valida un payload como JSON, igual que lo hará el motor con la salida del LLM."""
    return modelo.model_validate_json(json.dumps(payload, ensure_ascii=False))


def salida_base(**cambios: Any) -> dict[str, Any]:
    """Devuelve una salida válida sobre la que se aplican cambios puntuales."""
    payload = {
        "es_siniestro": True,
        "estado_relato": "claro",
        "tipo_siniestro": "colision",
        "relato_estructurado": "El asegurado reporta una colisión.",
        "hechos_identificados": [],
        "datos_faltantes": [],
        "requiere_revision_humana": True,
        "confianza": 0.5,
    }
    payload.update(cambios)
    return payload


@pytest.mark.parametrize("caso", CASOS["entrada"], ids=lambda caso: caso["nombre"])
def test_casos_entrada(caso: dict[str, Any]) -> None:
    if caso["valido"]:
        validar_json(Entrada, caso["payload"])
    else:
        with pytest.raises(ValidationError):
            validar_json(Entrada, caso["payload"])


@pytest.mark.parametrize("caso", CASOS["salida"], ids=lambda caso: caso["nombre"])
def test_casos_salida(caso: dict[str, Any]) -> None:
    if caso["valido"]:
        validar_json(Salida, caso["payload"])
    else:
        with pytest.raises(ValidationError):
            validar_json(Salida, caso["payload"])


def test_entrada_limites_de_longitud() -> None:
    Entrada.model_validate({"relato_cliente": "a" * LONGITUD_MINIMA_RELATO})
    Entrada.model_validate({"relato_cliente": "a" * LONGITUD_MAXIMA_RELATO})

    with pytest.raises(ValidationError):
        Entrada.model_validate({"relato_cliente": "a" * (LONGITUD_MINIMA_RELATO - 1)})
    with pytest.raises(ValidationError):
        Entrada.model_validate({"relato_cliente": "a" * (LONGITUD_MAXIMA_RELATO + 1)})


def test_entrada_recorta_espacios_externos() -> None:
    entrada = Entrada.model_validate({"relato_cliente": "  Choque  "})
    assert entrada.relato_cliente == "Choque"


@pytest.mark.parametrize("tipo", list(TipoSiniestro))
def test_entrada_acepta_todos_los_tipos_declarados(tipo: TipoSiniestro) -> None:
    entrada = Entrada.model_validate(
        {
            "relato_cliente": "Denuncia de prueba.",
            "tipo_siniestro_declarado": tipo,
        }
    )
    assert entrada.tipo_siniestro_declarado is tipo


def test_salida_limites_relato_estructurado() -> None:
    validar_json(
        Salida,
        salida_base(relato_estructurado="a" * LONGITUD_MAXIMA_RELATO_ESTRUCTURADO),
    )

    with pytest.raises(ValidationError):
        validar_json(Salida, salida_base(relato_estructurado=""))
    with pytest.raises(ValidationError):
        validar_json(
            Salida,
            salida_base(
                relato_estructurado="a" * (LONGITUD_MAXIMA_RELATO_ESTRUCTURADO + 1)
            ),
        )


@pytest.mark.parametrize("confianza", [0.0, 1.0])
def test_salida_acepta_confianza_en_los_limites(confianza: float) -> None:
    validar_json(Salida, salida_base(confianza=confianza))


@pytest.mark.parametrize("confianza", [-0.01, 1.01])
def test_salida_rechaza_confianza_fuera_de_rango(confianza: float) -> None:
    with pytest.raises(ValidationError):
        validar_json(Salida, salida_base(confianza=confianza))


@pytest.mark.parametrize("confianza", [float("nan"), float("inf"), float("-inf")])
def test_salida_rechaza_confianza_no_finita(confianza: float) -> None:
    payload = {
        "es_siniestro": True,
        "estado_relato": EstadoRelato.CLARO,
        "tipo_siniestro": TipoSiniestro.COLISION,
        "relato_estructurado": "El asegurado reporta una colisión.",
        "hechos_identificados": [],
        "datos_faltantes": [],
        "requiere_revision_humana": True,
        "confianza": confianza,
    }
    with pytest.raises(ValidationError):
        Salida.model_validate(payload)


def test_siniestro_identificado_puede_tener_relato_ambiguo() -> None:
    salida = validar_json(
        Salida,
        salida_base(estado_relato="ambiguo", tipo_siniestro="colision"),
    )
    assert salida.es_siniestro is True
    assert salida.estado_relato is EstadoRelato.AMBIGUO
    assert salida.tipo_siniestro is TipoSiniestro.COLISION


def test_salida_serializacion_ida_y_vuelta() -> None:
    original = validar_json(
        Salida,
        salida_base(
            tipo_siniestro="robo",
            hechos_identificados=["Robo del vehículo."],
            datos_faltantes=["Lugar del hecho."],
        ),
    )
    serializada = original.model_dump_json()
    recuperada = Salida.model_validate_json(serializada)
    assert recuperada == original


def test_esquema_json_exige_todos_los_campos_de_salida() -> None:
    esquema = Salida.model_json_schema()
    assert esquema["additionalProperties"] is False
    assert set(esquema["required"]) == {
        "es_siniestro",
        "estado_relato",
        "tipo_siniestro",
        "relato_estructurado",
        "hechos_identificados",
        "datos_faltantes",
        "requiere_revision_humana",
        "confianza",
    }
