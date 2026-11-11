# SPDX-FileCopyrightText: 2026 Piantando S.r.l. Societa Benefit and contributors
# SPDX-License-Identifier: EUPL-1.2
"""Builds the Italian authorities dataset from open public sources.

Sources (see sources.yml):
  it-indicepa  IndicePA (AgID): bodies (enti) and organisational units (ou), CC BY 4.0
  it-istat     Istat: list of municipalities with province codes, CC BY 4.0

Outputs in data/it/:
  authorities.json  records valid against schema/authority.schema.json
  enti_pec.csv      table for the civic-evidence engine (enti_pec import)
  report.md         counts and records that need manual review

Usage:
  python pipeline/build_it.py --download   # fetch sources into data/raw/ (git-ignored)
  python pipeline/build_it.py              # build from data/raw/
"""

import argparse
import csv
import datetime as dt
import io
import json
import re
import sys
import unicodedata
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RAW = ROOT / "data" / "raw"
OUT = ROOT / "data" / "it"

IPA_API = "https://indicepa.gov.it/ipa-dati/api/3/action/package_show?id="
ISTAT_URL = "https://www.istat.it/storage/codici-unita-amministrative/Elenco-comuni-italiani.csv"
USER_AGENT = "civic-evidence-authorities-directory/0.1"


def fetch(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=300) as r, open(dest, "wb") as f:
        f.write(r.read())


def ipa_resource_url(package: str, fmt: str) -> str:
    req = urllib.request.Request(IPA_API + package, headers={"User-Agent": USER_AGENT})
    meta = json.load(urllib.request.urlopen(req, timeout=60))["result"]
    if meta.get("license_id") != "CC-BY-4.0":
        sys.exit(f"Unexpected licence for IPA dataset {package}: {meta.get('license_id')}")
    for res in meta["resources"]:
        if res.get("format", "").upper() == fmt:
            return res["url"]
    sys.exit(f"No {fmt} resource in IPA dataset {package}")


def download() -> None:
    RAW.mkdir(parents=True, exist_ok=True)
    fetch(ipa_resource_url("enti", "XLSX"), RAW / "ipa_enti.xlsx")
    fetch(ipa_resource_url("ou", "TXT"), RAW / "ipa_ou.txt")
    fetch(ISTAT_URL, RAW / "istat_comuni.csv")
    (RAW / "retrieved_at.txt").write_text(dt.date.today().isoformat() + "\n")


def norm(text: str) -> str:
    text = unicodedata.normalize("NFKD", text or "").encode("ascii", "ignore").decode()
    return " " + re.sub(r"[^a-z]+", " ", text.lower()).strip() + " "


def load_istat():
    raw = (RAW / "istat_comuni.csv").read_bytes().decode("latin-1")
    rows = list(csv.reader(io.StringIO(raw), delimiter=";"))
    comuni, provinces = {}, {}
    for r in rows[1:]:
        if len(r) < 15 or not r[4]:
            continue
        code, name, region, uts, sigla, cadastral = r[4], r[6], r[10], r[11], r[14], r[19]
        comuni[cadastral] = {"code": code, "name": name, "sigla": sigla, "region": region}
        provinces.setdefault(sigla, {"name": uts, "region": region, "lau": []})["lau"].append(code)
    return comuni, provinces


# Spellings used in unit names that differ from the Istat names
PROVINCE_ALIASES = {
    "MB": ["monza brianza", "monza e della brianza", "monza"],
    "FC": ["forli cesena", "forli"],
    "PU": ["pesaro urbino", "pesaro e urbino", "pesaro"],
    "BT": ["barletta andria trani"],
    "MS": ["massa carrara"],
    "RE": ["reggio emilia", "reggio nell emilia"],
    "RC": ["reggio calabria"],
    "VB": ["verbano cusio ossola"],
    "SU": ["sud sardegna"],
    "AP": ["ascoli piceno"],
    "VV": ["vibo valentia"],
}
AMBIGUOUS = {"reggio"}


def province_matchers(provinces):
    matchers = {}
    for sigla, p in provinces.items():
        names = {norm(p["name"].split("/")[0]).strip()}
        names.update(PROVINCE_ALIASES.get(sigla, []))
        matchers[sigla] = [n for n in names if n and n not in AMBIGUOUS]
    return matchers


def mails(fields):
    """Pairs (address, type) -> (pec list, ordinary list)."""
    pec, other = [], []
    for addr, kind in fields:
        addr = (addr or "").strip()
        if not addr or addr.lower() == "null" or "@" not in addr:
            continue
        (pec if (kind or "").strip().lower() == "pec" else other).append(addr.lower())
    return pec, other


