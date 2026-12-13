"""Contratos de entrada y salida para el procesamiento de denuncias de siniestros."""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StringConstraints,
    field_validator,
    model_validator,
)

LONGITUD_MINIMA_RELATO = 3
LONGITUD_MAXIMA_RELATO = 5000
LONGITUD_MAXIMA_RELATO_ESTRUCTURADO = 1500

TextoNoVacio = Annotated[str, StringConstraints(min_length=1)]


class TipoSiniestro(str, Enum):
    """Clasificación provisional de siniestros, enfocada inicialmente en automotor."""

    COLISION = "colision"
    ROBO = "robo"
    INCENDIO = "incendio"
    CRISTALES = "cristales"
    OTRO = "otro"
    NO_IDENTIFICADO = "no_identificado"


class EstadoRelato(str, Enum):
    """Claridad del relato, independiente de si corresponde a un siniestro."""

    CLARO = "claro"
    AMBIGUO = "ambiguo"
    CONTRADICTORIO = "contradictorio"


class Entrada(BaseModel):
    """Datos que recibe el motor a partir de la narración del asegurado."""

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    relato_cliente: str = Field(
        min_length=LONGITUD_MINIMA_RELATO,
        max_length=LONGITUD_MAXIMA_RELATO,
        description="Narración original proporcionada por el asegurado.",
    )
    tipo_siniestro_declarado: TipoSiniestro | None = Field(
        default=None,
        description="Clasificación declarada por el cliente, si la informó.",
    )


class Salida(BaseModel):
    """Borrador estructurado que el motor devuelve para revisión humana."""

    model_config = ConfigDict(
        strict=True,
        extra="forbid",
        str_strip_whitespace=True,
    )

    es_siniestro: bool | None = Field(
        description=(
            "True si el relato parece una denuncia procesable; False si no lo es; "
            "None solo si no puede determinarse."
        )
    )
    estado_relato: EstadoRelato = Field(
        description="Claridad de la narración, independiente de la detección de siniestro."
    )
    tipo_siniestro: TipoSiniestro = Field(
        description="Clasificación identificada o NO_IDENTIFICADO.",
    )
    relato_estructurado: str = Field(
        min_length=1,
        max_length=LONGITUD_MAXIMA_RELATO_ESTRUCTURADO,
        description="Descripción ordenada y fiel a lo narrado, sin inferencias.",
    )
    hechos_identificados: list[TextoNoVacio] = Field(
        description="Hechos mencionados expresamente por el asegurado.",
    )
    datos_faltantes: list[TextoNoVacio] = Field(
        description=(
            "Datos que aportarían contexto para este relato. "
            "No es una lista universal de requisitos."
        ),
    )
    requiere_revision_humana: bool = Field(
        description="Indicador de revisión obligatoria; en esta etapa siempre es True.",
    )
    confianza: float = Field(
        ge=0.0,
        le=1.0,
        allow_inf_nan=False,
        description="Estimación del modelo, no una probabilidad calibrada.",
    )

    @field_validator("requiere_revision_humana")
    @classmethod
    def exigir_revision_humana(cls, valor: bool) -> bool:
        # Restricción de negocio: ninguna salida se considera definitiva sin revisión.
        if valor is not True:
            raise ValueError("La revisión humana es obligatoria en esta etapa.")
        return valor

    @model_validator(mode="after")
    def validar_coherencia(self) -> Salida:
        if (
            self.es_siniestro is not True
            and self.tipo_siniestro is not TipoSiniestro.NO_IDENTIFICADO
        ):
            raise ValueError(
                "Si no se determina que el relato es un siniestro, "
                "el tipo debe ser NO_IDENTIFICADO."
            )

        if self.es_siniestro is None and self.estado_relato is EstadoRelato.CLARO:
            raise ValueError(
                "Si no puede determinarse si el relato es un siniestro, "
                "el estado del relato no puede ser CLARO."
            )

        return self
