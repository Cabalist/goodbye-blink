"""Printer commands - print, query, calibrate."""
import asyncio
import logging

from goodbye_blink.ble import send_ble
from goodbye_blink.constants import (
    CMD_PRODUCT,
    CMD_SN,
    CMD_STATUS,
    CMD_TAG_CALIBRATE,
    CMD_TAG_NEXT,
)
from goodbye_blink.raster import build_print_commands
from goodbye_blink.utils import decode_response, parse_status, voltage_to_percent

logger = logging.getLogger("goodbye_blink")


async def print_image(
    address: str,
    image_path: str,
    density: str = "medium",
    width: int = 384,
    copies: int = 1,
    speed: str | None = None,
    align: str | None = None,
    max_height: int | None = None,
    line_delay: float = 0.03,
    profile: str = "public",
):
    """
    Print an image to the thermal printer.
    """
    commands = build_print_commands(
        image_path,
        width,
        density=density,
        max_height=max_height,
        copies=copies,
        speed=speed,
        align=align,
        profile=profile,
    )
    await send_ble(address, commands, line_delay=line_delay)


async def calibrate_labels(address: str):
    """
    Run label sensor calibration.
    """
    await send_ble(address, [CMD_TAG_CALIBRATE])


async def feed_label(address: str):
    """
    Advance to next label.
    """
    await send_ble(address, [CMD_TAG_NEXT])


async def query_product(address: str) -> str | None:
    """
    Query printer product/model ID.
    """
    logger.debug("Querying product ID...")
    data = await send_ble(address, [CMD_PRODUCT], wait_response=True)
    text = decode_response(data)
    logger.debug(f"Product response: {text}")
    if text and "id:" in text:
        return text.split("id:")[-1].rstrip(".")
    return text


async def query_serial_number(address: str) -> str | None:
    """
    Query printer serial number.
    """
    logger.debug("Querying serial number...")
    data = await send_ble(address, [CMD_SN], wait_response=True)
    text = decode_response(data)
    logger.debug(f"SN response: {text}")
    if text and "sn:" in text:
        return text.split("sn:")[-1].rstrip(".")
    return text


async def query_status(address: str) -> dict:
    """
    Query printer status (HV, SV, VOLT, DPI).
    """
    logger.debug("Querying status...")
    data = await send_ble(address, [CMD_STATUS], wait_response=True)
    text = decode_response(data)
    logger.debug(f"Status response: {text}")
    return parse_status(text)


async def query_battery(address: str) -> tuple[int | None, float | None]:
    """
    Query battery voltage and percentage.
    """
    status = await query_status(address)
    if "VOLT" not in status:
        return None, None

    volt_str = status["VOLT"].lower().replace("mv", "")
    try:
        voltage_mv = int(volt_str)
        percent = voltage_to_percent(voltage_mv)
        return voltage_mv, percent
    except ValueError:
        return None, None


async def query_dpi(address: str) -> int:
    """
    Query printer DPI, returns 384 or 576.
    """
    status = await query_status(address)
    dpi_str = status.get("DPI", "384")
    try:
        return int(dpi_str)
    except ValueError:
        return 384


def _parse_density_profile(product_id: str | None, status: dict) -> str:
    """
    Parse density profile from product ID and status.

    Returns 'old', 'new', or 'public' based on:
    - Factory ID < 200 and firmware < 119: 'old'
    - Factory ID < 200 and firmware >= 119: 'new'
    - Factory ID >= 200: 'public'
    """
    # Parse factory ID from product - extract leading digits
    # Handles both "123" and "HB-2F37" style IDs
    factory_id = 999  # Default to public
    if product_id:
        # Extract leading numeric portion (e.g., "123ABC" → "123")
        numeric_prefix = ""
        for char in product_id:
            if char.isdigit():
                numeric_prefix += char
            else:
                break
        if numeric_prefix:
            try:
                factory_id = int(numeric_prefix)
            except ValueError:
                pass
        else:
            logger.debug(f"Could not parse factory ID from product: {product_id}")

    if factory_id >= 200:
        return "public"

    # Parse firmware version (e.g., "1.1.9" → 119)
    sv = status.get("SV", "1.0.0")
    try:
        version = int(sv.replace(".", ""))
    except ValueError:
        version = 100

    return "new" if version >= 119 else "old"


async def detect_density_profile(address: str) -> str:
    """
    Detect density profile based on printer model and firmware.
    """
    product_id = await query_product(address)
    status = await query_status(address)
    return _parse_density_profile(product_id, status)


async def detect_printer_settings(address: str) -> tuple[int, str]:
    """
    Detect printer width and density profile in a single connection.

    Returns (width, profile) tuple.
    Makes only 2 queries in separate connections to avoid overwhelming printer.
    """
    # Query product and status with a small delay between
    product_id = await query_product(address)
    await asyncio.sleep(0.5)
    status = await query_status(address)

    # Parse DPI/width
    dpi_str = status.get("DPI", "384")
    try:
        width = int(dpi_str)
    except ValueError:
        width = 384

    # Parse density profile
    profile = _parse_density_profile(product_id, status)

    return width, profile


async def query_printer_info(address: str):
    """
    Query and display printer information.
    """
    logger.info(f"Querying printer {address}...")

    product_id = await query_product(address)
    serial_number = await query_serial_number(address)
    status = await query_status(address)
    voltage_mv, battery_percent = await query_battery(address)

    print()
    print("=" * 50)
    print("PRINTER INFORMATION")
    print("=" * 50)

    if product_id:
        print(f"  Model:            {product_id}")
    if serial_number:
        print(f"  Serial Number:    {serial_number}")
    if status.get("HV"):
        print(f"  Hardware Version: {status['HV']}")
    if status.get("SV"):
        print(f"  Firmware Version: {status['SV']}")
    if status.get("DPI"):
        print(f"  Print Width:      {status['DPI']}px")

    if battery_percent is not None:
        bar_width = 20
        filled = int(battery_percent / 100 * bar_width)
        bar = "█" * filled + "░" * (bar_width - filled)
        print(f"  Battery:          [{bar}] {battery_percent:.0f}% ({voltage_mv}mV)")
    elif voltage_mv:
        print(f"  Battery Voltage:  {voltage_mv}mV")

    print("=" * 50)
