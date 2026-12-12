"""Libro de inglés B2 · Business English: unidades*.py → libro.html → Ingles_B2_Business_libro.pdf (un solo comando)."""
import random, re, sys, time
from html import escape
from pathlib import Path
from unidades2 import U

HERE = Path(__file__).parent
HTML, PDF = HERE / "libro.html", HERE / "Ingles_B2_Business_libro.pdf"
LET = "abcdefghijklmnop"


def h1(t, sub=""):
    return f'<h1>{t}' + (f' <small>{sub}</small>' if sub else "") + "</h1>"


def table(headers, rows, cls=""):
    th = "".join(f"<th>{h}</th>" for h in headers)
    tr = "".join("<tr>" + "".join(f"<td>{c}</td>" for c in r) + "</tr>" for r in rows)
    return f'<table class="{cls}"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table>'


def allvocab(u):
    return [v for _, vs in u["vocab"] for v in vs]


def blank(s):
    return s.replace("___", "<b>__________</b>")


def lesson(n, u):
    out = [f'<section class="unit page-break"><div class="unit-tag">Unit {n}</div>', h1(u["en"], u["titulo"]),
           f'<p class="meta">{len(allvocab(u))} expresiones · {len(u["gramatica"])} puntos de gramática</p>']
    if "objetivos" in u:
        out.append('<div class="note"><b>Lesson objectives</b><ul>' + "".join(f"<li>{o}</li>" for o in u["objetivos"]) +
                   '</ul><b>Warm-up</b><ul>' + "".join(f"<li>{w}</li>" for w in u["warmup"]) + "</ul></div>")
    if u.get("tipo") == "texto":
        out.append('<h2>Reading</h2><div class="dialog text">' + "".join(f"<p>{p}</p>" for p in u["texto"]) + "</div>")
    else:
        out.append('<h2>Dialogue</h2><div class="dialog">' +
                   "".join(f'<div class="line"><b>{w}</b><span>{escape(t)}</span></div>' for w, t in u["texto"]) + "</div>")
    out.append("<h2>Vocabulary · Vocabulario clave</h2>")
    for cat, vs in u["vocab"]:
        if cat:
            out.append(f'<div class="cat">{cat}</div>')
        out.append(table(["Expression", "Meaning", "Español", "Example"],
                         [(e, m, f"<i>{es}</i>", f'<span class="ex">{ex}</span>') for e, m, es, ex in vs], "vocab"))
    out.append("<h2>Grammar & usage · Gramática y uso</h2>")
    for i, (t, exp, est, ex) in enumerate(u["gramatica"], 1):
        exs = "".join(f'<li>{e}<span class="es">{es}</span></li>' for e, es in ex)
        out.append(f'<div class="gram"><h3>{n}.{i} {t}</h3><p>{exp}</p><div class="pattern">{est}</div><ul class="ex">{exs}</ul></div>')
    if "correcciones" in u:
        rows = [(a, b, c) for a, b, c in u["correcciones"]]
        out.append('<h2>Correcciones respecto a la ficha de clase</h2>'
                   '<p class="meta">La ficha original tenía algunos errores. En este libro ya están corregidos:</p>'
                   + table(["En la ficha", "Correcto", "Por qué"], rows, "corr"))
    out.append("</section>")
    return "".join(out)


def gaps(title, items, sol, label, bank=True, seed=0):
    out = f"<h2>{title}</h2>"
    if bank:
        b = [a for _, a in items]
        random.Random(seed).shuffle(b)
        out += '<div class="bank">' + "".join(f'<span class="chip">{x}</span>' for x in b) + "</div>"
    out += '<ol class="sent">' + "".join(f"<li>{blank(s)}</li>" for s, _ in items) + "</ol>"
    sol.append(f"<b>{label}</b> " + " · ".join(f"{i}. {a}" for i, (_, a) in enumerate(items, 1)))
    return out


