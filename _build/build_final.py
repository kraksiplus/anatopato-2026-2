#!/usr/bin/env python3
"""Genera la seccion de examen final: banco de preguntas por tema.

Lee los Markdown de ../Anatopato/Examen_Final/ y escribe:
    final/index.html              portada con los 29 temas y los anexos
    final/c1_01_*.html ...        un archivo por clase
    final/anexo_*.html            listas, superlativos, genes, morfologia, cifras
    final/simulacro.html          150 preguntas mezcladas
    final/preguntas_reales.html   las preguntas que trajo el usuario
    final/metodo.html             reglas del banco

Uso:
    python3 _build/build_final.py
"""
import html
import re
import subprocess
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "_build"
SRC = ROOT.parent / "Anatopato" / "Examen_Final"
OUT = ROOT / "final"

CSS = (BUILD / "theme.css").read_text(encoding="utf-8")
JS = (BUILD / "theme.js").read_text(encoding="utf-8")

ITEM = re.compile(r"^(\d+)[a-z]?\s*·\s*(.+?)\s*→\s*\*\*(.+?)\*\*\s*(.*)$")
BULLET = re.compile(r"^-\s*(.+?)\s*→\s*\*\*(.+?)\*\*\s*(.*)$")
CITA = re.compile(r"\[(diapo\s+[\d,\s\-y]+|p\.\s*[\d,\s\-y]+|Robbins cap\.\s*\d+)\]")

EXTRA_CSS = """
.wrap-links{display:flex;flex-wrap:wrap;gap:.6rem;margin:1rem 0 0}
.toolbar{display:flex;flex-wrap:wrap;gap:.6rem;align-items:center;margin:0 0 1.2rem;
  padding:.8rem;border:1px solid var(--line);border-radius:12px;background:var(--surface)}
.toolbar input[type=search]{flex:1;min-width:12rem;font:inherit;padding:.5rem .7rem;
  border:1px solid var(--line);border-radius:8px;background:var(--bg);color:var(--ink)}
.toolbar .count{font-size:.85rem;color:var(--muted);font-variant-numeric:tabular-nums}
.bar{height:6px;flex-basis:100%;background:var(--surface-2);border-radius:99px;overflow:hidden}
.bar > span{display:block;height:100%;width:0;background:var(--brand-2);transition:width .2s}
.item{border:1px solid var(--line);border-top:0;background:var(--surface)}
.item:first-of-type{border-top:1px solid var(--line);border-radius:10px 10px 0 0}
.item:last-of-type{border-radius:0 0 10px 10px}
.item summary{display:flex;gap:.7rem;align-items:baseline;padding:.7rem .9rem;cursor:pointer;list-style:none}
.item summary::-webkit-details-marker{display:none}
.item summary:hover{background:var(--surface-2)}
.item[open] summary{border-bottom:1px solid var(--line)}
.num{font-family:var(--font-mono,monospace);font-size:.75rem;color:var(--muted);
  min-width:2em;font-variant-numeric:tabular-nums}
.q{flex:1;font-weight:600}
.item[open] .q{color:var(--brand)}
.chev{width:.5rem;height:.5rem;border-right:2px solid var(--muted);border-bottom:2px solid var(--muted);
  transform:rotate(45deg);transition:transform .15s;margin-left:auto;flex:none}
.item[open] .chev{transform:rotate(-135deg)}
.a{padding:.5rem .9rem .9rem 3.6rem}
.a .ans{margin:0 0 .5rem}
.a .meta{display:flex;flex-wrap:wrap;gap:.35rem;margin:0}
.cite{font-family:var(--font-mono,monospace);font-size:.72rem;padding:.1rem .4rem;
  border:1px solid var(--line);border-radius:99px;color:var(--muted);background:var(--surface-2)}
.tag{font-size:.7rem;padding:.1rem .45rem;border-radius:99px;letter-spacing:.02em}
.tag-libro{background:var(--accent-2);color:var(--accent);border:1px solid currentColor}
.tag-profe{background:var(--brand-3);color:var(--brand);border:1px solid currentColor}
.vacios ul{margin:.4rem 0 0}
.pager{display:flex;flex-wrap:wrap;gap:.6rem;justify-content:space-between;margin:2rem 0 0}
.pager a{flex:1;min-width:14rem;padding:.8rem 1rem;border:1px solid var(--line);border-radius:10px;
  text-decoration:none;color:inherit;background:var(--surface)}
.pager a:hover{border-color:var(--brand)}
.pager span{display:block;font-size:.75rem;color:var(--muted)}
.final-grid{display:grid;grid-template-columns:repeat(auto-fill,minmax(250px,1fr));gap:.8rem}
.final-grid a{display:block;padding:.9rem 1rem;border:1px solid var(--line);border-radius:12px;
  text-decoration:none;color:inherit;background:var(--surface)}
.final-grid a:hover{border-color:var(--brand);transform:translateY(-1px)}
.final-grid .n{font-family:var(--font-mono,monospace);font-size:.75rem;color:var(--muted)}
.final-grid h3{margin:.2rem 0 .35rem;font-size:1rem}
.final-grid p{margin:0;font-size:.85rem;color:var(--muted)}
.final-grid .chip{display:inline-block;margin-top:.5rem;font-size:.72rem;color:var(--muted);
  border:1px solid var(--line);border-radius:99px;padding:.05rem .45rem}
.table-wrap{overflow-x:auto;margin:1rem 0}
table{border-collapse:collapse;width:100%;font-size:.92rem}
th,td{border:1px solid var(--line);padding:.5rem .6rem;text-align:left;vertical-align:top}
th{background:var(--surface-2)}
@media print{.toolbar{display:none}.item{break-inside:avoid}}
"""

