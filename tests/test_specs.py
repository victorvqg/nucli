"""v0.1.7: la clau `specs` de nucli.json i l'avís de les specs sense tocar (victorvqg/control-horari#465).

Si la branca toca el codi d'un mòdul i no la seva spec, ho diuen `ship plan`, `nucli finish` i els senyals del
«Risc de fusió» del PR. Només és un avís: no demana cap check, no canvia el veredicte i no atura res.
"""
import json
import os

import pytest

from conftest import CONFIG_MINIMA, commit, escriu, nucli
from nucli import config
from nucli.rebut import Canvi, risc_de_fusio
from nucli.ship import specs_sense_tocar
from test_rebut_seccions import segella, wt_de

SPECS = [
    {"patrons": ["web/fitxar/", "db/tests/030_*"], "spec": "docs/spec/02-fitxatge.md"},
    {"patrons": ["web/horaris/**"], "spec": "docs/spec/04-horaris.md"},
]


# ---------- la funció ----------

def test_codi_sense_la_spec_avisa():
    camins = ["web/fitxar/Quiosc.tsx", "db/tests/030_fitxatges.sql", "web/fitxar/Pin.tsx", "docs/guia.md"]
    assert specs_sense_tocar({"specs": SPECS}, camins) == [
        ("docs/spec/02-fitxatge.md", ["db/tests/030_fitxatges.sql", "web/fitxar/Pin.tsx", "web/fitxar/Quiosc.tsx"]),
    ]


def test_codi_amb_la_spec_no_avisa():
    assert specs_sense_tocar({"specs": SPECS}, ["web/fitxar/Quiosc.tsx", "docs/spec/02-fitxatge.md"]) == []


def test_nomes_la_spec_o_res_del_modul_no_avisa():
    assert specs_sense_tocar({"specs": SPECS}, ["docs/spec/02-fitxatge.md"]) == []
    assert specs_sense_tocar({"specs": SPECS}, ["README.md", "db/tests/040_llavor.sql"]) == []


def test_un_fitxer_de_dos_moduls_avisa_de_les_dues_specs_en_ordre():
    specs = SPECS + [{"patrons": ["web/fitxar/Quiosc.tsx"], "spec": "docs/spec/14-infra.md"}]
    assert [s for s, _ in specs_sense_tocar({"specs": specs}, ["web/fitxar/Quiosc.tsx"])] == [
        "docs/spec/02-fitxatge.md", "docs/spec/14-infra.md"]


def test_sense_clau_specs_no_avisa_mai():
    assert specs_sense_tocar({}, ["web/fitxar/Quiosc.tsx"]) == []
    assert specs_sense_tocar({"specs": []}, ["web/fitxar/Quiosc.tsx"]) == []


# ---------- nucli.json ----------

def test_specs_valides():
    assert config.valida(dict(CONFIG_MINIMA, specs=SPECS)) == []
    assert config.valida(dict(CONFIG_MINIMA, specs=[])) == []


@pytest.mark.parametrize("specs, error", [
    ({"patrons": ["a/"]}, "«specs» ha de ser una llista"),
    ([{"spec": "docs/a.md"}], "l'entrada 1 de «specs» ha de tenir «patrons»"),
    ([{"patrons": [], "spec": "docs/a.md"}], "l'entrada 1 de «specs» ha de tenir «patrons»"),
    ([{"patrons": ["a/"]}], "l'entrada 1 de «specs» ha de tenir «spec»"),
    ([{"patrons": ["a/"], "spec": ""}], "l'entrada 1 de «specs» ha de tenir «spec»"),
    ([{"patrons": ["a/"], "spec": "/docs/a.md"}], "l'entrada 1 de «specs» ha de tenir «spec»"),
    ([{"patrons": ["a/"], "spec": "docs/a.md"}, "b"], "l'entrada 2 de «specs» ha de tenir «patrons»"),
])
def test_specs_invalides(specs, error):
    assert any(error in e for e in config.valida(dict(CONFIG_MINIMA, specs=specs)))


# ---------- el senyal del Risc de fusió ----------

def test_risc_amb_specs_diu_les_que_falten():
    canvis = [Canvi("M", "web/fitxar/Quiosc.tsx", None, 1, 1), Canvi("A", "web/horaris/Form.tsx", None, 3, 0),
              Canvi("M", "docs/spec/04-horaris.md", None, 1, 0)]
    text = risc_de_fusio(canvis, {"specs": SPECS}, [])
    assert ("- Specs sense tocar (1): `docs/spec/02-fitxatge.md`, amb codi a `web/fitxar/Quiosc.tsx`. "
            "Avís: si la branca canvia el comportament, actualitza la spec\n- Mida:") in text


