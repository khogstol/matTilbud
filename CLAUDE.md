# matTilbud

## Mål
Hver **søndag kveld** får én eller flere personer en e-post med ukens **beste
matvaretilbud** fra butikkene nær Jakobsli (Trondheim), og **hvor** de kan kjøpes.

### Hva er et «godt tilbud»?
1. En vare personen **kjøper ofte** (lært fra gamle kvitteringer) som er på tilbud.
2. En vare som er **nede i pris**, altså lavere enn før eller lavere enn vanlig.
3. En vare med **ekstra god pris** som det lønner seg å kjøpe mye av.

Den fullstendige planen ligger i `PLAN.md`.

## Arbeidsregler for Claude
- **Spør brukeren ved all tvil** (bruk AskUserQuestion). Det gjelder krav, valg av
  tjeneste eller bibliotek, kostnader, personvern og hva som regnes som «godt».
  Ikke gjett.
- **Tenk stort og vis mange muligheter.** Ved hvert designvalg: vis 3–5
  alternativer med fordeler og ulemper, også de ambisiøse. Anbefal ett av dem og
  la brukeren velge.
- **Små steg.** Gjør én ting om gangen, vis resultatet og hør med brukeren før
  neste fase.
- Skriv kode, kommentarer og beskjeder på **norsk**, i samme stil som
  `nettsideHenter.py`.
- Bruk gjerne **Jev** (beslutningsmodell fra TypeSafe AI, lansert sept. 2026) der
  det gir mening: klassifisering, ja/nei-matching og scoring. Bruk Claude eller
  en annen LLM der det trengs fri tekst eller tolking av bilder. Les den
  offisielle Jev-dokumentasjonen før du skriver kode mot API-et, ikke gjett på
  formatet. Sammenlign alltid Jev med en enkel regelbasert løsning.

## Personvern og hemmeligheter
- Kvitteringer, e-postadresser og API-nøkler skal **aldri** i git.
- Hemmeligheter ligger i `.env`. Kvitteringer ligger i `data/kvitteringer/`, som
  står i `.gitignore`.
- **Spør før** persondata, som kvitteringer eller e-postadresser, sendes til en
  ekstern tjeneste (AI-API eller e-posttjeneste).
- **Lagring (bestemt):** prishistorikken ligger i `data/mattilbud.db` (SQLite) på en
  egen `data`-gren i en privat GitHub-repo. Profiler (`config/profiler/<person>.yaml`)
  er bare et sammendrag og kan ligge ukryptert i repoen. Rå kvitteringer blir værende
  på PC-en. E-postadresser og nøkler ligger i GitHub Secrets og lokalt i `.env`.

## Teknisk oversikt
- **Datakilde:** mattilbud.no bygger siden med JavaScript, så tilbudene hentes
  direkte fra Tjek-API-et: `https://squid-api.tjek.com/v2`
  - `/catalogs?r_lat=&r_lng=&r_radius=`: kundeaviser i nærheten (maks 100 per
    side, bruk `offset`)
  - `/offers?catalog_id=`: tilbud i en kundeavis
  - `/catalogs/{id}/pages`: bilder av sidene
  - Butikker kjennes igjen på `dealer_id`. Se tabellen `BUTIKKER` i
    `nettsideHenter.py`.
- **Kundeaviser** gjelder vanligvis fra søndag kl. 23:00 UTC (midnatt natt til
  mandag) til lørdag. Sjekk om neste ukes aviser er publisert allerede søndag
  kveld.
- **Kjøre i dag:** `python nettsideHenter.py [rema kiwi ...]` skriver ut
  tilbudene og lagrer dem i `tilbud.json`.
- **Drift (bestemt):** GitHub Actions (`.github/workflows/ukentlig.yml`), søndag ca.
  18:00 UTC, i tillegg til `workflow_dispatch`. Koden skal også kunne kjøres lokalt med
  `python main.py --dry-run`.

## Fasestatus
- [x] 0. `CLAUDE.md` (denne filen)
- [ ] 1. Grunnmur: git, `.gitignore`, `requirements.txt`, refaktorering til en
      `mattilbud/`-pakke, prishistorikk i SQLite, logikk for å velge neste ukes
      aviser
- [ ] 2. Kvitteringer: hente dem ut av appene (Trumf, Coop, Rema Æ), normalisere
      varene og lage en profil per person
- [ ] 3. Scoring: favoritt, prisfall og toppris, med regler og Jev, og anbefale
      1–2 butikker
- [ ] 4. Varsling: e-post-HTML og utsending, `config/personer.yaml` for flere
      mottakere, ev. andre kanaler
- [ ] 5. Ukentlig kjøring med GitHub Actions (bestemt 16.12.2026)
