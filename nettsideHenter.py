"""Henter ukens tilbud fra kundeavisene til dagligvarebutikker nær Jakobsli (Trondheim).

mattilbud.no bygger siden med JavaScript, så HTML-en inneholder ingen tilbud.
Dataene kommer fra Tjek-API-et (squid-api.tjek.com), som vi kaller direkte her.

Bruk:
    python nettsideHenter.py            -> alle dagligvarekjeder innen RADIUS fra Jakobsli
    python nettsideHenter.py rema kiwi  -> bare de butikkene du nevner
"""
import json
import sys

import requests

API = "https://squid-api.tjek.com/v2"
HEADERS = {"User-Agent": "Mozilla/5.0"}

# Jakobsli, Trondheim (omtrentlig midtpunkt)
LAT, LNG = 63.4165, 10.4990
RADIUS = 3000  # meter

# Butikknavn -> dealer_id i Tjek-API-et (dagligvare)
BUTIKKER = {
    "rema": "faa0Ym",
    "kiwi": "257bxm",
    "meny": "4333pm",
    "spar": "c062vm",
    "joker": "b3e8Fm",
    "bunnpris": "5b11sm",
    "extra": "80742m",
    "mega": "de79dm",
    "prix": "f5d5lm",
    "obs": "51dawm",
}


def hent(path, **params):
    r = requests.get(f"{API}{path}", params=params, headers=HEADERS, timeout=20)
    r.raise_for_status()
    return r.json()


def hent_kundeaviser_i_naerheten():
    """Alle kundeaviser for butikker innen RADIUS fra Jakobsli."""
    aviser, offset = [], 0
    while True:
        side = hent("/catalogs", r_lat=LAT, r_lng=LNG, r_radius=RADIUS,
                    limit=100, offset=offset)
        aviser.extend(side)
        if len(side) < 100:
            return aviser
        offset += 100


def hent_tilbud(catalog_id):
    tilbud, offset, limit = [], 0, 100
    while True:
        side = hent("/offers", catalog_id=catalog_id, limit=limit, offset=offset)
        tilbud.extend(side)
        if len(side) < limit:
            return tilbud
        offset += limit


def hent_sidebilder(catalog_id):
    return [p["zoom"] for p in hent(f"/catalogs/{catalog_id}/pages")]


def main():
    valgt = [a.lower() for a in sys.argv[1:]] or list(BUTIKKER)
    ukjente = [b for b in valgt if b not in BUTIKKER]
    if ukjente:
        print(f"Ukjent butikk: {', '.join(ukjente)}. Velg blant: {', '.join(BUTIKKER)}")
        return

    navn_for_id = {BUTIKKER[b]: b for b in valgt}
    aviser = [a for a in hent_kundeaviser_i_naerheten() if a["dealer_id"] in navn_for_id]
    if not aviser:
        print("Fant ingen kundeaviser for disse butikkene nær Jakobsli.")
        return

    resultat = []
    for avis in aviser:
        print(f"\n=== {avis['branding']['name']} – {avis['label'] or 'Kundeavis'} "
              f"({avis['run_from'][:10]} til {avis['run_till'][:10]}), "
              f"{avis['page_count']} sider ===")

        tilbud = hent_tilbud(avis["id"])
        for t in sorted(tilbud, key=lambda t: t.get("catalog_page") or 0):
            pris = t["pricing"]["price"]
            før = t["pricing"].get("pre_price")
            før_tekst = f" (før {før:.2f})" if før else ""
            beskrivelse = (t.get("description") or "").replace("\n", " ")
            print(f"s.{t.get('catalog_page') or '?':>2}  {t['heading']:<35} "
                  f"{pris:>7.2f} kr{før_tekst}  {beskrivelse}")
        print(f"Totalt {len(tilbud)} tilbud.")

        resultat.append({
            "butikk": avis["branding"]["name"],
            "kundeavis": {k: avis[k] for k in ("id", "label", "run_from", "run_till", "page_count")},
            "sidebilder": hent_sidebilder(avis["id"]),
            "tilbud": [
                {
                    "navn": t["heading"],
                    "beskrivelse": t.get("description"),
                    "pris": t["pricing"]["price"],
                    "førpris": t["pricing"].get("pre_price"),
                    "side": t.get("catalog_page"),
                    "bilde": t["images"].get("zoom"),
                }
                for t in tilbud
            ],
        })

    with open("tilbud.json", "w", encoding="utf-8") as f:
        json.dump(resultat, f, ensure_ascii=False, indent=2)
    print(f"\nLagret {sum(len(r['tilbud']) for r in resultat)} tilbud "
          f"fra {len(resultat)} butikker til tilbud.json")


if __name__ == "__main__":
    main()
