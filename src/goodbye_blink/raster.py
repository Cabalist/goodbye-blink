import logging
from collections.abc import Sequence

from goodbye_blink.constants import (
    CMD_ALIGN_CENTER,
    CMD_ALIGN_LEFT,
    CMD_ALIGN_RIGHT,
    CMD_DENSITY_PREFIX,
    CMD_INIT,
    CMD_MULTI_COPY,
    CMD_RASTER,
    CMD_SPEED_PREFIX,
    CMD_TAG_NEXT,
    DENSITY_PROFILES,
    MAX_PRINT_WIDTH,
    SPEED_VALUES,
)
from goodbye_blink.image import process_image

logger = logging.getLogger("goodbye_blink")


def build_raster_lines(width: int, height: int, binary_pixels: Sequence[Sequence[int]]) -> list[bytes]:
    """
    Convert binary pixel data to raster line commands.
    """
    width_bytes = width // 8
    lines = []

    for y in range(height):
        line_cmd = bytearray()
        line_cmd.extend(CMD_RASTER)
        line_cmd.append(width_bytes & 0xFF)
        line_cmd.append(0x00)
        line_cmd.append(0x01)  # height = 1
        line_cmd.append(0x00)

        for byte_x in range(width_bytes):
            byte_val = 0
            for bit in range(8):
                x = byte_x * 8 + bit
                if x < width and binary_pixels[y][x]:
                    byte_val |= 0x80 >> bit
            line_cmd.append(byte_val)

        lines.append(bytes(line_cmd))

    return lines


def build_test_pattern(width: int, height: int = 50) -> list:
    """
    Build a test pattern of alternating black/white lines.
    """
    logger.debug(f"Creating test pattern ({height} lines)")
    binary = [[1 if (y % 2 == 0) else 0 for _ in range(width)] for y in range(height)]
    return build_raster_lines(width, height, binary)


def build_print_commands(
    image_path: str,
    width: int,
    density: str = "medium",
    max_height: int | None = None,
    copies: int = 1,
    speed: str | None = None,
    align: str | None = None,
    profile: str = "public",
) -> list:
    """
    Build complete print command sequence.

    Args:
        profile: Density profile to use ('old', 'new', or 'public').

    Raises:
        ValueError: If width exceeds printer limits or parameters are invalid.
    """
    # Validate parameters
    if width <= 0 or width > MAX_PRINT_WIDTH:
        raise ValueError(f"Width must be 1-{MAX_PRINT_WIDTH}, got {width}")
    if profile not in DENSITY_PROFILES:
        raise ValueError(f"Unknown profile '{profile}', must be one of: {list(DENSITY_PROFILES.keys())}")
    if density not in DENSITY_PROFILES[profile]:
        raise ValueError(f"Unknown density '{density}', must be one of: {list(DENSITY_PROFILES[profile].keys())}")
    if copies < 1 or copies > 255:
        raise ValueError(f"Copies must be 1-255, got {copies}")
    if speed is not None and speed not in SPEED_VALUES:
        raise ValueError(f"Unknown speed '{speed}', must be one of: {list(SPEED_VALUES.keys())}")
    valid_aligns = ("left", "center", "right")
    if align is not None and align not in valid_aligns:
        raise ValueError(f"Unknown align '{align}', must be one of: {list(valid_aligns)}")

    logger.info(f"Processing: {image_path}")
    img_width, img_height, binary = process_image(image_path, width, max_height=max_height)

    density_byte = DENSITY_PROFILES[profile][density]
    logger.info(f"Image: {img_width}x{img_height}px, density={density} ({density_byte}), profile={profile}")

    # Build prefix
    prefix = bytearray()

    if speed and speed in SPEED_VALUES:
        prefix.extend(CMD_SPEED_PREFIX)
        prefix.append(SPEED_VALUES[speed])
        logger.debug(f"Speed: {speed} (0x{SPEED_VALUES[speed]:02x})")

    prefix.extend(CMD_DENSITY_PREFIX)
    prefix.append(density_byte)

    if copies > 1:
        prefix.extend(CMD_MULTI_COPY)
        prefix.append(copies & 0xFF)
        logger.debug(f"Copies: {copies}")

    prefix.extend(CMD_INIT)

    if align == "left":
        prefix.extend(CMD_ALIGN_LEFT)
    elif align == "center":
        prefix.extend(CMD_ALIGN_CENTER)
    elif align == "right":
        prefix.extend(CMD_ALIGN_RIGHT)
    if align:
        logger.debug(f"Alignment: {align}")

    # Build raster lines
    lines = build_raster_lines(img_width, img_height, binary)

    # Add prefix to first line, LABELAT1 to advance to next label
    lines[0] = bytes(prefix) + lines[0]
    lines[-1] = lines[-1] + CMD_TAG_NEXT

    logger.debug(f"Generated {len(lines)} line commands, prefix: {prefix.hex()}")
    return lines
