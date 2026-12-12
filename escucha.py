"""Audios de estudio (listening) por unidad + cuaderno de audición en PDF, como los del HSK 1.

    python escucha.py [n ...]   → audio/unit_01.mp3 … unit_12.mp3 y Escucha_B2.pdf

Voces neuronales de Microsoft vía edge-tts (necesita internet); ffmpeg monta y añade los silencios.
Los fragmentos se guardan en audio/_cache: volver a ejecutarlo solo sintetiza lo que haya cambiado.
Cada pista: 1) vocabulario (escucha y repite) · 2) diálogo/texto normal y lento · 3) verdadero o falso · 4) elige A, B o C · 5) traduce.
Los ejercicios 3 y 4 se generan a partir del vocabulario del libro (semilla fija), así que siempre son coherentes con él.
"""
import asyncio, hashlib, random, re, subprocess, sys
from pathlib import Path

import edge_tts
from playwright.sync_api import sync_playwright

from build import U, h1, allvocab

HERE = Path(__file__).parent
OUT = HERE / "audio"
CACHE = OUT / "_cache"
CACHE.mkdir(parents=True, exist_ok=True)

VOZ = {"M": "en-GB-RyanNeural", "F": "en-GB-SoniaNeural", "N": "en-US-JennyNeural", "ES": "es-ES-ElviraNeural"}
MUJERES = {"Laura", "Marta", "Ana", "Clara", "Receptionist", "Chair", "Seller", "Agent"}
NUM = "uno dos tres cuatro cinco seis siete ocho nueve diez once doce".split()


def clean(t):
    t = re.sub(r"<[^>]+>", " ", t)
    return t.replace(" sb", " somebody").replace(" sth", " something").replace("sb's", "somebody's").replace("/", " or ")


# ───────────────────────────── ejercicios ─────────────────────────────
def ejercicios(n, u):
    """VF: (expresión que se oye, significado en español del cuaderno, ¿verdadero?)
    ELIGE: (frase de ejemplo que se oye, [A, B, C] expresiones, índice correcto)"""
    rng = random.Random(1000 + n)
    v = allvocab(u)
    vf = []
    for i, w in enumerate(rng.sample(v, 5)):
        ok = rng.random() < 0.5
        es = w[2] if ok else rng.choice([x for x in v if x is not w])[2]
        vf.append((w[0], es, ok))
    elige = []
    for w in rng.sample(v, 5):
        ops = [w] + rng.sample([x for x in v if x is not w], 2)
        rng.shuffle(ops)
        elige.append((w[3], [o[0] for o in ops], ops.index(w)))
    return vf, elige


# ───────────────────────────── audio ─────────────────────────────
def key(*a):
    return hashlib.sha1("|".join(a).encode("utf8")).hexdigest()[:16]


def tts(text, voz, rate="-5%"):
    return ("tts", clean(text), VOZ[voz], rate)


def sil(s):
    return ("sil", round(s, 1))


async def synth(jobs):
    sem = asyncio.Semaphore(6)

    async def one(text, voice, rate, mp3):
        async with sem:
            for intento in range(4):  # el servicio a veces corta la conexión
                try:
                    await edge_tts.Communicate(text, voice, rate=rate).save(str(mp3))
                    return
                except Exception:
                    if intento == 3:
                        raise
                    await asyncio.sleep(2)
    await asyncio.gather(*(one(*j) for j in jobs))


def wav(seg):
    if seg[0] == "sil":
        p = CACHE / f"sil_{seg[1]}.wav"
        if not p.exists():
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", "anullsrc=r=24000:cl=mono", "-t", str(seg[1]), str(p)], check=True)
        return p
    return CACHE / f"{key(*seg[1:])}.wav"


def ensure(segs):
    todo = {key(*s[1:]): s for s in segs if s[0] == "tts" and not wav(s).exists()}
    jobs = [(t, v, r, CACHE / f"{k}.mp3") for k, (_, t, v, r) in todo.items()]
    if jobs:
        print(f"  sintetizando {len(jobs)} fragmentos…")
        asyncio.run(synth(jobs))
        for _, _, _, mp3 in jobs:
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(mp3), "-ar", "24000", "-ac", "1", str(mp3.with_suffix(".wav"))], check=True)
            mp3.unlink()


