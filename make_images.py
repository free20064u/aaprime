from PIL import Image, ImageDraw, ImageFont
import os


def make_product_image(name, bg_color, text_color, accent_color, filename, size=(500, 500)):
    img = Image.new('RGB', size, bg_color)
    draw = ImageDraw.Draw(img)
    draw.ellipse([50, 50, size[0] - 50, size[1] - 50], outline=accent_color, width=8)
    try:
        font_large = ImageFont.truetype("arial.ttf", 40)
        font_small = ImageFont.truetype("arial.ttf", 24)
    except Exception:
        font_large = ImageFont.load_default()
        font_small = ImageFont.load_default()
    words = name.split()
    lines = []
    current = ""
    for word in words:
        test = current + " " + word if current else word
        bbox = draw.textbbox((0, 0), test, font=font_large)
        if bbox[2] - bbox[0] < size[0] - 100:
            current = test
        else:
            lines.append(current)
            current = word
    if current:
        lines.append(current)
    total_height = len(lines) * 55
    y = (size[1] - total_height) // 2
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font_large)
        w = bbox[2] - bbox[0]
        draw.text(((size[0] - w) // 2, y), line, fill=text_color, font=font_large)
        y += 55
    img.save(filename, 'PNG')
    print(f"Created {filename}")


os.makedirs("static/drink_images", exist_ok=True)
make_product_image(
    "5 Star Energy", (25, 25, 112), (255, 255, 255), (255, 215, 0),
    "static/drink_images/five_star_energy.png",
)
make_product_image(
    "Puma Cola", (139, 0, 0), (255, 255, 255), (255, 140, 0),
    "static/drink_images/puma_cola.png",
)
make_product_image(
    "U-Fresh Sachets Milk", (255, 255, 255), (70, 130, 180), (255, 165, 0),
    "static/drink_images/ufresh_sachets_milk.png",
)
print("Done")