APP_JS = """
(function(){
  const items = Array.from(document.querySelectorAll('details.item'));
  if (!items.length) return;
  const total = items.length;
  const count = document.getElementById('count');
  const fill = document.getElementById('barFill');
  const search = document.getElementById('search');
  const sections = Array.from(document.querySelectorAll('main section[data-items]'));

  function abiertos(){ return items.filter(d => d.open).length; }
  function pintar(){
    const n = abiertos();
    if (count) count.textContent = n + ' de ' + total + ' respuestas';
    if (fill) fill.style.width = (100 * n / total) + '%';
  }
  items.forEach(d => d.addEventListener('toggle', pintar));
  pintar();

  document.querySelectorAll('[data-abrir]').forEach(b => b.addEventListener('click', () => {
    items.forEach(d => { if (d.hidden !== true) d.open = b.dataset.abrir === '1'; });
    pintar();
  }));

  if (search) search.addEventListener('input', () => {
    const q = search.value.trim().toLowerCase()
      .normalize('NFD').replace(/[\\u0300-\\u036f]/g, '');
    let visibles = 0;
    items.forEach(d => {
      const txt = d.textContent.toLowerCase().normalize('NFD').replace(/[\\u0300-\\u036f]/g, '');
      const ok = !q || txt.includes(q);
      d.hidden = !ok;
      if (ok) visibles++;
    });
    sections.forEach(s => {
      const hay = Array.from(s.querySelectorAll('details.item')).some(d => !d.hidden);
      s.hidden = !hay && !!q;
    });
    if (count) count.textContent = visibles + ' de ' + total + ' a la vista';
  });
})();
"""


# ---------------------------------------------------------------- utilidades

def esc(text: str) -> str:
    return html.escape(text, quote=False)


def sin_tildes(text: str) -> str:
    text = unicodedata.normalize("NFKD", text)
    return "".join(c for c in text if not unicodedata.combining(c))


def slug(text: str, limite: int = 60) -> str:
    text = re.sub(r"[^a-zA-Z0-9]+", "_", sin_tildes(text)).strip("_").lower()
    return text[:limite] or "seccion"


def limpiar(text: str) -> str:
    return text.replace("\u2014", ", ").replace("\u2013", ", ")


def citas(resto: str) -> tuple[str, list[str], list[str]]:
    """Separa citas y etiquetas del texto que sigue a la respuesta."""
    tags = []
    for marca, clase in (("(libro)", "libro"), ("(profe)", "profe")):
        if marca in resto:
            resto = resto.replace(marca, " ")
            tags.append(clase)
    encontradas = CITA.findall(resto)
    resto = CITA.sub(" ", resto)
    return " ".join(resto.split()), encontradas, tags


