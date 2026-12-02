#!/usr/bin/env python3
"""Genera la sección de repaso general del Certamen 2.

Lee los Markdown de ../Anatopato/Certamen2/Repaso/ y escribe:
    repaso/index.html          portada con los 17 archivos
    repaso/NN_Tema.html        un archivo por capítulo
    repaso/99_Integrador.html  el cruce transversal

Uso:
    python3 _build/build_repaso.py
"""
import html
import json
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
SRC = ROOT.parent / "Anatopato" / "Certamen2" / "Repaso"
OUT = ROOT / "repaso"

CSS = (BUILD / "theme.css").read_text(encoding="utf-8")
JS = (BUILD / "theme.js").read_text(encoding="utf-8")
TPL = (BUILD / "template.html").read_text(encoding="utf-8")

EMDASH = "\u2014"

EXTRA_CSS = """
.qa{border-left:3px solid #7f1d1d;padding:.1rem 0 .1rem 1rem;margin:1.4rem 0 .2rem}
.qa p{margin:.2rem 0}
.qa strong:first-child{color:#7f1d1d}
[data-theme="dark"] .qa strong:first-child{color:#e8a5a5}
.qa + blockquote{margin:.2rem 0 1.5rem 1rem;border-left:2px solid var(--line);color:var(--muted);font-size:.92rem}
.qa + blockquote p{margin:.2rem 0}
.rep-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(240px,1fr));gap:.8rem}
.rep-grid a{display:block;padding:.9rem 1rem;border:1px solid var(--line);border-radius:10px;text-decoration:none;color:inherit;background:var(--surface)}
.rep-grid a:hover{border-color:#7f1d1d}
.rep-grid .n{font-family:var(--font-mono,monospace);font-size:.8rem;color:var(--muted)}
.rep-grid h3{margin:.15rem 0 .3rem;font-size:1rem}
.rep-grid p{margin:0;font-size:.85rem;color:var(--muted)}
"""


def clean(text: str) -> str:
    text = re.sub(r"(?<=\|)\s*(?:\*\*)?[\u2014\u2013](?:\*\*)?\s*(?=\|)", " No aplica ", text)
    text = text.replace(EMDASH, ", ")
    text = re.sub(r",\s*,+", ",", text)
    text = re.sub(r"\(\s*,\s*", "(", text)
    text = re.sub(r",\s*\)", ")", text)
    text = re.sub(r",\s*([.;:!?])", r"\1", text)
    return text


def slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = re.sub(r"[^a-zA-Z0-9]+", "-", text).strip("-").lower()
    return text[:64] or "seccion"