# Ordinary addresses are kept only when they name an office or a function, not a
# person: IndicePA also lists addresses of individual employees (data minimisation).
ROLE_WORDS = [
    "protocollo", "info", "segreteria", "comune", "municipio", "sindaco", "urp", "ufficio",
    "uffici", "anagrafe", "demografici", "tecnico", "ragioneria", "tributi", "polizia", "vigili",
    "ambiente", "ecologia", "lavori", "affari", "servizi", "amministrazione", "segretario", "contatti",
    "posta", "mail", "sportello", "suap", "staff", "direzione", "soprintendenza", "sabap",
]


def is_role_address(addr: str) -> bool:
    local = re.split(r"[._+-]", addr.split("@", 1)[0])
    return any(tok.startswith(w) for tok in local for w in ROLE_WORDS)


def contacts(pec, other):
    order = {w: i for i, w in enumerate(ROLE_WORDS)}
    rank = lambda a: min((order[w] for w in ROLE_WORDS if a.split("@")[0].startswith(w)), default=len(ROLE_WORDS))
    out = [{"channel": "pec", "address": a} for a in dict.fromkeys(pec)]
    out += [{"channel": "email", "address": a} for a in sorted(dict.fromkeys(x for x in other if is_role_address(x)), key=rank)]
    return out


def build_municipalities(comuni, retrieved):
    import openpyxl

    wb = openpyxl.load_workbook(RAW / "ipa_enti.xlsx", read_only=True)
    rows = wb.active.iter_rows(values_only=True)
    head = next(rows)
    records, unmatched, seen = [], [], {}
    for row in rows:
        d = dict(zip(head, row))
        name = (d.get("Denominazione_ente") or "").strip()
        if d.get("Codice_Categoria") != "L6" or not name.lower().startswith("comune di"):
            continue
        cadastral = (d.get("Codice_catastale_comune") or "").strip().upper()
        if cadastral not in comuni:
            unmatched.append(f"{name} (cadastral code {cadastral or 'missing'})")
            continue
        istat = comuni[cadastral]
        ipa_code = (d.get("Codice_IPA") or "").strip()
        if cadastral in seen:
            # Two IndicePA bodies on the same cadastral code: keep the one whose IPA code is c_<code>
            keep_new = ipa_code.lower() == "c_" + cadastral.lower()
            other = seen[cadastral]
            unmatched.append(f"IndicePA {ipa_code} ({name}) and {other['source']['recordId']} share cadastral code {cadastral}; kept "
                             + (ipa_code if keep_new else other['source']['recordId']))
            if not keep_new:
                continue
            records.remove(other)
        pec, other = mails([(d.get(f"Mail{i}"), d.get(f"Tipo_Mail{i}")) for i in range(1, 6)])
        records.append({
            "id": f"IT-indicepa-{d['Codice_IPA']}",
            "country": "IT",
            "name": "Comune di " + istat["name"],
            "role": "municipality",
            "lau": [istat["code"]],
            "contacts": contacts(pec, other),
            "source": {"id": "it-indicepa", "recordId": d["Codice_IPA"], "retrievedAt": retrieved},
            "_province": istat["sigla"],
        })
        seen[cadastral] = records[-1]
    return records, unmatched


# Units whose competence is a single municipality (code from Istat)
CITY_UNITS = {" comune di napoli ": "063049", " speciale archeologia belle arti e paesaggio di roma ": "058091"}