def chip_cita(texto: str) -> str:
    texto = re.sub(r"\s+", " ", texto).strip()
    return f'<span class="cite">{esc(texto)}</span>'


def item_html(num: str, pregunta: str, respuesta: str, resto: str, ident: str) -> str:
    sobra, cites, tags = citas(resto)
    meta = "".join(chip_cita(c) for c in cites)
    if tags:
        etiquetas = {"libro": "Robbins", "profe": "énfasis del profe"}
        meta += "".join(
            f'<span class="tag tag-{t}">{etiquetas[t]}</span>' for t in tags)
    if sobra:
        meta += f'<span class="cite">{esc(sobra)}</span>'
    return (
        f'<details class="item" id="{ident}">'
        f'<summary><span class="num">{num}</span><span class="q">{esc(pregunta)}</span>'
        f'<span class="chev" aria-hidden="true"></span></summary>'
        f'<div class="a"><p class="ans">{esc(respuesta)}</p><p class="meta">{meta}</p></div>'
        "</details>"
    )


# ---------------------------------------------------------------- páginas

def pagina(titulo: str, eyebrow: str, h1: str, lede: str, meta: list[tuple[str, str]],
           cuerpo: str, indice: list[tuple[str, str]], extra_head: str = "",
           script_extra: str = "", back: str = "index.html", back_label: str = "Todos los temas") -> str:
    toc = "\n".join(f'<li><a href="#{i}">{esc(t)}</a></li>' for i, t in indice)
    metas = "".join(f"<div><span>{esc(k)}</span><strong>{esc(v)}</strong></div>" for k, v in meta)
    return f"""<!doctype html>
<html lang="es-CL" data-theme="light">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(titulo)}</title>
<meta name="description" content="{esc(lede)}">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 64 64'%3E%3Crect width='64' height='64' rx='14' fill='%237f1d1d'/%3E%3Ctext x='32' y='44' font-family='Georgia,serif' font-size='30' fill='%23f7e4e4' text-anchor='middle'%3EAP%3C/text%3E%3C/svg%3E">
<meta property="og:title" content="{esc(titulo)}">
<meta property="og:description" content="{esc(lede)}">
<meta property="og:type" content="website">
<style>{CSS}{EXTRA_CSS}</style>
</head>
<body>
<a class="skip-link" href="#contenido">Saltar al contenido</a>

<header class="hero">
  <div class="hero-inner">
    <p class="eyebrow">{esc(eyebrow)}</p>
    <h1>{h1}</h1>
    <p class="lede">{lede}</p>
    <div class="meta-grid">{metas}</div>
    <div class="hero-actions">
      <button class="btn primary" id="printBtn" type="button">Imprimir / guardar PDF</button>
      <button class="btn" id="themeBtn" type="button" aria-pressed="false">Modo oscuro</button>
      <a class="btn" href="{back}">{esc(back_label)}</a>
    </div>
  </div>
</header>

<div class="shell">
  <aside class="sidebar" aria-label="Contenido de la página">
    <h2>Contenido</h2>
    <nav><ul class="toc">{toc}</ul></nav>
  </aside>
  <main id="contenido">
{cuerpo}
  </main>
</div>

<footer class="site-footer">
  <p><strong>Anatomía Patológica · Medicina UBB 2026-2.</strong> Material de estudio, no una recomendación clínica.</p>
  <p>Banco construido desde las presentaciones del profesor. Las citas remiten a la diapositiva o a la página de los apuntes.</p>
  <p><a href="../creditos.html">Créditos y fuentes de las figuras</a></p>
</footer>

<script>{JS}{script_extra}{APP_JS}</script>
</body>
</html>
"""


def leer_md(path: Path):
    texto = limpiar(path.read_text(encoding="utf-8"))
    lineas = texto.splitlines()
    titulo = ""
    if lineas and lineas[0].startswith("# "):
        titulo = lineas[0][2:].strip()
        lineas = lineas[1:]
    alcance = ""
    resto = []
    en_cita = False
    for linea in lineas:
        if linea.startswith(">"):
            en_cita = True
            alcance += " " + linea.lstrip("> ").strip()
            continue
        if en_cita and not linea.strip():
            en_cita = False
            continue
        if en_cita:
            continue
        resto.append(linea)
    alcance = re.sub(r"[*`]", "", alcance)
    alcance = re.sub(r"^\s*Alcance:\s*", "", alcance, flags=re.I)
    alcance = re.split(r"Fuera:", alcance)[0]
    return titulo, " ".join(alcance.split()), "\n".join(resto)


