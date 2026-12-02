"""从 build/icon.png 生成 macOS 用的 build/icon.icns（PNG 条目格式）。

macOS 应用图标是圆角方形，而 icon.png 是透明底的白色陶笛线稿。
浅色 Dock 下白线几乎看不见，所以这里加一层深色圆角底再打包。
"""

import io
import struct
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "build" / "icon.png"
DST = ROOT / "build" / "icon.icns"

MASTER = 1024

# 与软件界面同色系的深色底
TILE_FILL = (26, 30, 37, 255)
TILE_BORDER = (72, 82, 98, 255)

# (icns 类型, 边长)：macOS 11+ 主要读 ic10 / ic14
ENTRIES = [
    ("ic11", 32),    # 16@2x
    ("ic12", 64),    # 32@2x
    ("ic07", 128),
    ("ic13", 256),   # 128@2x
    ("ic08", 256),
    ("ic14", 512),   # 256@2x
    ("ic09", 512),
    ("ic10", 1024),
]


def build_master() -> Image.Image:
    glyph = Image.open(SRC).convert("RGBA")

    tile = Image.new("RGBA", (MASTER, MASTER), (0, 0, 0, 0))
    draw = ImageDraw.Draw(tile)

    pad = round(MASTER * 0.09)
    radius = round(MASTER * 0.22)
    draw.rounded_rectangle(
        [pad, pad, MASTER - pad, MASTER - pad],
        radius=radius,
        fill=TILE_FILL,
        outline=TILE_BORDER,
        width=max(2, round(MASTER * 0.006)),
    )

    inner = round(MASTER * 0.62)
    scaled = glyph.copy()
    scaled.thumbnail((inner, inner), Image.LANCZOS)
    tile.alpha_composite(scaled, ((MASTER - scaled.width) // 2, (MASTER - scaled.height) // 2))

    return tile


def main() -> None:
    print(f"源图: {SRC.name}")
    master = build_master()

    chunks: list[bytes] = []

    for kind, size in ENTRIES:
        icon = master if size == MASTER else master.resize((size, size), Image.LANCZOS)

        buf = io.BytesIO()
        icon.save(buf, format="PNG", optimize=True)
        data = buf.getvalue()

        chunks.append(kind.encode("ascii") + struct.pack(">I", len(data) + 8) + data)
        print(f"  {kind} {size}x{size}  {len(data)} bytes")

    body = b"".join(chunks)
    out = b"icns" + struct.pack(">I", len(body) + 8) + body
    DST.write_bytes(out)
    print(f"写出: {DST}  {len(out)} bytes")


if __name__ == "__main__":
    main()
