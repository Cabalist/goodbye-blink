# Goodbye Blink

A command-line tool for interacting with and printing to Hello Blink thermal printers via Bluetooth.

## What are Hello Blink printers?

Hello Blink printers are portable, battery-powered thermal printers that connect via Bluetooth. They come in two main varieties:

- **[Sticker printers](https://amzn.to/3N1T5HU)** - Print on adhesive label rolls for custom stickers
- **[Tattoo printers](https://amzn.to/4smfPlU)** - Print on temporary tattoo transfer paper

The official Hello Blink app is mobile-only and kind of junk.  It asks for WAY too many permissions and it has multiple showstopping bugs.  This CLI lets you print from your computer instead.

This opens up these printers to be used in a variety of new ways.

## Installation

```bash
pip install goodbye-blink
```

## Requirements

- Python 3.10+
- Bluetooth Low Energy support
- A Hello Blink thermal printer (Sticker or Tattoo)
- Linux or macOS (No Windows testing has been done)

## Quick Start

1. **Set up your printer:**
   ```bash
   goodbye-blink setup
   ```
   This scans for nearby printers and saves your selection.

2. **Print an image:**
   ```bash
   goodbye-blink print image.png
   ```

## Commands

| Command         | Description                                    |
|-----------------|------------------------------------------------|
| `setup`         | Scan for printers and save selection           |
| `status`        | Show current printer configuration             |
| `print <image>` | Print an image                                 |
| `scan`          | Scan for printers (without saving)             |
| `info`          | Query printer info (battery, serial, firmware) |
| `calibrate`     | Run label sensor calibration                   |
| `feed`          | Advance to next label                          |

## Print Options

```bash
goodbye-blink print image.png [OPTIONS]
```

| Option          | Values                               | Description                                    |
|-----------------|--------------------------------------|------------------------------------------------|
| `-d, --density` | light, medium, deep                  | Print darkness (default: medium)               |
| `-c, --copies`  | 1-255                                | Number of copies                               |
| `--speed`       | slowest, slow, normal, fast, fastest | Print speed                                    |
| `--align`       | left, center, right                  | Image alignment                                |
| `--max-height`  | integer                              | Maximum image height in pixels                 |
| `--line-delay`  | float                                | Delay between lines in seconds (default: 0.03) |

## Supported Printers

- **HB series** - Hello Blink sticker printers (e.g., HB-2F37)
- **WS series** - Hello Blink tattoo printers (e.g., WS-B662)
- **YHK series** - Other compatible thermal printers

## Verbose Output

```bash
goodbye-blink -v print image.png   # Info-level logging
goodbye-blink --debug print image.png   # Debug-level logging
```

## Configuration

Printer settings are stored in `~/.config/goodbye_blink/config.json`.

## License

GPL-3.0
