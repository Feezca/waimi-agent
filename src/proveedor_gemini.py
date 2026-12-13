"""Cliente reutilizable para la API REST de Gemini."""

from __future__ import annotations

import json
import os
from typing import Any

import requests

URL_BASE_PREDETERMINADA = "https://generativelanguage.googleapis.com/v1beta"
MODELO_PREDETERMINADO = "gemini-flash-latest"


class ErrorGemini(Exception):
    """Error al comunicarse con Gemini o al interpretar su respuesta."""

    def __init__(self, mensaje: str, status_code: int | None = None) -> None:
        super().__init__(mensaje)
        self.status_code = status_code


class ClienteGemini:
    """Cliente mínimo para generar texto o JSON con Gemini."""

    def __init__(
        self,
        api_key: str,
        modelo: str = MODELO_PREDETERMINADO,
        timeout_segundos: float = 30.0,
        url_base: str = URL_BASE_PREDETERMINADA,
    ) -> None:
        if not api_key or not api_key.strip():
            raise ValueError("La API key de Gemini es obligatoria.")
        if not modelo or not modelo.strip():
            raise ValueError("El modelo de Gemini es obligatorio.")

        self._api_key = api_key.strip()
        self.modelo = modelo.strip()
        self.timeout_segundos = timeout_segundos
        self.url_base = url_base.rstrip("/")

    @classmethod
    def desde_entorno(cls) -> ClienteGemini:
        """Crea el cliente usando GEMINI_API_KEY y GEMINI_MODEL."""
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("Falta la variable de entorno GEMINI_API_KEY.")
        return cls(
            api_key=api_key,
            modelo=os.getenv("GEMINI_MODEL", MODELO_PREDETERMINADO),
        )

    def generar_texto(self, prompt: str) -> str:
        """Envía un prompt y devuelve el texto generado por el modelo."""
        self._validar_prompt(prompt)
        return self._extraer_texto(self._enviar(self._payload(prompt)))

    def generar_json(
        self,
        prompt: str,
        esquema: dict[str, Any] | None = None,
        temperatura: float = 0.0,
    ) -> dict[str, Any]:
        """Envía un prompt en modo JSON y devuelve el objeto parseado."""
        self._validar_prompt(prompt)
        payload = self._payload(prompt)
        configuracion: dict[str, Any] = {
            "responseMimeType": "application/json",
            "temperature": temperatura,
        }
        if esquema is not None:
            configuracion["responseSchema"] = esquema
        payload["generationConfig"] = configuracion

        texto = self._extraer_texto(self._enviar(payload))
        try:
            datos = json.loads(texto)
        except json.JSONDecodeError as exc:
            raise ErrorGemini("Gemini no devolvió un JSON válido.") from exc

        if not isinstance(datos, dict):
            raise ErrorGemini("Gemini devolvió un JSON que no es un objeto.")
        return datos

    @staticmethod
    def _validar_prompt(prompt: str) -> None:
        if not prompt or not prompt.strip():
            raise ValueError("El prompt no puede estar vacío.")

    @staticmethod
    def _payload(prompt: str) -> dict[str, Any]:
        return {"contents": [{"parts": [{"text": prompt}]}]}

    def _enviar(self, payload: dict[str, Any]) -> dict[str, Any]:
        url = f"{self.url_base}/models/{self.modelo}:generateContent"
        try:
            respuesta = requests.post(
                url,
                headers={
                    "Content-Type": "application/json",
                    "X-goog-api-key": self._api_key,
                },
                json=payload,
                timeout=self.timeout_segundos,
            )
        except requests.RequestException as exc:
            raise ErrorGemini("No se pudo conectar con la API de Gemini.") from exc

        if respuesta.status_code >= 400:
            detalle = self._detalle_error(respuesta)
            raise ErrorGemini(
                f"Gemini respondió HTTP {respuesta.status_code}: {detalle}",
                status_code=respuesta.status_code,
            )

        try:
            datos = respuesta.json()
        except ValueError as exc:
            raise ErrorGemini("Gemini devolvió una respuesta que no es JSON.") from exc

        if not isinstance(datos, dict):
            raise ErrorGemini("Gemini devolvió una respuesta inesperada.")
        return datos

    def _detalle_error(self, respuesta: requests.Response) -> str:
        try:
            datos = respuesta.json()
        except ValueError:
            detalle = respuesta.text[:300].strip() or "sin detalle"
        else:
            detalle = "sin detalle"
            if isinstance(datos, dict):
                error = datos.get("error")
                if isinstance(error, dict):
                    mensaje = error.get("message")
                    if isinstance(mensaje, str) and mensaje.strip():
                        detalle = mensaje.strip()[:300]

        # La API key nunca debe terminar en logs o mensajes de error.
        return detalle.replace(self._api_key, "[REDACTED]")

    @staticmethod
    def _extraer_texto(datos: dict[str, Any]) -> str:
        candidatos = datos.get("candidates")
        if not isinstance(candidatos, list) or not candidatos:
            feedback = datos.get("promptFeedback")
            motivo = feedback.get("blockReason") if isinstance(feedback, dict) else None
            if motivo:
                raise ErrorGemini(f"Gemini bloqueó la solicitud: {motivo}.")
            raise ErrorGemini("Gemini no devolvió candidatos.")

        candidato = candidatos[0]
        if not isinstance(candidato, dict):
            raise ErrorGemini("Gemini devolvió un candidato inesperado.")

        contenido = candidato.get("content")
        if not isinstance(contenido, dict):
            raise ErrorGemini("Gemini no devolvió contenido.")

        partes = contenido.get("parts")
        if not isinstance(partes, list):
            raise ErrorGemini("Gemini no devolvió partes de contenido.")

        texto = "".join(
            parte.get("text", "")
            for parte in partes
            if isinstance(parte, dict) and isinstance(parte.get("text"), str)
        ).strip()
        if not texto:
            motivo = candidato.get("finishReason")
            if motivo:
                raise ErrorGemini(f"Gemini no devolvió texto (finishReason={motivo}).")
            raise ErrorGemini("Gemini devolvió un texto vacío.")
        return texto
