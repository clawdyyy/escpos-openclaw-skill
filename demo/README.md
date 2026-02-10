# Demo assets

Put any images you want to test in this folder.

This repo does **not** ship real printer IPs or private assets.

Example:

```bash
export ESCPOS_HOST=192.168.1.50
python3 scripts/escpos_print_png.py ./demo/your_image.png --width 384 --dense --center
```
