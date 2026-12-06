"""Make reproducible review sheets; inspect them before sharing a village render."""

import argparse
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# Relative anchors in the 400-person overview. Crops stay at native resolution.
REGIONS = [
    ("좌상단 숲과 비탈", 0.13, 0.17),
    ("우상단 숲과 길", 0.88, 0.16),
    ("좌하단 물과 해안선", 0.09, 0.81),
    ("우하단 물과 해안선", 0.90, 0.84),
    ("무대와 광장 지붕", 0.51, 0.49),
    ("왼쪽 골목", 0.34, 0.55),
    ("오른쪽 골목", 0.65, 0.48),
    ("앞쪽 골목", 0.46, 0.69),
    ("뒤쪽 골목", 0.53, 0.32),
    ("북서 출구 · 마지막 가게에서 숲길까지", 0.29, 0.105),
    ("서쪽 출구 · 돌턱과 굽이", 0.083, 0.395),
]
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"


def make_sheets(bare, snow, destination):
    frames = [Image.open(path).convert("RGB") for path in (bare, snow)]
    if frames[0].size != frames[1].size:
        raise ValueError("두 시점의 전경 크기가 다릅니다.")
    width, height = frames[0].size
    destination.mkdir(parents=True, exist_ok=True)
    font = ImageFont.truetype(FONT, 15, index=1)
    overview = Image.new("RGB", (780, 260), "#211a20")
    draw = ImageDraw.Draw(overview)
    for index, frame in enumerate(frames):
        thumb = frame.copy()
        thumb.thumbnail((386, 224), Image.Resampling.LANCZOS)
        x = index * 393
        overview.paste(thumb, (x, 34))
        draw.text((x + 6, 5), ("400명 · 구매 0건", "400명 · 구매 120건")[index], font=font)
    overview.save(destination / "overview.jpg", quality=93)

    cw, ch = min(430, width), min(240, height)
    for number, start in enumerate(range(0, len(REGIONS), 3), 1):
        group = REGIONS[start : start + 3]
        sheet = Image.new("RGB", (cw * 2 + 8, (ch + 34) * len(group)), "#211a20")
        draw = ImageDraw.Draw(sheet)
        for row, (name, rx, ry) in enumerate(group):
            x = max(0, min(round(rx * width - cw / 2), width - cw))
            y = max(0, min(round(ry * height - ch / 2), height - ch))
            top = row * (ch + 34)
            for index, (frame, count) in enumerate(zip(frames, (0, 120))):
                left = index * (cw + 8)
                draw.text((left + 6, top + 4), f"{name} · 구매 {count}건", font=font)
                sheet.paste(frame.crop((x, y, x + cw, y + ch)), (left, top + 34))
        sheet.save(destination / f"detail-{number}.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for arg in ("bare", "snow", "destination"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    make_sheets(args.bare, args.snow, args.destination)