def leer_items(path: Path):
    """Devuelve (titulo, alcance, [ (seccion, [items]) ], [vacios])."""
    titulo, alcance, cuerpo = leer_md(path)
    secciones, vacios = [], []
    actual = ("", [])
    en_vacios = False
    for linea in cuerpo.splitlines():
        if linea.startswith("## "):
            if actual[0]:
                secciones.append(actual)
            nombre = linea[3:].strip()
            if nombre.lower().startswith("vac"):
                en_vacios = True
                actual = ("", [])
                continue
            en_vacios = False
            actual = (nombre, [])
            continue
        if en_vacios:
            if linea.startswith("- "):
                vacios.append(linea[2:].strip())
            continue
        m = ITEM.match(linea)
        if m:
            actual[1].append(m.groups())
    if actual[0] or actual[1]:
        secciones.append(actual)
    return titulo, alcance, [(n, its) for n, its in secciones if its], vacios


def page_items(path: Path, cap: str, orden: int, vecinos: list[tuple[str, str]]) -> tuple[str, dict]:
    titulo, alcance, secciones, vacios = leer_items(path)
    total = sum(len(its) for _, its in secciones)
    ident = path.stem.lower()
    cuerpo = [
        '<section class="card">',
        '<div class="toolbar">',
        '<input id="search" type="search" placeholder="Buscar en este tema…" aria-label="Buscar en este tema">',
        '<button class="btn" type="button" data-abrir="1">Mostrar todas</button>',
        '<button class="btn" type="button" data-abrir="0">Ocultar todas</button>',
        '<span class="count" id="count"></span>',
        '<div class="bar"><span id="barFill"></span></div>',
        "</div>",
    ]
    indice = []
    for i, (nombre, items) in enumerate(secciones, 1):
        sid = f"s{i:02d}-{slug(nombre)}"
        indice.append((sid, nombre))
        cuerpo.append(f'<section data-items id="{sid}">')
        cuerpo.append(f'<div class="section-kicker"><span class="n">{i:02d}</span> {esc(nombre)}</div>')
        cuerpo.append(f"<h2>{esc(nombre)}</h2>")
        for num, preg, resp, resto in items:
            cuerpo.append(item_html(num, preg, resp, resto, f"{ident}-{num}"))
        cuerpo.append("</section>")
    cuerpo.append("</section>")

    if vacios:
        indice.append(("vacios", "Vacíos de la clase"))
        cuerpo.append('<section class="card vacios" id="vacios">')
        cuerpo.append('<div class="section-kicker"><span class="n">+</span> Límites</div>')
        cuerpo.append("<h2>Vacíos de la clase</h2><ul>")
        cuerpo.extend(f"<li>{esc(v)}</li>" for v in vacios)
        cuerpo.append("</ul></section>")

    anterior, siguiente = vecinos
    if anterior or siguiente:
        pager = ['<nav class="pager" aria-label="Temas">']
        if anterior:
            pager.append(f'<a href="{anterior[0]}"><span>Anterior</span>{esc(anterior[1])}</a>')
        if siguiente:
            pager.append(f'<a href="{siguiente[0]}"><span>Siguiente</span>{esc(siguiente[1])}</a>')
        pager.append("</nav>")
        cuerpo.append("".join(pager))

    nombres = [n for n, _ in secciones]
    lede = (f"{total} preguntas: " + " · ".join(nombres[:4])
            + ("…" if len(nombres) > 4 else ""))
    html_page = pagina(
        titulo=f"{titulo} · Examen final",
        eyebrow=f"Examen final · {cap}",
        h1=esc(titulo.split("·")[-1].strip()),
        lede=esc(lede),
        meta=[("Preguntas", str(total)), ("Bloque", cap), ("Formato", "pregunta y respuesta")],
        cuerpo="\n".join(cuerpo),
        indice=indice,
    )
    return html_page, {"titulo": titulo, "total": total, "lede": lede, "archivo": path.name}


