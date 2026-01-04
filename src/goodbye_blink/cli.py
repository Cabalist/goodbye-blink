#!/usr/bin/env python3
"""
Hello Blink Thermal Printer CLI

Replicates the Hello Blink app's ESC/POS printing protocol.
"""

import asyncio
import sys

import click

from goodbye_blink.ble import scan_and_select, scan_ble
from goodbye_blink.config import (
    get_printer_settings,
    load_config,
    save_printer_settings,
)
from goodbye_blink.experimental import debug_query
from goodbye_blink.logging_config import setup_logging
from goodbye_blink.printer import (
    calibrate_labels,
    detect_printer_settings,
    feed_label,
    print_image,
    query_printer_info,
)

# =============================================================================
# Helpers
# =============================================================================


DEFAULT_WIDTH = 384
DEFAULT_PROFILE = "public"


def require_printer() -> tuple[str, int, str]:
    """Get printer from config, exit with error if not configured."""
    address, width, profile = get_printer_settings()
    if not address:
        click.echo("No printer configured. Run 'goodbye_blink setup' first.", err=True)
        sys.exit(1)
    # Use defaults if width/profile missing (e.g., old config format)
    if width is None:
        click.echo(f"Warning: No width in config, using default {DEFAULT_WIDTH}px", err=True)
        width = DEFAULT_WIDTH
    if profile is None:
        click.echo(f"Warning: No profile in config, using default '{DEFAULT_PROFILE}'", err=True)
        profile = DEFAULT_PROFILE
    return address, width, profile


# =============================================================================
# CLI Commands
# =============================================================================


async def _setup():
    """Interactive printer setup."""
    result = await scan_and_select()
    if not result:
        click.echo("Setup cancelled.")
        return

    address, name = result
    click.echo(f"\nSelected: {name}")
    click.echo(f"Address:  {address}")

    click.echo("\nDetecting printer settings...")
    width, profile = await detect_printer_settings(address)
    click.echo(f"  Width:   {width}px")
    click.echo(f"  Profile: {profile}")

    save_printer_settings(address, name, width, profile)
    click.echo("\nSetup complete! You can now use print, feed, info, etc.")


@click.command()
def setup_cmd():
    """Scan for printers and save selection to config."""
    asyncio.run(_setup())


@click.command()
def status_cmd():
    """Show current printer configuration."""
    config = load_config()
    if not config:
        click.echo("No printer configured. Run 'goodbye_blink setup' first.")
        return

    click.echo("\nCurrent printer configuration:\n")
    click.echo(f"  Name:    {config.get('name', '(unknown)')}")
    click.echo(f"  Address: {config.get('address', '(unknown)')}")
    click.echo(f"  Width:   {config.get('width', '(unknown)')}px")
    click.echo(f"  Profile: {config.get('profile', '(unknown)')}")
    click.echo()


async def _print_image(image, density, copies, speed, align, max_height, line_delay):
    """Print using saved config."""
    address, width, profile = require_printer()

    await print_image(
        address,
        image,
        density=density,
        width=width,
        copies=copies,
        speed=speed,
        align=align,
        max_height=max_height,
        line_delay=line_delay,
        profile=profile,
    )


@click.command()
@click.argument("image", type=click.Path(exists=True))
@click.option(
    "--density",
    "-d",
    type=click.Choice(["light", "medium", "deep"]),
    default="medium",
)
@click.option("--copies", "-c", type=click.IntRange(1, 255), default=1)
@click.option("--speed", type=click.Choice(["slowest", "slow", "normal", "fast", "fastest"]))
@click.option("--align", type=click.Choice(["left", "center", "right"]))
@click.option("--max-height", type=int)
@click.option("--line-delay", type=float, default=0.03)
def print_cmd(image, density, copies, speed, align, max_height, line_delay):
    """Print an image to the thermal printer."""
    asyncio.run(
        _print_image(
            image,
            density=density,
            copies=copies,
            speed=speed,
            align=align,
            max_height=max_height,
            line_delay=line_delay,
        )
    )


@click.command()
@click.option("--all", "show_all", is_flag=True, help="Show all BLE devices, not just printers")
def scan_cmd(show_all):
    """Scan for Hello Blink printers (does not save)."""
    asyncio.run(scan_ble(show_all=show_all))


@click.command()
def info_cmd():
    """Query printer info (battery, status, SN)."""
    address, _, _ = require_printer()
    asyncio.run(query_printer_info(address))


@click.command()
def debug_cmd():
    """Query all commands including experimental."""
    address, _, _ = require_printer()
    asyncio.run(debug_query(address))


@click.command()
def calibrate_cmd():
    """Run label sensor calibration."""
    address, _, _ = require_printer()
    asyncio.run(calibrate_labels(address))


@click.command()
def feed_cmd():
    """Advance to next label."""
    address, _, _ = require_printer()
    asyncio.run(feed_label(address))


@click.group()
@click.option("-v", "--verbose", is_flag=True, help="Show info-level messages")
@click.option("--debug", is_flag=True, help="Show debug-level messages")
def cli(verbose, debug):
    """Hello Blink thermal printer CLI."""
    setup_logging(verbose=verbose, debug=debug)


cli.add_command(setup_cmd, name="setup")
cli.add_command(status_cmd, name="status")
cli.add_command(print_cmd, name="print")
cli.add_command(scan_cmd, name="scan")
cli.add_command(info_cmd, name="info")
cli.add_command(debug_cmd, name="debug")
cli.add_command(calibrate_cmd, name="calibrate")
cli.add_command(feed_cmd, name="feed")

if __name__ == "__main__":
    cli()