def workbook(n, u, sol):
    s = []
    out = [f'<section class="wb page-break"><div class="unit-tag">Workbook · Unit {n}</div>', h1(u["en"], u["titulo"])]
    k = iter("ABCDEFGHIJKL")

    rng = random.Random(n)
    a = rng.sample(allvocab(u), 8)
    right = a[:]
    rng.shuffle(right)
    rows = "".join(f'<tr><td class="num">{i+1}.</td><td>{w[0]}</td><td class="blank">____</td>'
                   f'<td class="num">{LET[i]})</td><td>{right[i][2]}</td></tr>' for i, w in enumerate(a))
    out.append(f'<h2>{next(k)}. Match each expression with its Spanish equivalent</h2><table class="match">{rows}</table>')
    s.append("<b>Match:</b> " + " · ".join(f"{i+1}-{LET[right.index(w)]}" for i, w in enumerate(a)))

    out.append(gaps(f"{next(k)}. Complete the sentences with the words in the box", u["huecos"], s, "Gaps:", seed=n))
    if "mc" in u:
        qs = "".join(f"<li>{q}<ol>" + "".join(f"<li>{o}</li>" for o in opts) + "</ol></li>" for q, opts, _ in u["mc"])
        out.append(f'<h2>{next(k)}. Multiple choice – choose the best answer</h2><ol class="mc">{qs}</ol>')
        s.append("<b>Multiple choice:</b> " + " · ".join(f"{i}-{LET[c]}" for i, (_, _, c) in enumerate(u["mc"], 1)))
    if "tf" in u:
        out.append(f'<h2>{next(k)}. True or false?</h2><ol class="sent">' +
                   "".join(f'<li>{t} <span class="tf">( T / F )</span></li>' for t, _ in u["tf"]) + "</ol>")
        s.append("<b>T/F:</b> " + " · ".join(f"{i}-{'T' if v else 'F'}" for i, (_, v) in enumerate(u["tf"], 1)))
    if "huecos2" in u:
        out.append(gaps(f"{next(k)}. Complete the sentences and dialogues", u["huecos2"], s, "Complete:", seed=n + 50))
    if "huecos3" in u:
        out.append(gaps(f"{next(k)}. Controlled practice (homework) – fill in the blanks, no word box!", u["huecos3"], s, "Controlled practice:", bank=False))
    if "transformar" in u:
        items = "".join(f'<li>{o}<br><span class="kw">{kw}</span><br>{blank(r)}</li>' for o, kw, r, _ in u["transformar"])
        out.append(f'<h2>{next(k)}. Key word transformation (B2 First style)</h2>'
                   f'<p class="meta">Completa la segunda frase para que signifique lo mismo que la primera. Usa la palabra clave sin cambiarla y entre 2 y 5 palabras.</p><ol class="sent">{items}</ol>')
        s.append("<b>Transformations:</b> " + " · ".join(f"{i}. {r[3]}" for i, r in enumerate(u["transformar"], 1)))
    out.append(f'<h2>{next(k)}. Translate into English</h2><ol class="sent">' +
               "".join(f'<li>{es}<div class="wline"></div></li>' for es, _ in u["traducir"]) + "</ol>")
    s.append("<b>Translation:</b> " + " · ".join(f"{i}. {en}" for i, (_, en) in enumerate(u["traducir"], 1)))
    out.append(f'<h2>{next(k)}. Reading – read the unit text again and mark true or false</h2><ol class="sent">' +
               "".join(f'<li>{t} <span class="tf">( T / F )</span></li>' for t, _ in u["vf"]) + "</ol>")
    s.append("<b>Reading:</b> " + " · ".join(f"{i}-{'T' if v else 'F'}" for i, (_, v) in enumerate(u["vf"], 1)))
    out.append(f'<h2>{next(k)}. Speaking</h2><ol class="sent">' + "".join(f"<li>{q}</li>" for q in u["speaking"]) + "</ol>")
    out.append(f'<h2>{next(k)}. Writing</h2><p>{u["writing"]}</p>' + '<div class="wline"></div>' * 12)
    out.append("</section>")
    sol.append(f'<div class="sol"><h3>Unit {n} · {u["en"]}</h3>' + "".join(f"<p>{x}</p>" for x in s) + "</div>")
    return "".join(out)


COVER = """<section class="cover">
<div class="cv-top">ENGLISH · LEVEL B2 · CEFR</div>
<div class="cv-en">Business<br>English</div>
<div class="cv-title">B2</div>
<div class="cv-sub">Student's Book · Workbook · Answer Key</div>
<div class="cv-box" style="color:#1f4e79;font-weight:700;font-size:11pt;padding:3mm 6mm">meetings · emails · negotiation · presentations · idioms</div>
<div class="cv-foot">12 unidades de inglés profesional y de empresa: más de 200 expresiones, gramática B2 explicada en español, ejercicios estilo B2 First y soluciones</div>
</section>"""