def page_anexo(path: Path, titulo_pag: str, lede: str) -> tuple[str, dict]:
    texto = limpiar(path.read_text(encoding="utf-8"))
    lineas = texto.splitlines()
    secciones, actual = [], ("", [])
    for linea in lineas:
        if linea.startswith("## "):
            if actual[0]:
                secciones.append(actual)
            actual = (linea[3:].strip(), [])
            continue
        m = BULLET.match(linea)
        if m:
            actual[1].append(m.groups())
    if actual[0]:
        secciones.append(actual)

    cuerpo = ['<section class="card">', '<div class="toolbar">',
              '<input id="search" type="search" placeholder="Buscar…" aria-label="Buscar">',
              '<button class="btn" type="button" data-abrir="1">Mostrar todas</button>',
              '<button class="btn" type="button" data-abrir="0">Ocultar todas</button>',
              '<span class="count" id="count"></span>',
              '<div class="bar"><span id="barFill"></span></div>', "</div>"]
    indice, total, n = [], 0, 0
    for nombre, its in secciones:
        n += 1
        sid = f"s{n:02d}-{slug(nombre)}"
        indice.append((sid, nombre))
        cuerpo.append(f'<section data-items id="{sid}">')
        cuerpo.append(f'<h2>{esc(nombre)}</h2>')
        for preg, resp, resto in its:
            total += 1
            cuerpo.append(item_html(f"{total:02d}", preg, resp, resto, f"a{total}"))
        cuerpo.append("</section>")
    cuerpo.append("</section>")
    html_page = pagina(
        titulo=f"{titulo_pag} · Examen final",
        eyebrow="Examen final · repaso rápido",
        h1=esc(titulo_pag),
        lede=esc(lede),
        meta=[("Preguntas", str(total)), ("Bloques", str(len(secciones)))],
        cuerpo="\n".join(cuerpo),
        indice=indice,
    )
    return html_page, {"titulo": titulo_pag, "total": total, "lede": lede}


def page_simulacro(path: Path) -> tuple[str, dict]:
    texto = limpiar(path.read_text(encoding="utf-8"))
    preguntas, respuestas = [], []
    modo = None
    for linea in texto.splitlines():
        if linea.startswith("## "):
            modo = "p" if "Pregunta" in linea else ("r" if "Respuesta" in linea else None)
            continue
        m = re.match(r"^\s*(\d+)\.\s*(.+)$", linea)
        if not m:
            continue
        if modo == "p":
            preguntas.append(m.group(2).strip())
        elif modo == "r":
            num, cuerpo = m.group(1), m.group(2).strip()
            bold = re.match(r"^\*\*(.+?)\*\*", cuerpo)
            respuestas.append((num, bold.group(1) if bold else cuerpo))
    cuerpo = ['<section class="card">', '<div class="toolbar">',
              '<span class="count" id="count"></span>',
              '<button class="btn" type="button" data-abrir="1">Mostrar todas</button>',
              '<button class="btn" type="button" data-abrir="0">Ocultar todas</button>',
              '<div class="bar"><span id="barFill"></span></div>', "</div>"]
    indice = [("s01-preguntas", "Preguntas")]
    cuerpo.append('<section data-items id="s01-preguntas">')
    cuerpo.append("<h2>Preguntas</h2>")
    for i, preg in enumerate(preguntas):
        resp = respuestas[i][1] if i < len(respuestas) else "sin respuesta"
        cuerpo.append(item_html(f"{i+1:03d}", preg, resp, "", f"sim-{i+1}"))
    cuerpo.append("</section></section>")
    html_page = pagina(
        titulo="Simulacro de 150 · Examen final",
        eyebrow="Examen final · ensayo",
        h1="Simulacro de 150",
        lede="Mezcla al azar de todo el banco. Contesta primero y recién después abre la respuesta.",
        meta=[("Preguntas", str(len(preguntas))), ("Formato", "mezclado")],
        cuerpo="\n".join(cuerpo),
        indice=indice,
    )
    return html_page, {"titulo": "Simulacro de 150", "total": len(preguntas),
                       "lede": "150 preguntas mezcladas de todos los temas."}


