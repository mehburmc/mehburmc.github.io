"""Site görsellerini (logo, ikonlar, og-image, ekran görüntüleri) kaynak dosyalardan üretir."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter

LOGO_SRC = Path(sys.argv[1])          # saydam arka planlı logo (png)
LAUNCHER = Path(sys.argv[2])          # mehbur-launcher klasörü
SITE = Path(sys.argv[3])              # mmc-site klasörü
ONLY_LOGO = "--yalniz-logo" in sys.argv[4:]  # ekran görüntülerine dokunma

ICON_SRC = LAUNCHER / "src-tauri/icons/icon.png"
SHOTS_SRC = LAUNCHER / "docs/screenshots"

img_dir = SITE / "assets/img"
shot_dir = img_dir / "screenshots"
icon_dir = SITE / "assets/icons"
for d in (img_dir, shot_dir, icon_dir):
    d.mkdir(parents=True, exist_ok=True)

BG = (5, 7, 10)            # sitenin arka plan rengi
GLOW = (0, 240, 255)       # turkuaz vurgu


def scale(im, size):
    """Saydam kenarlarda renk sızmasın diye alfa ile çarpılmış ölçekleme."""
    return im.convert("RGBa").resize(size, Image.LANCZOS).convert("RGBA")


def compose(size, height, background=None, glow=70):
    """Logoyu tuvalin ortasına, arkasında hafif bir ışıkla yerleştirir."""
    w, h = size
    canvas = Image.new("RGBA", size, (*background, 255) if background else (*GLOW, 0))
    if glow:
        # Siyah blok koyu zeminde kaybolmasın diye
        mask = Image.new("L", size, 0)
        rx, ry = height * 0.36, height * 0.36
        ImageDraw.Draw(mask).ellipse((w / 2 - rx, h / 2 - ry, w / 2 + rx, h / 2 + ry), fill=glow)
        mask = mask.filter(ImageFilter.GaussianBlur(height * 0.09))
        light = Image.new("RGBA", size, (*GLOW, 0))
        light.putalpha(mask)
        canvas.alpha_composite(light)
    art = scale(logo, (round(logo.width * height / logo.height), height))
    canvas.alpha_composite(art, ((w - art.width) // 2, (h - art.height) // 2))
    return canvas


# 0) Logo: çevresindeki boş saydam alan kırpılır
logo = Image.open(LOGO_SRC).convert("RGBA")
logo = logo.crop(logo.getchannel("A").point(lambda v: 255 if v > 24 else 0).getbbox())
print("logo", logo.size)

# 1) Hero logosu (saydam zemin). Ara boylar: tarayıcı ekran yoğunluğuna göre en yakınını seçer.
hero = compose((1200, 806), 790)
for width in (1200, 960, 720, 640):
    scale(hero, (width, round(806 * width / 1200))).save(
        img_dir / f"logo-{width}.webp", "WEBP", quality=85, method=6)

# 2) Navbar için küçük ikon (launcher ikonundan)
icon = Image.open(ICON_SRC).convert("RGBA")
print("icon", icon.size)
for s in (64, 128):
    scale(icon, (s, s)).save(img_dir / f"icon-{s}.webp", "WEBP", quality=90, method=6)

# 3) Favicon ve uygulama ikonları
icon.save(SITE / "favicon.ico", sizes=[(16, 16), (32, 32), (48, 48)])
for s in (192, 512):
    scale(icon, (s, s)).save(icon_dir / f"icon-{s}.png", optimize=True)
# iOS kendi köşelerini yuvarlar; şeffaflık istemez -> koyu zemin
compose((720, 720), 610, BG).convert("RGB").resize((180, 180), Image.LANCZOS).save(
    icon_dir / "apple-touch-icon.png", optimize=True)

# 4) Open Graph (Discord/Twitter önizleme) görseli 1200x630
compose((1200, 630), 570, BG).convert("RGB").save(
    img_dir / "og-image.jpg", "JPEG", quality=88, optimize=True, progressive=True)

# 5) Ekran görüntüleri: tam boy + küçük önizleme (thumbnail)
for p in [] if ONLY_LOGO else sorted(SHOTS_SRC.glob("*.png")):
    im = Image.open(p).convert("RGB")
    print("shot", p.name, im.size)
    full_w = min(im.width, 1600)
    im.resize((full_w, round(im.height * full_w / im.width)), Image.LANCZOS).save(
        shot_dir / f"{p.stem}.webp", "WEBP", quality=85, method=6)
    im.resize((640, round(im.height * 640 / im.width)), Image.LANCZOS).save(
        shot_dir / f"{p.stem}-thumb.webp", "WEBP", quality=80, method=6)

print("tamam")
