"""Configuration management for goodbye_blink."""

import json
import logging
import sys
from pathlib import Path

logger = logging.getLogger("goodbye_blink")

CONFIG_DIR = Path.home() / ".config" / "goodbye_blink"
CONFIG_FILE = CONFIG_DIR / "config.json"


def load_config() -> dict:
    """Load config from file, returns empty dict if not found."""
    if not CONFIG_FILE.exists():
        return {}
    try:
        return json.loads(CONFIG_FILE.read_text())
    except json.JSONDecodeError as e:
        # Warn user about corrupted config
        print(
            f"Warning: Config file is corrupted ({CONFIG_FILE}): {e}",
            file=sys.stderr,
        )
        print("Run 'goodbye-blink setup' to reconfigure.", file=sys.stderr)
        logger.debug(f"JSON decode error in config: {e}")
        return {}
    except IOError as e:
        print(f"Warning: Could not read config file: {e}", file=sys.stderr)
        logger.debug(f"IO error reading config: {e}")
        return {}


def save_config(config: dict):
    """Save config to file."""
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)
    CONFIG_FILE.write_text(json.dumps(config, indent=2))


def get_printer_address() -> str | None:
    """Get saved printer address."""
    return load_config().get("address")


def get_printer_settings() -> tuple[str | None, int | None, str | None]:
    """Get saved printer settings: (address, width, profile)."""
    config = load_config()
    return (
        config.get("address"),
        config.get("width"),
        config.get("profile"),
    )


def save_printer_settings(address: str, name: str, width: int, profile: str):
    """Save printer settings to config."""
    config = {
        "address": address,
        "name": name,
        "width": width,
        "profile": profile,
    }
    save_config(config)
    print(f"\nSaved to {CONFIG_FILE}")