def test_risc_amb_specs_tocades_diu_cap():
    text = risc_de_fusio([Canvi("M", "README.md", None, 1, 1)], {"specs": SPECS}, [])
    assert "- Specs sense tocar: cap\n- Mida:" in text


def test_risc_sense_clau_specs_es_el_de_la_v016():
    text = risc_de_fusio([Canvi("M", "web/fitxar/Quiosc.tsx", None, 1, 1)], {}, [])
    assert "Specs" not in text and "- Renomenats: cap\n- Mida:" in text


def test_risc_mira_la_ruta_vella_d_un_renomenat():
    text = risc_de_fusio([Canvi("R", "web/altres/Quiosc.tsx", "web/fitxar/Quiosc.tsx", 0, 0)], {"specs": SPECS}, [])
    assert "- Specs sense tocar (1): `docs/spec/02-fitxatge.md`, amb codi a `web/fitxar/Quiosc.tsx`" in text


# ---------- amb git: ship plan, plan --json i finish ----------

CONFIG = json.loads(json.dumps(CONFIG_MINIMA))
CONFIG["regles"][2]["checks"] = []  # web/**: cap check, perquè el finish no pregunti ni executi res
CONFIG["specs"] = SPECS


@pytest.fixture
def repo(fes_repo):
    return fes_repo(config=CONFIG, fitxers={"web/fitxar/Quiosc.tsx": "1\n", "docs/spec/02-fitxatge.md": "spec\n"})


def test_plan_avisa_i_no_canvia_els_checks(repo):
    cami = wt_de(repo)
    escriu(cami, "web/fitxar/Quiosc.tsx", "2\n")
    commit(cami, "feat(fitxar): canvi")
    r = nucli("ship", "plan", cwd=cami)
    assert r.returncode == 0, r.stderr
    assert ("Specs sense tocar (si la branca canvia el comportament, actualitza la spec):\n"
            "  ⚠ docs/spec/02-fitxatge.md · web/fitxar/Quiosc.tsx\n") in r.stdout
    pla = json.loads(nucli("ship", "plan", "--json", cwd=cami).stdout)
    assert pla["specs_sense_tocar"] == [{"spec": "docs/spec/02-fitxatge.md", "fitxers": ["web/fitxar/Quiosc.tsx"]}]
    assert pla["requerits"] == []  # la clau `specs` no afegeix cap check


def test_plan_amb_la_spec_no_avisa(repo):
    cami = wt_de(repo)
    escriu(cami, "web/fitxar/Quiosc.tsx", "2\n")
    escriu(cami, "docs/spec/02-fitxatge.md", "spec nova\n")
    commit(cami, "feat(fitxar): canvi")
    assert "Specs sense tocar" not in nucli("ship", "plan", cwd=cami).stdout
    assert json.loads(nucli("ship", "plan", "--json", cwd=cami).stdout)["specs_sense_tocar"] == []


@pytest.fixture
def gh_fals(tmp_path, monkeypatch):
    d = tmp_path / "bin-gh"
    d.mkdir()
    cos = tmp_path / "gh-cos.md"
    (d / "gh").write_text(f"""#!/bin/bash
case "$1 $2" in
  "pr list") echo "[]" ;;
  "pr create") cat > "{cos}"; echo "https://github.com/prova/repo/pull/7" ;;
esac
""")
    (d / "gh").chmod(0o755)
    monkeypatch.setenv("PATH", f"{d}:{os.environ['PATH']}")
    return {"cos": cos}


def test_finish_avisa_i_ho_posa_al_pr(repo, gh_fals):
    cami = wt_de(repo, "issue/12-quiosc", "issue")
    escriu(cami, "web/fitxar/Quiosc.tsx", "2\n")
    commit(cami, "feat(fitxar): el quiosc (#12)")
    segella(cami)
    r = nucli("finish", cwd=cami)  # sense terminal: l'avís no pregunta res
    assert r.returncode == 0, r.stdout + r.stderr
    assert "  ⚠ docs/spec/02-fitxatge.md · web/fitxar/Quiosc.tsx\n" in r.stdout
    assert "- Specs sense tocar (1): `docs/spec/02-fitxatge.md`" in gh_fals["cos"].read_text()
