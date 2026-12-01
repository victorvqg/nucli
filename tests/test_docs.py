"""Els docs que es repeteixen no s'han de separar.

- El diagrama del README és una còpia del de docs/FLUX.md.
- docs/flux.html repeteix les barreres i els límits del dia de docs/FLUX.md (#19): si se'n corregeix un i l'altre no,
  falla.
"""
import html
import re

from conftest import ARREL_NUCLI

NOMES_AL_PILOT = "Només al pilot."


def llegeix(cami):
    return (ARREL_NUCLI / cami).read_text(encoding="utf-8")


def diagrames(cami):
    return re.findall(r"^```mermaid\n(.*?)^```$", llegeix(cami), re.S | re.M)


def test_el_diagrama_del_readme_es_el_de_flux():
    flux = diagrames("docs/FLUX.md")
    assert len(flux) == 1, "docs/FLUX.md ha de tenir un sol diagrama mermaid"
    assert diagrames("README.md") == flux, "el diagrama del README ha de ser idèntic al de docs/FLUX.md"


# --- FLUX.md i flux.html ---------------------------------------------------------------------------------------------

def seccio_md(titol):
    """El text d'una secció `## titol` de FLUX.md, fins a la secció següent."""
    m = re.search(rf"^## {re.escape(titol)}\n(.*?)(?=^## |\Z)", llegeix("docs/FLUX.md"), re.S | re.M)
    assert m, f"docs/FLUX.md no té la secció «{titol}»"
    return m.group(1)


def seccio_html(id_titol):
    """El text del panell de flux.html que porta aria-labelledby="id_titol"."""
    m = re.search(rf'<section[^>]*aria-labelledby="{id_titol}"[^>]*>(.*?)</section>', llegeix("docs/flux.html"), re.S)
    assert m, f"docs/flux.html no té el panell «{id_titol}»"
    return m.group(1)


def text_pla(fragment):
    return html.unescape(re.sub(r"<[^>]+>", "", fragment)).strip()


def barreres_md():
    return {int(n): text for n, text in re.findall(r"^(\d+)\. (.*)$", seccio_md("Les barreres de l'agent"), re.M)}


def barreres_html():
    files = re.findall(r"<li><span>(\d+)</span><span>(.*?)</span></li>", seccio_html("t-barr"), re.S)
    return {int(n): text_pla(text) for n, text in files}


def limits_md():
    files = re.findall(r"^\| ([^|`]+?) \| `[^`]+`[^|]* \| (\d+) \|$", seccio_md("Els límits del dia"), re.M)
    return {que: int(valor) for que, valor in files}


def limits_html():
    files = re.findall(r"<tr><td>(.*?)</td><td>(\d+)</td></tr>", seccio_html("t-lim"))
    return {text_pla(que): int(valor) for que, valor in files}


def limits_marcador(text):
    m = re.search(r"Al marcador, els tres límits del dia són (\d+), (\d+) i (\d+)", text)
    assert m, "ha de dir els tres límits del dia del marcador"
    return tuple(int(x) for x in m.groups())


def test_flux_i_flux_html_tenen_les_mateixes_vuit_barreres():
    md, web = barreres_md(), barreres_html()
    assert sorted(md) == list(range(1, 9)), "docs/FLUX.md ha de tenir les barreres 1 a 8"
    assert sorted(web) == sorted(md), "docs/flux.html ha de tenir les mateixes barreres que docs/FLUX.md"
    assert "Vuit barreres" in llegeix("docs/FLUX.md") and "Vuit barreres" in llegeix("docs/flux.html")


def test_flux_i_flux_html_marquen_les_mateixes_barreres_com_a_nomes_del_pilot():
    md = {n for n, text in barreres_md().items() if NOMES_AL_PILOT in text}
    web = {n for n, text in barreres_html().items() if NOMES_AL_PILOT in text}
    assert md, "docs/FLUX.md ha de dir quines barreres valen només al pilot"
    assert web == md, f"barreres «només al pilot»: FLUX.md {sorted(md)}, flux.html {sorted(web)}"


def test_flux_i_flux_html_donen_els_mateixos_limits_del_dia():
    md, web = limits_md(), limits_html()
    assert len(md) == 4, f"docs/FLUX.md ha de tenir els quatre límits a la taula, i en té {len(md)}"
    assert web == md, f"els límits del pilot no coincideixen: FLUX.md {md}, flux.html {web}"
    assert limits_marcador(seccio_md("Els límits del dia")) == limits_marcador(text_pla(seccio_html("t-lim")))