def build_heritage(provinces, retrieved):
    """Soprintendenze Archeologia, belle arti e paesaggio and their provinces."""
    matchers = province_matchers(provinces)
    units = {}
    with open(RAW / "ipa_ou.txt", encoding="utf-8-sig") as f:
        for d in csv.DictReader(f, delimiter="\t"):
            n = norm(d["des_ou"])
            if d["cod_amm"] != "m_bac" or " soprintendenza " not in n:
                continue
            if " archeologia " not in n or " paesaggio " not in n:
                continue
            pec, other = mails([(d.get(f"mail{i}"), d.get(f"tipo_mail{i}")) for i in range(1, 4)])
            units[d["cod_ou"]] = {"name": d["des_ou"].strip(), "norm": n, "pec": pec, "other": other}

    records, review, covered = [], [], {}
    regional = []
    for cod, u in sorted(units.items()):
        text = u["norm"].split(" paesaggio ", 1)[1]
        city = next((c for k, c in CITY_UNITS.items() if k in u["norm"]), None)
        if city:
            u["lau"] = [city]
            u["provinces"] = [next(s for s, p in provinces.items() if city in p["lau"])]
            review.append(f"{u['name']}: competence limited to one municipality ({city})")
            continue
        text_no_regions = text
        for p in provinces.values():
            text_no_regions = text_no_regions.replace(norm(p["region"]).rstrip(), "")
        # Multi-word names (e.g. "reggio calabria", "sud sardegna") on the full text;
        # single words on the text without region names ("venezia" in "friuli venezia giulia").
        found = [s for s, names in matchers.items()
                 if any(f" {x} " in (text if " " in x else text_no_regions) for x in names)]
        if not found:
            regional.append((cod, u, text))
            continue
        for s in found:
            covered.setdefault(s, []).append(cod)
        u["provinces"] = sorted(found)
    for cod, u, text in regional:
        regions = {p["region"] for p in provinces.values() if norm(p["region"]).strip() and norm(p["region"]) in " " + text + " "}
        found = sorted(s for s, p in provinces.items() if p["region"] in regions and s not in covered)
        if not found:
            review.append(f"{u['name']}: territorial competence not recognised (national or special unit), excluded")
            continue
        u["provinces"] = found
        for s in found:
            covered.setdefault(s, []).append(cod)

    for cod, u in sorted(units.items()):
        if "provinces" not in u:
            continue
        city_lau = {c for x in units.values() for c in x.get("lau", [])}
        lau = u.get("lau") or sorted(c for s in u["provinces"] for c in provinces[s]["lau"] if c not in city_lau)
        records.append({
            "id": f"IT-indicepa-ou-{cod}",
            "country": "IT",
            "name": u["name"],
            "role": "heritage",
            "lau": lau,
            "contacts": contacts(u["pec"], u["other"]),
            "source": {"id": "it-indicepa", "recordId": cod, "retrievedAt": retrieved},
            "_provinces": u["provinces"],
        })
    for s, cods in sorted(covered.items()):
        cods = [c for c in cods if "lau" not in units[c]]
        if len(cods) > 1:
            review.append(f"Province {s} assigned to more than one Soprintendenza: {', '.join(sorted(cods))}")
    missing = sorted(set(provinces) - set(covered))
    if missing:
        review.append("Provinces without a state Soprintendenza in IndicePA (regional or provincial competence): " + ", ".join(missing))
    return records, review


def write_outputs(munis, heritage, unmatched, review, retrieved):
    OUT.mkdir(parents=True, exist_ok=True)
    clean = [{k: v for k, v in r.items() if not k.startswith("_")} for r in munis + heritage]
    (OUT / "authorities.json").write_text(json.dumps(clean, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    with open(OUT / "enti_pec.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["nome_ente", "tipo_ente", "provincia", "pec", "email_ordinaria", "source_id"])
        for r in munis:
            pec = next((c["address"] for c in r["contacts"] if c["channel"] == "pec"), "")
            email = next((c["address"] for c in r["contacts"] if c["channel"] == "email"), "")
            w.writerow([r["name"], "comune", r["_province"], pec, email, r["id"]])
        for r in heritage:
            pec = next((c["address"] for c in r["contacts"] if c["channel"] == "pec"), "")
            email = next((c["address"] for c in r["contacts"] if c["channel"] == "email"), "")
            for s in r["_provinces"]:
                w.writerow([r["name"], "sovrintendenza", s, pec, email, r["id"]])

    no_pec = [r["name"] for r in munis + heritage if not any(c["channel"] == "pec" for c in r["contacts"])]
    lines = [
        "# Build report (Italy)", "",
        f"Sources retrieved on {retrieved}: IndicePA (AgID, CC BY 4.0), Istat list of municipalities (CC BY 4.0).", "",
        "| Item | Count |", "|---|---|",
        f"| Municipalities | {len(munis)} |",
        f"| Municipalities with PEC | {sum(1 for r in munis if any(c['channel'] == 'pec' for c in r['contacts']))} |",
        f"| Municipalities with ordinary email | {sum(1 for r in munis if any(c['channel'] == 'email' for c in r['contacts']))} |",
        f"| Soprintendenze (archeologia, belle arti e paesaggio) | {len(heritage)} |",
        f"| Soprintendenze with PEC | {sum(1 for r in heritage if any(c['channel'] == 'pec' for c in r['contacts']))} |",
        f"| IndicePA municipalities not matched or duplicated | {len(unmatched)} |", "",
        "## To review", "",
    ]
    lines += [f"- {x}" for x in review + [f"Istat join: {u}" for u in unmatched] + [f"No PEC: {n}" for n in no_pec]] or ["- none"]
    (OUT / "report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    return len(no_pec)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--download", action="store_true", help="fetch the sources before building")
    args = ap.parse_args()
    if args.download:
        download()
    retrieved = (RAW / "retrieved_at.txt").read_text().strip()
    comuni, provinces = load_istat()
    munis, unmatched = build_municipalities(comuni, retrieved)
    heritage, review = build_heritage(provinces, retrieved)
    no_pec = write_outputs(munis, heritage, unmatched, review, retrieved)
    print(f"municipalities {len(munis)} (no PEC {no_pec}, unmatched {len(unmatched)}); heritage {len(heritage)}; review items {len(review)}")


if __name__ == "__main__":
    main()