def pandoc(md: str) -> str:
    proc = subprocess.run(
        ["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
        input=md, capture_output=True, text=True, check=True,
    )
    return proc.stdout


def citations(md: str) -> str:
    md = re.sub(
        r"\[cap\s*(\d+),\s*(diapo|p\.)\s*([0-9][0-9,\-\s]*?)\]",
        r'<span class="cite">cap \1, \2 \3</span>', md,
    )
    md = re.sub(
        r"\[(diapo|p\.)\s*([0-9][0-9,\-\s]*?)\]",
        r'<span class="cite">\1 \2</span>', md,
    )
    return md


def plain(md: str) -> str:
    t = re.sub(r"[*_`#]", "", md)
    t = re.sub(r"\[[^\]]*\]\([^)]*\)", "", t)
    return html.escape(t.strip())


def read(path: Path):
    md = clean(path.read_text(encoding="utf-8"))
    lines = md.splitlines()
    title = ""
    for i, line in enumerate(lines):
        if line.startswith("# "):
            title = line[2:].strip()
            lines = lines[:i] + lines[i + 1:]
            break
    body_md = "\n".join(lines).lstrip("\n")
    # primer blockquote = alcance
    alcance = ""
    m = re.search(r"^>\s*(.+?)(?=\n\n|\Z)", body_md, re.S | re.M)
    if m:
        alcance = " ".join(x.lstrip("> ").strip() for x in m.group(1).splitlines())
        body_md = body_md.replace(m.group(0), "", 1)
    return title, alcance, body_md


def render(path: Path, page_title: str, eyebrow: str, lede: str, meta: list) -> str:
    md = clean(path.read_text(encoding="utf-8"))
    md = re.sub(r"^# .*?$", "", md, count=1, flags=re.M)
    body = pandoc(citations(md))
    body = re.sub(r"<h2[^>]*>", "<h2>", body)
    body = re.sub(r"(<blockquote>\s*<p>)<strong>Alcance:</strong>\s*", r"\1", body)
    body = re.sub(r"(<blockquote>\s*<p>)Alcance:\s*", r"\1", body)
    body = re.sub(r"(<blockquote>\s*<p>)(.)",
                  lambda m: m.group(1) + m.group(2).upper(), body, count=1)

    body = re.sub(r"<p><strong>(\d+)\.\s*", r'<div class="qa"><p><strong>\1. ', body)
    body = re.sub(r'(<div class="qa"><p>.*?</p>)', r"\1</div>", body, flags=re.S)

    parts = re.split(r"(?=<h2\b)", body)
    head = parts[0].strip()
    frags = [p for p in parts[1:] if p.strip()]
    if head:
        frags = [f"<h2>Alcance</h2>\n{head}"] + frags
    sections, titles = [], []
    for i, frag in enumerate(frags, 1):
        t = re.search(r"<h2[^>]*>(.*?)</h2>", frag, re.S)
        name = re.sub(r"<[^>]+>", "", t.group(1)).strip() if t else "Sección"
        titles.append(name)
        frag = re.sub(
            r"<table>.*?</table>",
            lambda m: f'<div class="table-wrap" role="region" aria-label="Tabla: {html.escape(name)}" tabindex="0">{m.group(0)}</div>',
            frag, flags=re.S,
        )
        sections.append(
            f'<section id="sec-{i:02d}-{slug(name)}" class="card">\n'
            f'<div class="section-kicker"><span class="n">{i:02d}</span> {html.escape(name)}</div>\n'
            f"{frag}\n</section>"
        )

    meta_html = "".join(
        f"<div><span>{html.escape(k)}</span><strong>{html.escape(v)}</strong></div>" for k, v in meta
    )
    hero = f"""<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">{html.escape(eyebrow)}</p>
    <h1>{html.escape(page_title)}</h1>
    <p class="lede">{html.escape(lede)}</p>
    <div class="meta-grid">{meta_html}</div>
    <div class="hero-actions">
      <button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>
      <button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>
      <a class="btn" href="index.html">Todos los temas</a>
    </div>
  </div>
</header>"""

    toc = "\n".join(
        f'        <li><a href="#sec-{i:02d}-{slug(t)}">{html.escape(t)}</a></li>'
        for i, t in enumerate(titles, 1)
    )
    out = TPL
    for key, val in {
        "%%TITLE%%": html.escape(f"{page_title} · Repaso C2 · Anatomía Patológica UBB"),
        "%%DESC%%": html.escape(lede),
        "%%CSS%%": CSS + EXTRA_CSS,
        "%%HERO%%": hero,
        "%%TOC%%": toc,
        "%%NAV%%": '<a href="index.html">Repaso C2</a>',
        "%%BODY%%": "".join(sections),
        "%%JS%%": JS,
        "%%CREDITS%%": "../creditos.html",
    }.items():
        out = out.replace(key, val)
    if EMDASH in out:
        raise SystemExit(f"Em dash detectado en {path.name}")
    return out


def hub(pages: list) -> str:
    cards = []
    for p in pages:
        cards.append(
            f'    <a href="{p["file"]}"><span class="n">{p["n"]}</span>'
            f'<h3>{html.escape(p["title"])}</h3><p>{html.escape(p["sub"])}</p></a>'
        )
    n_preg = sum(p["q"] for p in pages)
    hero = f"""<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">Anatomía Patológica · Certamen 2</p>
    <h1>Repaso general<br>por tema</h1>
    <p class="lede">{n_preg} preguntas generales, diez por capítulo, con respuesta y cita. Al final, un integrador que cruza los 16 capítulos.</p>
    <div class="meta-grid">
      <div><span>Temas</span><strong>{len(pages) - 1}</strong></div>
      <div><span>Preguntas</span><strong>{n_preg}</strong></div>
      <div><span>Fuente</span><strong>Clases 11 a 22 y Robbins 23 a 26</strong></div>
      <div><span>Ramo</span><strong>Anatomía Patológica · UBB 2026-2</strong></div>
    </div>
    <div class="hero-actions">
      <button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>
      <button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>
      <a class="btn" href="../c2/index.html">Guías del C2</a>
    </div>
  </div>
</header>"""
    body = f"""<section id="temas" class="card">
  <div class="section-kicker"><span class="n">01</span> Temas</div>
  <h2>Los dieciséis capítulos</h2>
  <div class="rep-grid">
{chr(10).join(cards[:-1])}
  </div>
</section>

<section id="integrador" class="card">
  <div class="section-kicker"><span class="n">02</span> Cierre</div>
  <h2>Integrador transversal</h2>
  <p>Treinta preguntas que comparan el mismo proceso en órganos distintos: adaptación celular,
  inflamación, hemodinamia, neoplasia, inmunidad e infección.</p>
  <p><a class="btn primary" href="{pages[-1]['file']}">Abrir el integrador</a></p>
</section>

<section id="metodo" class="card">
  <div class="section-kicker"><span class="n">03</span> Método</div>
  <h2>Cómo usarlo</h2>
  <ol>
    <li>Lee el <strong>esqueleto</strong> del capítulo: cuatro a seis líneas con la columna vertebral del tema.</li>
    <li>Tapa la respuesta y contesta en voz alta. Si no sale en diez segundos, no la sabes.</li>
    <li>Lee el <strong>error típico</strong>: es la trampa que el certamen suele usar.</li>
    <li>Cierra con el integrador, que compara el mismo proceso entre órganos.</li>
  </ol>
  <p class="small">Los capítulos 11 a 22 salen de las presentaciones del profesor, con cita de diapositiva.
  Los capítulos 23 a 26 no tienen clase: salen del Robbins, con cita de página.</p>
</section>"""
    toc = """<li><a href="#temas">Temas</a></li>
        <li><a href="#integrador">Integrador</a></li>
        <li><a href="#metodo">Método</a></li>"""
    out = TPL
    for key, val in {
        "%%TITLE%%": "Repaso general C2 · Anatomía Patológica UBB",
        "%%DESC%%": "Preguntas generales por tema del Certamen 2, con respuesta y cita.",
        "%%CSS%%": CSS + EXTRA_CSS,
        "%%HERO%%": hero,
        "%%TOC%%": toc,
        "%%NAV%%": '<a href="../c2/index.html">Guías C2</a>',
        "%%BODY%%": body,
        "%%JS%%": JS,
        "%%CREDITS%%": "../creditos.html",
    }.items():
        out = out.replace(key, val)
    return out


META = [
    ("11_Vasos_sanguineos", "11", "Vasos sanguíneos", "Placa, aneurisma y vasculitis por calibre", 66, "clase"),
    ("12_Corazon", "12", "Corazón", "Valvulopatía, endocarditis y miocardiopatías", 70, "clase"),
    ("13_Leucocitos_ganglios_bazo_timo", "13", "Leucocitos, ganglios, bazo y timo", "Linfomas, mieloma y Hodgkin", 100, "clase"),
    ("14_Eritrocitos_trastornos_hemorragicos", "14", "Eritrocitos y trastornos hemorrágicos", "Anemias, trombocitopenias y CID", 65, "clase"),
    ("15_Pulmon", "15", "Pulmón", "SDRA, EPOC, intersticiales y tumores", 140, "clase"),
    ("16_Cabeza_y_cuello", "16", "Cabeza y cuello", "Precancerosas, laringe y salivales", 71, "clase"),
    ("17_Tubo_digestivo", "17", "Tubo digestivo", "Barrett, EII y cáncer colorrectal", 99, "clase"),
    ("18_Higado_y_via_biliar", "18", "Hígado y vía biliar", "Hepatitis, cirrosis y tumores", 116, "clase"),
    ("19_Pancreas", "19", "Páncreas", "Pancreatitis y adenocarcinoma", 25, "clase"),
    ("20_Rinon", "20", "Riñón", "Glomerulopatías, LTA y tumores", 59, "clase"),
    ("21_Vias_urinarias_genital_masculino", "21", "Vías urinarias y genital masculino", "Urotelial, germinales y próstata", 56, "clase"),
    ("22_Genital_femenino", "22", "Genital femenino", "Ovario, endometrio y placenta", 94, "clase"),
    ("23_Mama", "23", "Mama", "In situ, invasor y receptores", 0, "libro"),
    ("24_Sistemas_endocrinos", "24", "Sistema endocrino", "Tiroides, suprarrenal y diabetes", 0, "libro"),
    ("25_Piel", "25", "Piel", "Melanoma y carcinomas cutáneos", 0, "libro"),
    ("26_Huesos_articulaciones_tejidos_blandos", "26", "Huesos y partes blandas", "Osteoporosis, artritis y tumores óseos", 0, "libro"),
]


def main() -> int:
    OUT.mkdir(exist_ok=True)
    pages = []
    for base, num, title, sub, diapos, fuente in META:
        src = SRC / f"{base}.md"
        md = clean(src.read_text(encoding="utf-8"))
        q = len(re.findall(r"^\*\*\d+\.", md, re.M))
        lede = f"Diez preguntas generales del capítulo {num}. {sub}."
        meta = [
            ("Preguntas", str(q)),
            ("Fuente", f"Clase, {diapos} diapositivas" if fuente == "clase" else "Robbins, 10ª ed."),
            ("Citas", "diapositiva" if fuente == "clase" else "página"),
            ("Capítulo", num),
        ]
        out = render(src, f"{num}. {title}", "Certamen 2 · Repaso general", lede, meta)
        (OUT / f"{base}.html").write_text(out, encoding="utf-8")
        pages.append({"file": f"{base}.html", "n": num, "title": title, "sub": sub, "q": q})
        print(f"{base}.html: {q} preguntas")

    integ = SRC / "99_Integrador.md"
    md = clean(integ.read_text(encoding="utf-8"))
    q = len(re.findall(r"^\*\*\d+\.", md, re.M))
    out = render(
        integ, "Integrador transversal", "Certamen 2 · Repaso general",
        "Treinta preguntas que cruzan los 16 capítulos: el mismo proceso en órganos distintos.",
        [("Preguntas", str(q)), ("Ejes", "6"), ("Capítulos", "16"), ("Fuente", "cruce de los 16 temas")],
    )
    (OUT / "99_Integrador.html").write_text(out, encoding="utf-8")
    pages.append({"file": "99_Integrador.html", "n": "IX", "title": "Integrador transversal", "sub": "Adaptación, inflamación, hemodinamia, neoplasia, inmunidad e infección", "q": q})
    print(f"99_Integrador.html: {q} preguntas")

    (OUT / "index.html").write_text(hub(pages), encoding="utf-8")
    print(f"index.html: {len(pages)} páginas")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
