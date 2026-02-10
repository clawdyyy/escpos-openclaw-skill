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

# Example: thermal ESC/POS receipt printer
export ESCPOS_HOST=10.0.2.111
export ESCPOS_PORT=9100
python3 scripts/escpos_print_demo.py
```

## Environment variables

- `ESCPOS_HOST` (required)
- `ESCPOS_PORT` (default: `9100`)

Optional:
- `ESCPOS_ENCODING` (default: `gbk`)
- `ESCPOS_CHINESE_MODE` (default: `1`) — enable `FS &` / disable `FS .`
- `ESCPOS_TWO_COLOR` (default: `0`) — if `1`, allow `ESC r n` color switching

## Notes

- Some printers support Chinese text when you send **GBK/GB18030** bytes and enable Chinese mode.
- Some Epson 2-color models support red/black switching via `ESC r n`.

## License

MIT