def page_markdown(path: Path, titulo_pag: str, eyebrow: str, lede: str) -> tuple[str, dict]:
    texto = limpiar(path.read_text(encoding="utf-8"))
    texto = re.sub(r"^# .*?$", "", texto, count=1, flags=re.M)
    texto = CITA.sub(lambda m: f'<span class="cite">{m.group(1)}</span>', texto)
    proc = subprocess.run(["pandoc", "-f", "gfm", "-t", "html5", "--wrap=none"],
                          input=texto, capture_output=True, text=True, check=True)
    cuerpo_html = proc.stdout
    cuerpo_html = re.sub(r"<table>.*?</table>",
                         lambda m: f'<div class="table-wrap">{m.group(0)}</div>',
                         cuerpo_html, flags=re.S)
    indice = []
    for m in re.finditer(r"<h2[^>]*>(.*?)</h2>", cuerpo_html):
        nombre = re.sub("<[^>]+>", "", m.group(1)).strip()
        indice.append((slug(nombre), nombre))
    cuerpo_html = re.sub(r"<h2[^>]*>(.*?)</h2>",
                         lambda m: f'<h2 id="{slug(re.sub("<[^>]+>", "", m.group(1)))}">{m.group(1)}</h2>',
                         cuerpo_html)
    total = len(re.findall(r"<tr>", cuerpo_html))
    html_page = pagina(
        titulo=f"{titulo_pag} · Examen final",
        eyebrow=eyebrow,
        h1=esc(titulo_pag),
        lede=esc(lede),
        meta=[("Filas", str(max(total - 1, 0)))],
        cuerpo=f'<section class="card">\n{cuerpo_html}\n</section>',
        indice=indice,
    )
    return html_page, {"titulo": titulo_pag, "total": 0, "lede": lede}


# ---------------------------------------------------------------- portada

def tarjeta(href: str, num: str, titulo: str, lede: str, chip: str) -> str:
    return (f'<a href="{href}"><span class="n">{esc(num)}</span>'
            f"<h3>{esc(titulo)}</h3><p>{esc(lede)}</p>"
            f'<span class="chip">{esc(chip)}</span></a>')