def intro():
    toc = "".join(f'<tr><td>Unit {i}</td><td class="big">{u["en"]}</td><td>{u["titulo"]}</td></tr>' for i, u in enumerate(U, 1))
    return f"""<section class="page-break">{h1("Cómo usar este libro", "How to use this book")}
<p>Libro de inglés de nivel <b>B2</b> centrado en el mundo laboral y empresarial: reuniones, emails, llamadas, presentaciones,
negociación, proyectos, finanzas, marketing, entrevistas y atención al cliente. La unidad 7 es la ficha de clase
<i>Metaphorical Language and Figurative Expressions</i>, corregida y ampliada.</p>
<table class="plain">
<tr><td class="big">1</td><td><b>Student's Book.</b> 12 unidades: diálogo o texto, vocabulario clave (inglés · definición · español · ejemplo) y gramática B2 explicada en español.</td></tr>
<tr><td class="big">2</td><td><b>Workbook.</b> Ejercicios por unidad: emparejar, completar, transformaciones tipo <i>B2 First</i>, traducción, comprensión lectora, speaking y writing.</td></tr>
<tr><td class="big">+</td><td><b>Apéndices.</b> Glosario de todas las expresiones de la A a la Z y soluciones.</td></tr>
</table>
<h2>Plan de estudio por unidad</h2>
<ol class="steps">
<li>Lee el diálogo o texto en voz alta. Subraya lo que no entiendas.</li>
<li>Estudia el vocabulario: tapa la columna «Español» e intenta deducir el significado; luego crea tu propia frase con cada expresión.</li>
<li>Lee la gramática y escribe tres ejemplos sobre tu trabajo.</li>
<li>Haz el Workbook sin mirar la unidad y corrige con las soluciones.</li>
<li>Practica el speaking en voz alta (grábate) y entrega el writing a tu profesor/a.</li>
</ol>
<div class="note"><b>Consejo:</b> en inglés profesional importa tanto <i>qué</i> dices como <i>cómo</i> lo dices. Fíjate en el registro (formal / informal) de cada expresión y en las fórmulas para suavizar: <i>could, might, I'm afraid, a bit</i>.</div>
<h2>Contents</h2>
<table class="plain toc">{toc}</table>
</section>"""


def build():
    sol = []
    parts = [COVER, intro(),
             '<section class="page-break divider"><div>Part 1</div><div class="dv-en">Student\'s Book</div><div>Libro del alumno</div></section>']
    parts += [lesson(i, u) for i, u in enumerate(U, 1)]
    parts.append('<section class="page-break divider"><div>Part 2</div><div class="dv-en">Workbook</div><div>Cuaderno de ejercicios</div></section>')
    parts += [workbook(i, u, sol) for i, u in enumerate(U, 1)]
    rows = sorted(((re.sub(r"^(to |a |an |the |\()", "", e).lower(), e, es, i) for i, u in enumerate(U, 1) for e, _, es, _ in allvocab(u)))
    parts.append(f'<section class="page-break">{h1("Appendix A · Glossary", "Glosario A–Z")}'
                 f'<p class="meta">{len(rows)} expresiones. U = unidad donde se estudia.</p>'
                 f'{table(["Expression", "Español", "U"], [(e, es, i) for _, e, es, i in rows], "vocab small")}</section>')
    parts.append(f'<section class="page-break">{h1("Appendix B · Answer key", "Soluciones")}'
                 '<p class="meta">Speaking y writing son de respuesta libre. En las transformaciones y traducciones puede haber otras respuestas correctas.</p>'
                 f'<div class="sols">{"".join(sol)}</div></section>')
    css = (HERE / "estilo.css").read_text(encoding="utf8")
    HTML.write_text(f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Business English B2</title>'
                    f'<style>{css}</style></head><body>{"".join(parts)}</body></html>', encoding="utf8")
    print(f"libro.html · {len(U)} unidades · {len(rows)} expresiones")


def topdf():
    from playwright.sync_api import sync_playwright
    header = """<div style="width:100%;font-family:Arial;font-size:6.5pt;color:#3c3f42;padding:0 13mm;
display:flex;justify-content:space-between;letter-spacing:0.6pt"><span>BUSINESS ENGLISH · B2</span><span>Inglés profesional</span></div>"""
    footer = """<div style="width:100%;font-family:Consolas,monospace;font-size:6.5pt;color:#3c3f42;text-align:center">
<span class="pageNumber"></span> / <span class="totalPages"></span></div>"""
    start = time.time()
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page()
        pg.goto(HTML.as_uri(), wait_until="networkidle")
        pg.pdf(path=str(PDF), format="A4", print_background=True, prefer_css_page_size=True,
               display_header_footer=True, header_template=header, footer_template=footer)
        b.close()
    if PDF.stat().st_mtime < start:
        sys.exit("ERROR: el PDF no se ha actualizado")
    import pymupdf
    d = pymupdf.open(PDF)
    if "Unit 12" not in d[-1].get_text():  # Chromium a veces corta el PDF sin avisar
        sys.exit(f"ERROR: PDF cortado ({d.page_count} páginas); vuelve a ejecutar")
    print(f"{PDF.name} · {d.page_count} páginas · {PDF.stat().st_size // 1024} KB")


if __name__ == "__main__":
    for u in U:  # comprobación: cada unidad tiene lo que el cuaderno necesita
        assert len(allvocab(u)) >= 8 and u["huecos"] and u["traducir"] and u["vf"], u["en"]
    build()
    topdf()
