import asyncio
import logging
from collections.abc import Sequence

from bleak import BleakClient, BleakScanner

from goodbye_blink.constants import BLE_PACKET_SIZE, MAX_RESPONSE_SIZE
from goodbye_blink.utils import parse_error_response

logger = logging.getLogger("goodbye_blink")


def is_hello_blink_device(name: str | None) -> bool:
    """
    Check if device is a supported thermal printer.

    Accepts devices with names starting with:
    - 'YHK' - Theoretical Hello Blink / Tattoo printers (China Only?)
    - 'HB' - Hello Blink sticker printers (e.g., HB-2F37)
    - 'WS' - Hello Blink Tattoo printers (e.g., WS-B662)
    """
    if not name:
        return False
    if name.upper().startswith(("YHK", "HB", "WS")):
        return True
    return False


def find_characteristics(client: BleakClient) -> tuple[str | None, bool, str | None]:
    """
    Find write and notify characteristics from a connected BLE client.

    Returns (write_char_uuid, write_without_response, notify_char_uuid) tuple.
    Prefers write-without-response characteristic for better performance.
    """
    write_char = None
    write_without_response = False
    notify_char = None

    for service in client.services:
        for char in service.characteristics:
            # Prefer write-without-response, fall back to write-only
            if "write-without-response" in char.properties:
                write_char = char.uuid
                write_without_response = True
            elif write_char is None and "write" in char.properties:
                write_char = char.uuid
                write_without_response = False
            if notify_char is None and "notify" in char.properties:
                notify_char = char.uuid
    return write_char, write_without_response, notify_char


async def send_ble(
    address: str,
    commands: Sequence[bytes],
    line_delay: float = 0.03,
    wait_response: bool = False,
) -> bytes | None:
    """Send commands via BLE, optionally waiting for response."""
    response = bytearray()

    def notification_handler(sender, data: bytearray) -> None:
        nonlocal response
        # Prevent unbounded buffer growth (OOM protection)
        if len(response) + len(data) > MAX_RESPONSE_SIZE:
            logger.warning(f"Response buffer full ({MAX_RESPONSE_SIZE} bytes), dropping data")
            return
        response.extend(data)
        logger.debug(f"Received {len(data)} bytes: {data.hex()}")
        # Check for errors in incoming data
        error = parse_error_response(bytes(data))
        if error:
            logger.warning(f"Printer error: {error}")

    logger.debug(f"Connecting to {address}")
    async with BleakClient(address) as client:
        write_char, write_wo_resp, notify_char = find_characteristics(client)
        logger.debug(f"Write char: {write_char} (wo_resp={write_wo_resp}), Notify char: {notify_char}")
        if not write_char:
            logger.error("No write characteristic found")
            return None

        # Use response=False only if characteristic supports write-without-response
        needs_response = not write_wo_resp

        notify_started = False
        try:
            if wait_response and notify_char:
                await client.start_notify(notify_char, notification_handler)
                notify_started = True

            for i, cmd in enumerate(commands):
                for j in range(0, len(cmd), BLE_PACKET_SIZE):
                    chunk = cmd[j : j + BLE_PACKET_SIZE]
                    await client.write_gatt_char(write_char, chunk, response=needs_response)
                if line_delay > 0:
                    await asyncio.sleep(line_delay)
                if len(commands) > 10 and (i + 1) % 50 == 0:
                    logger.info(f"Sent {i + 1}/{len(commands)} lines...")

            if wait_response:
                await asyncio.sleep(0.3)
                logger.debug(f"Response: {response.hex() if response else 'none'}")
            else:
                if len(commands) > 1:
                    logger.info(f"Done! Sent {len(commands)} lines")
                await asyncio.sleep(1.0)
        finally:
            if notify_started and notify_char:
                try:
                    await client.stop_notify(notify_char)
                except Exception as e:
                    logger.debug(f"Error stopping notify: {e}")

    return bytes(response) if wait_response else None


def _get_device_name(device, adv_data) -> str:
    """Get display name for a BLE device."""
    return device.name or adv_data.local_name or "(unknown)"


async def _discover_devices(filter_printers: bool = True) -> list:
    """
    Scan for BLE devices and return sorted list.

    Args:
        filter_printers: If True, only return Hello Blink printers.

    Returns:
        List of (device, adv_data) tuples sorted by RSSI (strongest first).
    """
    devices = await BleakScanner.discover(timeout=5.0, return_adv=True)
    if not devices:
        return []

    # Sort by signal strength
    sorted_devices = sorted(
        devices.values(),
        key=lambda x: x[1].rssi or -100,
        reverse=True,
    )

    if not filter_printers:
        return sorted_devices

    # Filter to Hello Blink printers only
    return [
        (device, adv_data)
        for device, adv_data in sorted_devices
        if is_hello_blink_device(_get_device_name(device, adv_data))
    ]


async def scan_ble(show_all: bool = False):
    """
    Scan for BLE devices.

    Args:
        show_all: If False (default), only show Hello Blink printers (YHK/HB).
                  If True, show all BLE devices.
    """
    print("Scanning for BLE devices (5 seconds)...")
    devices = await _discover_devices(filter_printers=not show_all)

    if not devices:
        if show_all:
            print("No devices found.")
        else:
            print("No Hello Blink printers found. Use --all to see all devices.")
        return

    print(f"\nFound {len(devices)} device(s):\n")
    for device, adv_data in devices:
        name = _get_device_name(device, adv_data)
        rssi = adv_data.rssi or 0
        print(f"  {device.address}  {rssi:4d} dBm  {name}")


async def scan_and_select() -> tuple[str, str] | None:
    """
    Scan for printers and let user select one.

    Returns (address, name) tuple, or None if cancelled.
    """
    print("Scanning for Hello Blink printers (5 seconds)...")
    printers = await _discover_devices(filter_printers=True)

    if not printers:
        print("No Hello Blink printers found.")
        return None

    print(f"\nFound {len(printers)} printer(s):\n")
    for i, (device, adv_data) in enumerate(printers, 1):
        name = _get_device_name(device, adv_data)
        rssi = adv_data.rssi or 0
        print(f"  [{i}] {name}  ({rssi} dBm)")

    print("\n  [0] Cancel")

    while True:
        try:
            choice = input("\nSelect printer: ").strip()
            if not choice:
                continue
            num = int(choice)
            if num == 0:
                return None
            if 1 <= num <= len(printers):
                device, adv_data = printers[num - 1]
                return device.address, _get_device_name(device, adv_data)
            print(f"Please enter 1-{len(printers)} or 0 to cancel")
        except ValueError:
            print("Please enter a number")
        except (KeyboardInterrupt, EOFError):
            print()
            return None
