"""
Strict numeric parsing and unit extraction helpers for BIM attribute validation.
Distinguishes valid numeric measurements (with optional physical units) from
dirty/placeholder text values (e.g. "обновите поле", "#ОШИБКА", "N/A").
"""
import math
import re
from typing import Any, Optional, Tuple

# Whitelist of allowed physical units that may trail a numeric string (e.g., "192.17 kg")
_ALLOWED_UNITS = (
    "kg|кг|t|т|g|г|mg|мг|"
    "mm|мм|cm|см|dm|дм|km|км|m|м|"
    "m2|м2|m²|м²|sqm|кв\\.м|кв\\.\\s*м|"
    "m3|м3|m³|м³|cbm|куб\\.м|куб\\.\\s*м|"
    "pcs|шт\\.?|%"
)

# Strict number pattern: optional +/- sign, integer or decimal (. or ,), optional scientific notation,
# optionally followed by whitespace and a whitelisted unit at the very end.
_STRICT_NUM_RE = re.compile(
    rf"^\s*([+-]?(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:[eE][+-]?\d+)?)\s*({_ALLOWED_UNITS})?\s*$",
    re.IGNORECASE,
)

# Keywords indicating a property is inherently an identifier/label (never summed)
_IDENTIFIER_NAME_RE = re.compile(
    r"(?:^|[._/\s])(?:globalid|ifcguid|guid|id|name|имя|mark|марка|code|код|tag|поз|позиция|position|profile|профиль|standard|стандарт|location|description|описание|note|примечание)(?:$|[._/\s])",
    re.IGNORECASE,
)

# Keywords indicating a property is inherently quantitative/numeric
_QUANTITY_NAME_RE = re.compile(
    r"(?:volume|area|length|width|height|weight|mass|thickness|diameter|depth|perimeter|count|qty|quantity|ratio|density|load|"
    r"объем|объём|площадь|длина|ширина|высота|масса|вес|толщина|диаметр|глубина|периметр|количество|кол-во|общ\.?\s*вес)",
    re.IGNORECASE,
)


def is_value_present(val: Any) -> bool:
    """Return True if value is non-None, non-empty string, and not NaN."""
    if val is None:
        return False
    if isinstance(val, float) and math.isnan(val):
        return False
    if isinstance(val, str):
        return val.strip() != ""
    # Handle pandas/numpy NA/NaN safely
    try:
        if val != val:  # NaN check without importing pandas
            return False
    except Exception:
        pass
    return True


def parse_numeric_with_unit(val: Any) -> Tuple[Optional[float], str]:
    """
    Strictly parse a value into (float_value, unit_str).
    Returns (None, "") for empty values, booleans, or invalid/non-numeric text
    such as "обновите поле" or "123 ошибка".
    """
    if val is None or isinstance(val, bool):
        return None, ""

    if isinstance(val, (int, float)):
        fval = float(val)
        if math.isnan(fval) or math.isinf(fval):
            return None, ""
        return fval, ""

    if isinstance(val, str):
        s = val.strip()
        if not s:
            return None, ""
        m = _STRICT_NUM_RE.match(s)
        if not m:
            return None, ""
        num_part, unit_part = m.group(1), (m.group(2) or "").strip()
        try:
            fval = float(num_part.replace(",", "."))
            if math.isnan(fval) or math.isinf(fval):
                return None, ""
            return fval, unit_part
        except (ValueError, TypeError):
            return None, ""

    return None, ""


def is_identifier_property(full_path: str, display_name: str) -> bool:
    """Return True if attribute name clearly represents an ID, label, mark, or code."""
    return bool(_IDENTIFIER_NAME_RE.search(display_name) or _IDENTIFIER_NAME_RE.search(full_path))


def is_quantity_property(display_name: str) -> bool:
    """Return True if attribute name clearly represents a physical quantity or count."""
    return bool(_QUANTITY_NAME_RE.search(display_name))
