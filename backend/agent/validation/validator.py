from __future__ import annotations

from typing import Any

from agent.models import ValidationResult


class ResponseValidator:
    """Validacion de parametros, datos y completitud de respuestas del agente."""

    max_retries: int = 3

    # ------------------------------------------------------------------
    # Validacion de parametros de herramientas
    # ------------------------------------------------------------------

    def validate_tool_params(
        self,
        tool_name: str,
        params: dict[str, Any],
        schema: dict[str, Any],
    ) -> ValidationResult:
        """Valida los parametros de una llamada a herramienta contra su schema.

        ``schema`` debe seguir la convencion JSON Schema simplificada:
            {
                "type": "object",
                "properties": {
                    "campo": {"type": "string", "description": "..."},
                    ...
                },
                "required": ["campo"]
            }
        """
        errors: list[str] = []

        if not isinstance(params, dict):
            return ValidationResult(
                is_valid=False,
                errors=["Los parametros deben ser un diccionario"],
            )

        required: list[str] = schema.get("required", [])
        properties: dict[str, Any] = schema.get("properties", {})

        # Campos requeridos
        for field in required:
            if field not in params or params[field] is None:
                errors.append(
                    f"Campo requerido '{field}' no proporcionado "
                    f"en la herramienta '{tool_name}'"
                )

        # Tipos
        for key, value in params.items():
            if key in properties:
                expected_type: str | None = properties[key].get("type")
                if expected_type is not None and not self._check_type(
                    value, expected_type
                ):
                    errors.append(
                        f"Campo '{key}': se esperaba tipo '{expected_type}', "
                        f"se recibio {type(value).__name__}"
                    )

        return ValidationResult(is_valid=len(errors) == 0, errors=errors)

    # ------------------------------------------------------------------
    # Sanitizacion de datos para Sheets
    # ------------------------------------------------------------------

    def sanitize_sheet_data(self, data: dict[str, Any]) -> dict[str, Any]:
        """Limpia los datos antes de escribirlos en Google Sheets.

        Normaliza saltos de linea y aplica recursion segura sobre dicts y
        listas anidadas.
        """
        cleaned: dict[str, Any] = {}
        for key, value in data.items():
            if isinstance(value, str):
                cleaned[key] = value.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
            elif isinstance(value, dict):
                cleaned[key] = self.sanitize_sheet_data(value)
            elif isinstance(value, list):
                cleaned[key] = [
                    self.sanitize_sheet_data(item)
                    if isinstance(item, dict)
                    else item.replace("\r\n", " ").replace("\n", " ").replace("\r", " ")
                    if isinstance(item, str)
                    else item
                    for item in value
                ]
            else:
                cleaned[key] = value
        return cleaned

    # ------------------------------------------------------------------
    # Validacion de completitud de respuesta
    # ------------------------------------------------------------------

    def validate_response_completeness(
        self,
        response: str,
        required_fields: list[str],
    ) -> bool:
        """Verifica que todos los campos requeridos esten presentes en la
        respuesta textual del agente."""
        return all(field in response for field in required_fields)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _check_type(value: Any, expected_type: str) -> bool:
        type_map: dict[str, type | tuple[type, ...]] = {
            "string": str,
            "number": (int, float),
            "integer": int,
            "boolean": bool,
            "array": list,
            "object": dict,
        }
        py_type = type_map.get(expected_type)
        if py_type is None:
            # Tipo desconocido en el schema — no podemos validarlo
            return True
        return isinstance(value, py_type)
