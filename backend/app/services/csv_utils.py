"""CSV helpers shared by the export endpoints."""


def neutralise_cell(value: object) -> str:
    """Neutralise a CSV-injection cell by prefixing =, +, - or @ with a quote."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@"):
        return "'" + text
    return text