def es(t):
    return [tts(t, "ES", "+0%"), sil(0.8)]


def pausa(t, k=0.07, base=1.2):
    return sil(base + k * len(t))  # pausa para repetir proporcional a la longitud


def pista(n, u):
    vf, elige = ejercicios(n, u)
    s = es(f"Unidad {NUM[n-1]}. {u['titulo']}.")
    s += es("Ejercicio uno. Vocabulario. Escucha y repite la expresión y después la frase de ejemplo.")
    for e, _, _, ex in allvocab(u):
        s += [tts(e, "F", "-15%"), pausa(e, base=1.8), tts(ex, "M"), pausa(ex)]
    if u.get("tipo") == "texto":
        lineas = [("F", p) for p in u["texto"]]
        s += es("Ejercicio dos. Escucha el texto.")
    else:
        lineas = [("F" if w in MUJERES else "M", t) for w, t in u["texto"]]
        s += es("Ejercicio dos. Escucha el diálogo.")
    for v, t in lineas:
        s += [tts(t, v), sil(0.5)]
    s += es("Ahora más despacio. Repite cada frase en la pausa.")
    for v, t in lineas:
        for frase in re.split(r"(?<=[.?!])\s+", clean(t)):
            if frase.strip():
                s += [tts(frase, v, "-25%"), pausa(frase)]
    s += es("Ejercicio tres. Escucha la expresión y marca si el significado del cuaderno es verdadero o falso. Cada expresión se oye dos veces.")
    for i, (e, _, _) in enumerate(vf):
        s += es(f"Número {NUM[i]}.") + [tts(e, "N"), sil(1.5), tts(e, "N"), sil(4)]
    s += es("Ejercicio cuatro. Escucha la frase y elige qué expresión del cuaderno contiene: A, B o C. Cada frase se oye dos veces.")
    for i, (ex, _, _) in enumerate(elige):
        s += es(f"Número {NUM[i]}.") + [tts(ex, "N"), sil(1.5), tts(ex, "N"), sil(5)]
    s += es("Ejercicio cinco. Traduce al inglés en la pausa. Después escucharás la respuesta.")
    for es_, en in u["traducir"]:
        s += es(es_)[:1] + [pausa(en, k=0.09, base=3), tts(en, "M"), sil(2)]
    s += es(f"Fin de la unidad {NUM[n-1]}.")
    return s


def montar(n, segs):
    ensure(segs)
    lst = CACHE / f"lista_{n:02d}.txt"
    lst.write_text("".join(f"file '{wav(x).as_posix()}'\n" for x in segs), encoding="utf8")
    mp3 = OUT / f"unit_{n:02d}.mp3"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", str(lst), "-c:a", "libmp3lame", "-b:a", "64k",
                    "-metadata", f"title=Business English B2 · Unit {n}", "-metadata", "album=Business English B2 · Listening",
                    "-metadata", f"track={n}", str(mp3)], check=True)
    return dur(mp3)


def dur(mp3):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(mp3)], capture_output=True, text=True)
    return float(r.stdout or 0)


