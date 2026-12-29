"""Publica no site os artigos cuja data e hora ja chegaram. Uso: publicar.py <pasta-agendados> <pasta-site>"""
import re, sys, json, html, pathlib, datetime, os
ag, site = map(pathlib.Path, sys.argv[1:3])
agora = datetime.datetime.fromisoformat(os.environ.get("AGORA") or datetime.datetime.now(datetime.timezone.utc).isoformat())
PAT = re.compile(r'<a class="capa" href="(?:artigos/)?([^/"]+)/index\.html".*?</a>', re.S)
novos = []
for a in json.loads((ag / "manifest.json").read_text()):
    destino = site / "artigos" / a["slug"] / "index.html"
    if datetime.datetime.fromisoformat(a["quando"]) <= agora and not destino.exists():
        destino.parent.mkdir(parents=True)
        destino.write_text((ag / "paginas" / (a["slug"] + ".html")).read_text())
        novos.append(a)
if not novos:
    sys.exit(0)

def capa(a, prefixo=""):
    return (f'<a class="capa" href="{prefixo}{a["slug"]}/index.html" style="--cor-pilar: {a["cor"]}">\n'
            f'  <span class="capa-pilar">{a["pilar"]}</span>\n'
            f'  <span class="capa-titulo">{html.escape(a["titulo"], quote=False)}</span>\n'
            f'  <span class="capa-assinatura">Norma Cristina · OAB/RJ 237.979</span>\n</a>')

def data(slug):
    return re.search(r'<time datetime="([\d-]+)"', (site / "artigos" / slug / "index.html").read_text()).group(1)

indice, inicio = site / "artigos/index.html", site / "index.html"
# reativa, nos artigos ja publicados, os links "Veja tambem" que aguardavam os artigos de hoje
for a in novos:
    link = f'<a href="../{a["slug"]}/index.html">{html.escape(a["titulo"], quote=False)}</a> · '
    for p in site.glob("artigos/*/index.html"):
        t = p.read_text()
        if f'<!--agendado:{a["slug"]}-->' in t:
            p.write_text(t.replace(f'<!--agendado:{a["slug"]}-->', link))

cartoes = {m.group(1): m.group(0) for m in PAT.finditer(indice.read_text())}
cartoes.update({a["slug"]: capa(a) for a in novos})
ordem = sorted(cartoes, key=data, reverse=True)

def preencher(pagina, lista):
    texto = pagina.read_text()
    achados = list(PAT.finditer(texto))
    pagina.write_text(texto[:achados[0].start()] + "\n\n\n".join(lista) + texto[achados[-1].end():])

n = len(PAT.findall(inicio.read_text()))
preencher(indice, [cartoes[s] for s in ordem])
preencher(inicio, [cartoes[s].replace('href="', 'href="artigos/', 1) for s in ordem[:n]])
for a in novos:
    if a["area"]:
        p = site / "areas" / a["area"] / "index.html"
        t = p.read_text()
        item = f'<li><a href="../../artigos/{a["slug"]}/index.html">{html.escape(a["titulo"], quote=False)}</a></li>'
        t, k = re.subn(r'(<ul class="topicos">(?:(?!</ul>).)*<a href="\.\./\.\./artigos/(?:(?!</ul>).)*)(</ul>)', lambda m: m.group(1) + item + m.group(2), t, count=1, flags=re.S)
        assert k == 1, p
        p.write_text(t)
print("publicados:", ", ".join(a["slug"] for a in novos))
