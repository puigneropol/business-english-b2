"""App de estudio (PWA instalable en el móvil): python app.py → index.html + manifest + sw.js + iconos

Lee los mismos datos que el libro (unidades*.py), así que si cambias una unidad basta con volver a ejecutarlo.
"""
import hashlib, json, re
from pathlib import Path
from unidades2 import U

HERE = Path(__file__).parent
strip = lambda s: re.sub(r"<[^>]+>", "", s)

data = []
for i, u in enumerate(U, 1):
    vocab = [list(v) for _, vs in u["vocab"] for v in vs]
    frases = [[strip(en), strip(es)] for _, _, _, ex in u["gramatica"] for en, es in ex
              if "→" not in en and not es.startswith(("El ", "Los ", "Otras", "La "))]  # fuera las notas de gramática
    frases += [[en, es] for es, en in u["traducir"]]
    huecos = [[s, a] for s, a in u["huecos"] + u.get("huecos2", []) + u.get("huecos3", [])]
    data.append(dict(n=i, en=u["en"], es=u["titulo"], vocab=vocab, frases=frases, huecos=huecos))

html = (HERE / "app_plantilla.html").read_text(encoding="utf8").replace("/*DATA*/", json.dumps(data, ensure_ascii=False))
out = HERE / "index.html"
out.write_text(html, encoding="utf8")
(HERE / "Business_English_B2_app.html").unlink(missing_ok=True)  # nombre antiguo

# PWA: manifest, service worker (la versión cambia con el contenido para que el móvil se actualice) e iconos
ver = hashlib.sha1(html.encode("utf8")).hexdigest()[:10]
(HERE / "manifest.webmanifest").write_text(json.dumps(dict(
    name="Business English B2", short_name="Business B2", start_url=".", scope=".", display="standalone",
    background_color="#f5f7fa", theme_color="#1f4e79", lang="es",
    icons=[dict(src=f"icon-{s}.png", sizes=f"{s}x{s}", type="image/png", purpose="any maskable") for s in (192, 512)]), indent=1), encoding="utf8")
(HERE / "sw.js").write_text((HERE / "sw_plantilla.js").read_text(encoding="utf8").replace("__VER__", ver), encoding="utf8")
from PIL import Image, ImageDraw, ImageFont
for size in (192, 512):
    im = Image.new("RGB", (size, size), "#1f4e79")
    d = ImageDraw.Draw(im)
    f = ImageFont.truetype("segoeuib.ttf", size // 3)
    d.text((size / 2, size / 2), "B2", font=f, fill="white", anchor="mm")
    im.save(HERE / f"icon-{size}.png")
print(f"{out.name} · {sum(len(d['vocab']) for d in data)} expresiones · {sum(len(d['frases']) for d in data)} frases · {sum(len(d['huecos']) for d in data)} huecos")
