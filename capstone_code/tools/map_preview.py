"""현재 표시할 OSM 타일만 받아 PC에서 위치 핀과 정확도 범위를 그린다."""
import io
import math
import pathlib
import time

import config
from map_tiles import TileClient


def map_geometry(location):
    lat = max(-85.05112878, min(85.05112878, location["latitude"]))
    lon = location["longitude"]
    accuracy = location["accuracy_m"]
    scale = 156543.03392 * math.cos(math.radians(lat))
    zoom = max(0, min(16, math.floor(math.log2(scale * 400 / (accuracy * 2.5))))) if accuracy else 16
    world = 256 * 2 ** zoom
    cx = (lon + 180) / 360 * world
    cy = (1 - math.asinh(math.tan(math.radians(lat))) / math.pi) / 2 * world
    return zoom, cx, cy, scale / 2 ** zoom


def render_map(location, http, cache_root=None):
    from PIL import Image, ImageDraw, ImageFont
    zoom, cx, cy, meters_per_pixel = map_geometry(location)
    width, height = 800, 500
    left, top = math.floor(cx - width / 2), math.floor(cy - height / 2)
    canvas = Image.new("RGB", (width, height), "#d9e8ec")
    cache = pathlib.Path(cache_root) / "map-tiles.sqlite3" if cache_root else config.MAP_CACHE_PATH
    client = TileClient(cache, http=http)
    deadline = time.monotonic() + 25
    for ty in range(top // 256, (top + height - 1) // 256 + 1):
        if not 0 <= ty < 2 ** zoom:
            continue
        for tx in range(left // 256, (left + width - 1) // 256 + 1):
            if time.monotonic() >= deadline:
                raise ValueError("지도 이미지 조회 시간 초과")
            data = client.get_tile(zoom, tx, ty)
            if data is None:
                raise ValueError("지도 타일 조회 실패")
            with Image.open(io.BytesIO(data)) as tile:
                canvas.paste(tile.convert("RGB"), (tx * 256 - left, ty * 256 - top))
    overlay = Image.new("RGBA", canvas.size)
    draw = ImageDraw.Draw(overlay)
    px, py = cx - left, cy - top
    accuracy = location["accuracy_m"]
    if accuracy and accuracy > 0:
        radius = min(2 * width, accuracy / meters_per_pixel)
        draw.ellipse((px - radius, py - radius, px + radius, py + radius),
                     fill=(30, 116, 230, 35), outline=(30, 116, 230, 180), width=3)
    draw.polygon([(px, py), (px - 10, py - 20), (px + 10, py - 20)], fill="#e3343e")
    draw.ellipse((px - 14, py - 40, px + 14, py - 12), fill="#e3343e", outline="white", width=3)
    draw.ellipse((px - 4, py - 30, px + 4, py - 22), fill="white")
    canvas = Image.alpha_composite(canvas.convert("RGBA"), overlay).convert("RGB")
    draw = ImageDraw.Draw(canvas)
    font_path = pathlib.Path("C:/Windows/Fonts/malgun.ttf")
    if font_path.exists():
        title_font = ImageFont.truetype(str(font_path), 18)
        text = f"PC 추정 위치 | 보고 정확도 {accuracy:,.0f} m" if accuracy is not None else "PC 추정 위치 | 정확도 알 수 없음"
    else:
        title_font = ImageFont.load_default()
        text = f"Estimated PC location | reported accuracy: {accuracy} m"
    draw.rectangle((0, 0, width, 38), fill="white")
    draw.text((12, 7), text, fill="#172638", font=title_font)
    credit = "© OpenStreetMap contributors"
    credit_font = ImageFont.load_default()
    box = draw.textbbox((0, 0), credit, font=credit_font)
    tw = box[2] - box[0]
    draw.rectangle((width - tw - 16, height - 25, width, height), fill="white")
    draw.text((width - tw - 8, height - 22), credit, fill="#222222", font=credit_font)
    output = io.BytesIO()
    canvas.save(output, "PNG")
    return output.getvalue()
