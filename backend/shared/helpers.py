"""Funciones auxiliares compartidas."""


def column_letter(n: int) -> str:
    """Convierte indice 1-based a letra de columna (1 -> A, 27 -> AA)."""
    result = ""
    while n > 0:
        n, remainder = divmod(n - 1, 26)
        result = chr(65 + remainder) + result
    return result