# ───────────────────────────── cuaderno de audición ─────────────────────────────
def hoja(durs):
    parts, sol, trans = [], [], []
    toc = "".join(f'<tr><td>Unit {i}</td><td class="big">{u["en"]}</td><td>unit_{i:02d}.mp3 · {int(d // 60)}:{int(d % 60):02d}</td></tr>'
                  for i, (u, d) in enumerate(zip(U, durs), 1))
    parts.append(f"""<section>{h1("Listening workbook", "Cuaderno de audición")}
<p>Un audio por unidad (<b>audio/unit_01.mp3</b> … <b>unit_12.mp3</b>), también disponibles en la app. Escúchalo después de estudiar la unidad del libro.
Las instrucciones se oyen en español:</p>
<ol class="steps"><li><b>Vocabulary:</b> cada expresión (voz de mujer) y su frase de ejemplo (voz de hombre). Repítelas en voz alta en la pausa.</li>
<li><b>Dialogue / Reading:</b> primero a velocidad normal, después frase a frase y más despacio para repetir.</li>
<li><b>True or false:</b> escucha la expresión y marca si el significado en español de esta hoja es correcto.</li>
<li><b>Choose:</b> escucha una frase y rodea la expresión (A, B o C) que aparece en ella.</li>
<li><b>Translate:</b> oyes una frase en español, la dices en inglés en la pausa y después oyes la respuesta.</li></ol>
<div class="note">Haz los ejercicios 3 y 4 <b>sin mirar las transcripciones</b>. Corrige con las soluciones y vuelve a escuchar lo que hayas fallado leyendo la transcripción.</div>
<table class="plain toc">{toc}</table></section>""")
    for n, u in enumerate(U, 1):
        vf, elige = ejercicios(n, u)
        a = "".join(f'<li>{es_} <span class="tf">( T / F )</span></li>' for _, es_, _ in vf)
        b = "".join('<li><div class="opts">' + "".join(f'<span><b>{"ABC"[k]}</b> {o}</span>' for k, o in enumerate(ops)) + "</div></li>"
                    for _, ops, _ in elige)
        parts.append(f'<section class="wb page-break"><div class="unit-tag">Listening · Unit {n} · unit_{n:02d}.mp3</div>{h1(u["en"], u["titulo"])}'
                     f'<h2>3. True or false?</h2><ol class="sent">{a}</ol><h2>4. Choose the expression you hear</h2><ol class="sent">{b}</ol></section>')
        sol.append(f'<div class="sol"><h3>Unit {n}</h3><p>3. ' + ", ".join(f"{i+1}-{'T' if v else 'F'}" for i, (_, _, v) in enumerate(vf))
                   + "</p><p>4. " + ", ".join(f"{i+1}-{'ABC'[c]}" for i, (_, _, c) in enumerate(elige)) + "</p></div>")
        trans.append(f'<div class="trans"><h3>Unit {n}</h3><p><b>3.</b> ' + " · ".join(e for e, _, _ in vf)
                     + '</p><p><b>4.</b></p><ol class="sent">' + "".join(f"<li>{ex}</li>" for ex, _, _ in elige) + "</ol></div>")
    parts.append(f'<section class="page-break">{h1("Answer key", "Soluciones")}<div class="sols">{"".join(sol)}</div></section>')
    parts.append(f'<section class="page-break">{h1("Transcripts", "Transcripciones")}<p class="meta">El vocabulario, el diálogo y las traducciones de cada audio son los de la unidad del libro.</p>{"".join(trans)}</section>')
    css = (HERE / "estilo.css").read_text(encoding="utf8") + """
.opts { display: flex; gap: 8mm; flex-wrap: wrap; } .opts b { color: #1f4e79; margin-right: 1.5mm; }
.trans { break-inside: avoid; } .toc td:last-child { color: #666; font-size: 8.5pt; }"""
    html = HERE / "escucha.html"
    html.write_text(f'<!doctype html><html lang="es"><head><meta charset="utf-8"><style>{css}</style></head><body>{"".join(parts)}</body></html>', encoding="utf8")
    pdf = HERE / "Escucha_B2.pdf"
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(html.as_uri(), wait_until="networkidle")
        pg.pdf(path=str(pdf), format="A4", print_background=True, prefer_css_page_size=True, display_header_footer=True,
               header_template='<div style="width:100%;font-family:Arial;font-size:6.5pt;color:#3c3f42;padding:0 13mm">BUSINESS ENGLISH B2 · Listening</div>',
               footer_template='<div style="width:100%;font-family:Consolas;font-size:6.5pt;text-align:center"><span class="pageNumber"></span> / <span class="totalPages"></span></div>')
        b.close()
    print(f"{pdf.name} escrito")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf8")
    for n, u in enumerate(U, 1):  # autocomprobación de los ejercicios generados
        vf, elige = ejercicios(n, u)
        assert len(vf) == 5 and len(elige) == 5 and all(len(set(o)) == 3 for _, o, _ in elige)
        assert all((dict((w[0], w[2]) for w in allvocab(u))[e] == es_) == ok for e, es_, ok in vf)
    solo = [int(x) for x in sys.argv[1:]] or range(1, len(U) + 1)
    durs = []
    for n in range(1, len(U) + 1):
        if n in solo:
            print(f"Unit {n}")
            durs.append(montar(n, pista(n, U[n - 1])))
        else:
            durs.append(dur(OUT / f"unit_{n:02d}.mp3"))
    print("Duraciones:", ", ".join(f"{int(d // 60)}:{int(d % 60):02d}" for d in durs))
    hoja(durs)
