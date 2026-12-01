"""Els docs que es repeteixen no s'han de separar.

- El diagrama del README és una còpia del de docs/FLUX.md.
- docs/flux.html repeteix les barreres i els límits del dia de docs/FLUX.md (#19): si se'n corregeix un i l'altre no,
  falla.
- Tots dos diuen que són els del pilot i que cada repo documenta els seus, sense el detall de cap altre repo (#22):
  aquest repo és públic.
"""
import html
import re

from conftest import ARREL_NUCLI

# Els altres repos que fan servir el flux: el que hi val es documenta allà, no en aquest repo públic (#22).
ALTRES_REPOS = ("marcador",)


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


def test_flux_i_flux_html_tenen_les_mateixes_vuit_barreres():
    md, web = barreres_md(), barreres_html()
    assert sorted(md) == list(range(1, 9)), "docs/FLUX.md ha de tenir les barreres 1 a 8"
    assert sorted(web) == sorted(md), "docs/flux.html ha de tenir les mateixes barreres que docs/FLUX.md"
    assert "Vuit barreres" in llegeix("docs/FLUX.md") and "Vuit barreres" in llegeix("docs/flux.html")


def test_flux_i_flux_html_donen_els_mateixos_limits_del_dia():
    md, web = limits_md(), limits_html()
    assert len(md) == 4, f"docs/FLUX.md ha de tenir els quatre límits a la taula, i en té {len(md)}"
    assert web == md, f"els límits del pilot no coincideixen: FLUX.md {md}, flux.html {web}"


def test_les_barreres_i_els_limits_diuen_que_son_els_del_pilot_i_que_cada_repo_documenta_els_seus():
    seccions = {
        "FLUX.md, barreres": seccio_md("Les barreres de l'agent"),
        "FLUX.md, límits": seccio_md("Els límits del dia"),
        "flux.html, barreres": text_pla(seccio_html("t-barr")),
        "flux.html, límits": text_pla(seccio_html("t-lim")),
    }
    for on, text in seccions.items():
        assert "pilot" in text, f"{on}: ha de dir que són els del pilot"
        assert "documenta" in text and "propi repo" in text, f"{on}: ha de dir que cada repo documenta els seus"


def test_flux_i_flux_html_no_detallen_cap_altre_repo():
    for cami in ("docs/FLUX.md", "docs/flux.html"):
        text = llegeix(cami).lower()
        for repo in ALTRES_REPOS:
            assert repo not in text, f"{cami} parla del {repo}: el que hi val es documenta al seu repo, no aquí"
