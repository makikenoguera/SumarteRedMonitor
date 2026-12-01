"""Generate assets/icon.ico from the designed brand icon assets/icon.png.

Run before building:
    python generate_icon.py
"""

import os
from PIL import Image

SIZES = [256, 128, 64, 48, 32, 24, 16]


def main() -> None:
    src = os.path.join('assets', 'icon.png')
    ico_path = os.path.join('assets', 'icon.ico')

    img = Image.open(src).convert('RGBA')
    img.save(ico_path, format='ICO', sizes=[(s, s) for s in SIZES])

    file_size = os.path.getsize(ico_path)
    print(f"Icon written to {ico_path} ({file_size:,} bytes)")
    if file_size < 1000:
        raise RuntimeError(f"ICO too small ({file_size} bytes) — save failed")


if __name__ == '__main__':
    main()
