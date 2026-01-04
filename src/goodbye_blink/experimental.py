import asyncio

from bleak import BleakClient

from goodbye_blink.ble import find_characteristics
from goodbye_blink.constants import (
    CMD_BATTERY,
    CMD_PRODUCT,
    CMD_QUERY,
    CMD_SN,
    CMD_STATE,
    CMD_STATUS,
    CMD_VALUE,
)


async def debug_query(mac: str):
    """Query unknown/experimental commands to discover their purpose."""

    print(f"Connecting to {mac} via BLE...")

    # Storage for responses
    responses = {}
    current_query: list[str | None] = [None]

    def notification_handler(sender, data: bytearray):
        query_name = current_query[0]
        if query_name:
            if query_name not in responses:
                responses[query_name] = bytearray()
            responses[query_name].extend(data)

    async with BleakClient(mac) as client:
        print(f"Connected: {client.is_connected}")

        write_char, write_wo_resp, notify_char = find_characteristics(client)

        if not write_char:
            print("Error: No write characteristic found!")
            return

        print(f"Write characteristic: {write_char} (write-without-response: {write_wo_resp})")
        print(f"Notify characteristic: {notify_char}")

        if notify_char:
            await client.start_notify(notify_char, notification_handler)
            print("Subscribed to notifications")

        # Query all known and unknown commands
        queries = [
            # Known working queries
            ("Product (1d6769)", CMD_PRODUCT),
            ("Serial Number (1d6739)", CMD_SN),
            ("Status (1e4703)", CMD_STATUS),
            ("Battery (1b234e)", CMD_BATTERY),
            # Unknown/experimental
            ("State (1b7601)", CMD_STATE),
            ("Query (1e5608)", CMD_QUERY),
            ("Value (1d4900)", CMD_VALUE),
            # Skipping VERSION_UPDATE as it might trigger firmware mode
        ]

        print("\n" + "=" * 60)
        print("QUERYING ALL COMMANDS")
        print("=" * 60)

        for name, cmd in queries:
            current_query[0] = name
            responses[name] = bytearray()

            print(f"\nSending: {name}")
            print(f"  Command: {cmd.hex()}")

            await client.write_gatt_char(write_char, cmd, response=not write_wo_resp)
            await asyncio.sleep(0.5)  # Wait longer for response

            data = responses.get(name, b"")
            if data:
                # Try ASCII decode
                try:
                    text = data.decode("ascii", errors="ignore")
                    text = "".join(c for c in text if c.isprintable())
                    print(f"  Response (hex): {data.hex()}")
                    if text:
                        print(f"  Response (ascii): {text}")
                except Exception:
                    print(f"  Response (hex): {data.hex()}")
            else:
                print("  Response: (none)")

        if notify_char:
            await client.stop_notify(notify_char)

        print("\n" + "=" * 60)
        print("SUMMARY")
        print("=" * 60)
        for name, data in responses.items():
            if data:
                text = "".join(c for c in data.decode("ascii", errors="ignore") if c.isprintable())
                print(f"{name}:")
                print(f"  Hex: {data.hex()}")
                if text:
                    print(f"  ASCII: {text}")
