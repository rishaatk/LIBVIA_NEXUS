from PIL import Image, ImageDraw, ImageFont
import os

os.makedirs("static/icons", exist_ok=True)

for size, filename in [
    (192, "icon-192.png"),
    (512, "icon-512.png")
]:
    img = Image.new("RGB", (size, size), "#5b5bd6")
    draw = ImageDraw.Draw(img)

    margin = size // 8

    draw.rounded_rectangle(
        (margin, margin, size - margin, size - margin),
        radius=size // 7,
        fill="#ffffff"
    )

    draw.rectangle(
        (
            size * 0.30,
            size * 0.22,
            size * 0.70,
            size * 0.78
        ),
        fill="#5b5bd6"
    )

    draw.rectangle(
        (
            size * 0.35,
            size * 0.27,
            size * 0.65,
            size * 0.73
        ),
        fill="#ffffff"
    )

    draw.line(
        (
            size * 0.50,
            size * 0.27,
            size * 0.50,
            size * 0.73
        ),
        fill="#5b5bd6",
        width=max(2, size // 45)
    )

    img.save(f"static/icons/{filename}")

print("LIBVIA NEXUS icons created successfully.")