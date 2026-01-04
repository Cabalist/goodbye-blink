"""Response parsing utilities."""

import logging

from goodbye_blink.constants import ERROR_MESSAGES, ERROR_PREFIX

logger = logging.getLogger("goodbye_blink")


def decode_response(data: bytes | None) -> str | None:
    """
    Decode raw response bytes to printable ASCII string.
    """
    if not data:
        return None
    try:
        text = data.decode("ascii", errors="ignore").strip()
        text = "".join(c for c in text if c.isprintable())
        return text if text else None
    except Exception as e:
        logger.exception(f"Failed to decode response: {e}")
        return None


def parse_status(status_str: str | None) -> dict[str, str]:
    """
    Parse status string like 'HV=H1.0,SV=V1.01,VOLT=7680mv,DPI=384,'
    """
    result: dict[str, str] = {}
    if not status_str:
        return result
    for part in status_str.split(","):
        if "=" in part:
            key, value = part.split("=", 1)
            result[key.strip()] = value.strip()
    return result


def voltage_to_percent(voltage_mv: int) -> float:
    """
    Convert 2-cell Li-ion voltage to percentage.

    Range: 6000mV (empty) to 8400mV (full)
    """
    min_mv = 6000
    max_mv = 8400
    percent = (voltage_mv - min_mv) / (max_mv - min_mv) * 100
    return max(0.0, min(100.0, percent))


def parse_error_response(data: bytes) -> str | None:
    """
    Parse error from printer response.

    Returns error message string, or None if no error/error cleared.
    Error format: 6572723A XX (where XX is error code byte)
    """
    if not data or ERROR_PREFIX not in data:
        return None

    idx = data.index(ERROR_PREFIX) + len(ERROR_PREFIX)
    if idx >= len(data):
        return None

    code = data[idx]
    if code == 0x00:
        return None  # Error cleared

    return ERROR_MESSAGES.get(code, f"Unknown error (0x{code:02x})")