def main() -> int:
    if not SRC.exists():
        raise SystemExit(f"no existe {SRC}")
    OUT.mkdir(exist_ok=True)

    temas = []
    for path in sorted(SRC.glob("C[12]_*.md")):
        m = re.match(r"C([12])_(\d{2}[a-z]?)_(.+)\.md$", path.name)
        if not m:
            continue
        cap = f"C{m.group(1)}"
        num = m.group(2)
        temas.append({"path": path, "bloque": cap, "num": num,
                      "slug": f"c{m.group(1)}_{num}_{slug(m.group(3), 40)}"})
    temas.sort(key=lambda t: (t["bloque"], t["num"]))

    generados = {}
    for i, t in enumerate(temas):
        vecinos = ["", ""]
        if i > 0:
            p = temas[i - 1]
            vecinos[0] = (f"{p['slug']}.html", f"{p['num']} · {p['path'].stem.split('_', 2)[-1].replace('_', ' ')}")
        if i < len(temas) - 1:
            s = temas[i + 1]
            vecinos[1] = (f"{s['slug']}.html", f"{s['num']} · {s['path'].stem.split('_', 2)[-1].replace('_', ' ')}")
        html_page, info = page_items(t["path"], f"{t['bloque']} {t['num']}", i, vecinos)
        (OUT / f"{t['slug']}.html").write_text(html_page, encoding="utf-8")
        generados[t["slug"]] = info

    anexos = []
    for archivo, titulo_pag, lede in [
        ("90_Listas_cerradas.md", "Listas cerradas",
         "Todo lo que se responde enumerando, ordenado por clase."),
        ("91_Superlativos.md", "Superlativos",
         "Los \"más frecuente\", \"más común\" y \"más mortal\" de cada categoría."),
        ("92_Genes_cromosomas.md", "Genes y cromosomas",
         "Síndrome o enfermedad y su gen, locus o cromosoma."),
        ("93_Morfologia_micro.md", "Morfología al microscopio",
         "Definiciones y \"cómo se ve\" de cada lesión."),
        ("94_Cifras.md", "Cifras",
         "Porcentajes, dosis, edades y tiempos que aparecen en las respuestas."),
    ]:
        path = SRC / archivo
        if not path.exists():
            continue
        slug_pag = "anexo_" + slug(titulo_pag, 40)
        html_page, info = page_anexo(path, titulo_pag, lede)
        (OUT / f"{slug_pag}.html").write_text(html_page, encoding="utf-8")
        info["slug"] = slug_pag
        anexos.append(info)

    extras = []
    if (SRC / "95_Simulacro_150.md").exists():
        html_page, info = page_simulacro(SRC / "95_Simulacro_150.md")
        (OUT / "simulacro.html").write_text(html_page, encoding="utf-8")
        info["slug"] = "simulacro"
        extras.append(info)

    if (SRC / "02_Preguntas_reales.md").exists():
        html_page, info = page_markdown(
            SRC / "02_Preguntas_reales.md", "Preguntas reales del profesor",
            "Examen final · calibración",
            "Las preguntas que trajo el usuario de certámenes anteriores, resueltas.")
        (OUT / "preguntas_reales.html").write_text(html_page, encoding="utf-8")
        info["slug"] = "preguntas_reales"
        extras.append(info)

    if (SRC / "01_Metodo.md").exists():
        html_page, _ = page_markdown(
            SRC / "01_Metodo.md", "Método del banco",
            "Examen final · cómo se construyó",
            "Reglas, fuentes y criterios con los que se escribió cada pregunta.")
        (OUT / "metodo.html").write_text(html_page, encoding="utf-8")

    total_items = sum(i["total"] for i in generados.values())
    c1 = [t for t in temas if t["bloque"] == "C1"]
    c2 = [t for t in temas if t["bloque"] == "C2"]

    grupos = []
    for nombre, lista, kicker in (
        ("Certamen 1 · patología general", c1, "01"),
        ("Certamen 2 · patología sistémica", c2, "02"),
        ("Repaso rápido", None, "03"),
        ("Cierre", None, "04"),
    ):
        if lista is not None:
            tarjetas = "".join(
                tarjeta(f"{t['slug']}.html", t["num"],
                        t["path"].stem.split("_", 2)[-1].replace("_", " "),
                        generados[t["slug"]]["lede"][:120],
                        f"{generados[t['slug']]['total']} preguntas")
                for t in lista)
            total = sum(generados[t["slug"]]["total"] for t in lista)
        elif nombre.startswith("Repaso"):
            tarjetas = "".join(
                tarjeta(f"{a['slug']}.html", "→", a["titulo"], a["lede"][:120],
                        f"{a['total']} preguntas") for a in anexos)
            total = sum(a["total"] for a in anexos)
        else:
            tarjetas = "".join(
                tarjeta(f"{e['slug']}.html", "→", e["titulo"], e["lede"][:120],
                        "ensayo" if e["slug"] == "simulacro" else "referencia")
                for e in extras)
            tarjetas += tarjeta("metodo.html", "→", "Método", "Cómo se construyó y qué reglas sigue.", "criterios")
            total = sum(e["total"] for e in extras)
        grupos.append(f'<section class="card" id="{slug(nombre)}">'
                      f'<div class="section-kicker"><span class="n">{kicker}</span> {esc(nombre.split(" · ")[0])}</div>'
                      f'<h2>{esc(nombre)}</h2>'
                      f'<p>{total} preguntas.</p>'
                      f'<div class="final-grid">{tarjetas}</div></section>')

    portada = pagina(
        titulo="Examen final · banco de preguntas",
        eyebrow="Examen final · banco de preguntas",
        h1="Examen final",
        lede=(f"{total_items} preguntas de las clases del profesor, una por tarjeta. "
              "Cada respuesta abre con un clic y lleva su cita: la diapositiva o la página del apunte."),
        meta=[("Preguntas", str(total_items)), ("Temas", str(len(temas))),
              ("Anexos", str(len(anexos))), ("Fuente", "Clases del profesor")],
        cuerpo="\n".join(grupos),
        indice=[(slug(n), n.split(" · ")[0]) for n in
                ("Certamen 1 · patología general", "Certamen 2 · patología sistémica",
                 "Repaso rápido", "Cierre")],
        back="../index.html", back_label="Portada del sitio",
    )
    (OUT / "index.html").write_text(portada, encoding="utf-8")

    print(f"{len(temas)} temas, {total_items} preguntas, {len(anexos)} anexos, {len(extras)} extras")
    print(f"salida: {OUT}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
