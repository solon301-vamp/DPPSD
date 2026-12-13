"""Membuat ikon tab persegi dari logo (jalankan sekali dari folder dashboard:  python buat_ikon.py)."""
import os
from PIL import Image

src = next((p for p in ("assets/logo_pal_asli.png", "assets/logo_pal.png") if os.path.exists(p)), None)
assert src, "Letakkan logo di assets/logo_pal.png terlebih dahulu"
im = Image.open(src).convert("RGBA")
s = im.size[0] / 630                      # kotak potong dihitung untuk lebar 630 px, lalu diskalakan
c = im.crop(tuple(int(v * s) for v in (5, 5, 262, 135)))   # hanya huruf PAL, tanpa lambang abu-abu dan tulisan INDONESIA
w, h = c.size; L = max(w, h)
kanvas = Image.new("RGBA", (L, L), (255, 255, 255, 255)); kanvas.alpha_composite(c, ((L - w) // 2, (L - h) // 2))
kanvas.resize((256, 256), Image.LANCZOS).save("assets/logo_pal_ikon.png")
print("Dibuat: assets/logo_pal_ikon.png")