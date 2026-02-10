# escpos-openclaw-skill

Minimal ESC/POS helpers (RAW 9100) + an OpenClaw skill to print fun receipts.

## Goals

- **No cloud**. Send bytes directly to a network printer (TCP port 9100).
- **English-only** docs so the repo can be public.
- Keep printer details configurable via environment variables.

## Quick start

```bash
python3 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt

# Example: thermal ESC/POS receipt printer (RAW TCP 9100)
export ESCPOS_HOST=192.168.1.50
export ESCPOS_PORT=9100
python3 scripts/escpos_print_demo.py
```

### Print a PNG

```bash
export ESCPOS_HOST=192.168.1.50
export ESCPOS_PORT=9100
python3 scripts/escpos_print_png.py ./demo/qr.png --width 384 --dense --threshold 180 --center
```

## Environment variables

- `ESCPOS_HOST` (required)
- `ESCPOS_PORT` (default: `9100`)

Optional:
- `ESCPOS_ENCODING` (default: `gbk`)
- `ESCPOS_CHINESE_MODE` (default: `1`) — enable `FS &` / disable `FS .`
- `ESCPOS_TWO_COLOR` (default: `0`) — if `1`, allow `ESC r n` color switching

## Two-color (red/black) notes

Some Epson-compatible 2-color models support selecting red vs black for *subsequent* text/bit-image output.
The command is:

- `ESC r n` where `n=0` is black and `n=1` is red.

This repo gates color switching behind `ESCPOS_TWO_COLOR=1` and follows this pattern:

1. `ESC @` (initialize)
2. `ESC r n` (select desired color)
3. print content
4. **always** `ESC r 0` (switch back to black)

If your printer ignores `ESC r n`, it likely does not support 2-color mode.

## Notes

- Some printers support Chinese text when you send **GBK/GB18030** bytes and enable Chinese mode.

## License

MIT
