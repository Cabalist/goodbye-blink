from PIL import Image, ImageOps


def process_image(
    image_path: str,
    target_width: int,
    max_height: int | None = None,
    autocontrast: bool = True,
) -> tuple[int, int, list[list[int]]]:
    """
    Load and process image for thermal printing.

    Args:
        image_path: Path to image file.
        target_width: Target width in pixels.
        max_height: Optional maximum height in pixels.
        autocontrast: If True, apply autocontrast for better thermal print results.

    Raises:
        ValueError: If image has zero dimensions or target_width is invalid.
    """
    if target_width <= 0:
        raise ValueError(f"target_width must be positive, got {target_width}")

    img: Image.Image = Image.open(image_path)

    # Validate image dimensions
    if img.width == 0 or img.height == 0:
        raise ValueError(f"Image has invalid dimensions: {img.width}x{img.height}")

    # Handle transparency: composite onto white background
    if img.mode in ("RGBA", "LA") or (img.mode == "P" and "transparency" in img.info):
        # Create white background
        background = Image.new("RGB", img.size, (255, 255, 255))
        if img.mode == "P":
            img = img.convert("RGBA")
        background.paste(img, mask=img.split()[-1])  # Use alpha as mask
        img = background

    # Convert to grayscale
    img = img.convert("L")

    # Apply autocontrast to improve thermal print quality
    if autocontrast:
        img = ImageOps.autocontrast(img)

    # Resize maintaining aspect ratio
    aspect = img.height / img.width
    new_width = target_width
    new_height = int(target_width * aspect)

    # Scale down if exceeding max_height (keep aspect ratio)
    if max_height and new_height > max_height:
        new_height = max_height
        new_width = int(max_height / aspect)

    img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

    # Convert to 1-bit with explicit Floyd-Steinberg dithering
    img = img.convert("1", dither=Image.Dither.FLOYDSTEINBERG)

    # Convert to binary array (1 = black, 0 = white)
    pixels = list(img.getdata())
    binary = [
        [1 if pixels[y * new_width + x] == 0 else 0 for x in range(new_width)] for y in range(new_height)
    ]

    return new_width, new_height, binary
