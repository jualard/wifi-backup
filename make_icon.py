from pathlib import Path
from PIL import Image, ImageDraw

SIZES = [256, 128, 64, 48, 32, 16]


def draw_icon(size: int) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = max(1, size // 16)
    radius = max(3, size // 5)
    draw.rounded_rectangle(
        [pad, pad, size - pad, size - pad],
        radius=radius,
        fill=(18, 25, 38, 255),
        outline=(56, 139, 253, 255),
        width=max(1, size // 32),
    )

    cx = size // 2
    cy_base = int(size * 0.68)
    stroke = max(2, size // 14)

    # Ondas Wi-Fi
    for idx, radius_wave in enumerate((0.44, 0.31, 0.18)):
        r = int(size * radius_wave)
        box = [cx - r, cy_base - r, cx + r, cy_base + r]
        color = (121, 192, 255, 255) if idx == 0 else (56, 139, 253, 255)
        draw.arc(box, start=215, end=325, fill=color, width=stroke)

    # Punto inferior / llave
    dot_r = max(2, size // 14)
    draw.ellipse(
        [cx - dot_r, cy_base - dot_r, cx + dot_r, cy_base + dot_r],
        fill=(230, 237, 243, 255),
    )

    # Mini escudo/llave en esquina inferior derecha para tamaños >= 48
    if size >= 48:
        badge_r = max(6, size // 6)
        bx0 = size - pad - badge_r * 2
        by0 = size - pad - badge_r * 2
        draw.ellipse(
            [bx0, by0, bx0 + badge_r * 2, by0 + badge_r * 2],
            fill=(31, 111, 235, 255),
            outline=(18, 25, 38, 255),
            width=max(1, size // 48),
        )
        inner = max(2, badge_r // 2)
        bcx, bcy = bx0 + badge_r, by0 + badge_r
        draw.ellipse(
            [bcx - inner, bcy - inner, bcx + inner, bcy + inner],
            fill=(240, 246, 252, 255),
        )

    return img


def main():
    out_dir = Path(__file__).resolve().parent / "assets"
    out_dir.mkdir(parents=True, exist_ok=True)
    ico_path = out_dir / "wifibackup.ico"

    frames = [draw_icon(s) for s in SIZES]
    frames[0].save(
        ico_path,
        format="ICO",
        sizes=[(s, s) for s in SIZES],
        append_images=frames[1:],
    )
    print(f"Icono generado en: {ico_path}")


if __name__ == "__main__":
    main()