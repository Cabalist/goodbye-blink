# =============================================================================
# ESC/POS Commands
# =============================================================================

CMD_INIT = bytes.fromhex("1b40")  # ESC @ - Initialize printer
CMD_DENSITY_PREFIX = bytes.fromhex("1d49f0")  # Density control prefix
CMD_FEED = bytes.fromhex("0a0a0a0a")  # 4x Line Feed (paper advance)
CMD_RASTER = bytes.fromhex("1d763000")  # GS v 0 - Raster bit image (mode 0)

# Query commands
CMD_BATTERY = bytes.fromhex("1b234e")  # Query battery level
CMD_STATUS = bytes.fromhex("1e4703")  # Query printer status
CMD_SN = bytes.fromhex("1d6739")  # Query serial number
CMD_PRODUCT = bytes.fromhex("1d6769")  # Query product info

# Unknown/experimental commands
CMD_STATE = bytes.fromhex("1b7601")  # Query printer state
CMD_QUERY = bytes.fromhex("1e5608")  # Unknown query
CMD_VALUE = bytes.fromhex("1d4900")  # Unknown value setting
CMD_VERSION_UPDATE = bytes.fromhex("1b232355505047")  # Firmware update mode ("##UPPG") # UNUSED

# Label/Tag mode commands
CMD_TAG_NEXT = bytes.fromhex("4c4142454c415431")  # "LABELAT1" - Advance to next label
CMD_TAG_CALIBRATE = bytes.fromhex("4c4142454c5631")  # "LABELV1" - Calibrate label sensor

# Multi-copy command
CMD_MULTI_COPY = bytes.fromhex("1d49f8")  # + count byte - print N copies

# Speed control commands
CMD_SPEED_PREFIX = bytes.fromhex("1d49f1")  # + speed byte
SPEED_VALUES = {
    "slowest": 0x03,  # SPEED_3
    "slow": 0x05,  # SPEED_5
    "normal": 0x14,  # SPEED_20 (default)
    "fast": 0x1E,  # SPEED_30
    "fastest": 0x32,  # SPEED_60
}

# Text alignment commands
CMD_ALIGN_LEFT = bytes.fromhex("1b6100")  # ESC a 0
CMD_ALIGN_CENTER = bytes.fromhex("1b6101")  # ESC a 1
CMD_ALIGN_RIGHT = bytes.fromhex("1b6102")  # ESC a 2

# Density profiles based on printer model/firmware
DENSITY_PROFILES = {
    "old": {"light": 5, "medium": 10, "deep": 15},
    "new": {"light": 12, "medium": 15, "deep": 18},
    "public": {"light": 20, "medium": 25, "deep": 30},
}

# Legacy: default to public profile for backwards compatibility
DENSITY_VALUES = DENSITY_PROFILES["public"]

# Error response parsing
ERROR_PREFIX = bytes.fromhex("6572723a")  # "err:"
ERROR_MESSAGES = {
    0x02: "Paper jam or feed error",
    0x04: "Overheating",
    0x10: "Low battery",
}

# BLE settings
BLE_PACKET_SIZE = 20
MAX_RESPONSE_SIZE = 4096  # Max bytes to accumulate from notifications (prevent OOM)

# Printer limits
MAX_PRINT_WIDTH = 576  # Maximum supported print width in pixels
