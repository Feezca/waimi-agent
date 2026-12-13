"""Configuración compartida para las pruebas."""

from __future__ import annotations

import os
from pathlib import Path

import pytest
from dotenv import load_dotenv

from src.proveedor_gemini import MODELO_PREDETERMINADO, ClienteGemini

RAIZ_PROYECTO = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session")
def cliente_gemini() -> ClienteGemini:
    """Entrega un cliente real de Gemini solo para pruebas opt-in."""
    load_dotenv(RAIZ_PROYECTO / ".env")

    if os.getenv("RUN_GEMINI_INTEGRATION") != "1":
        pytest.skip(
            "Definí RUN_GEMINI_INTEGRATION=1 para ejecutar pruebas reales de Gemini."
        )

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        pytest.skip("Falta GEMINI_API_KEY en el entorno o en .env.")

    return ClienteGemini(
        api_key=api_key,
        modelo=os.getenv("GEMINI_MODEL", MODELO_PREDETERMINADO),
    )
