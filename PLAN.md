# Plan: matTilbud – ukentlig tilbudsvarsel på e-post

## Kontekst
I dag henter `nettsideHenter.py` alle tilbud fra kundeavisene innen 3 km fra Jakobsli
via Tjek-API-et og lagrer dem i `tilbud.json` (uke 48: 634 tilbud fra 7 butikker).
Det finnes ingen plan, README, CLAUDE.md eller git.

**Mål:** Hver **søndag kveld** skal én eller flere personer få en e-post med ukens
**beste tilbud** og **hvor** de kan kjøpes.

**Et godt tilbud er** (brukerens definisjon):
1. en vare jeg **kjøper ofte** (lært fra gamle kvitteringer), som er på tilbud, eller
2. en vare som er **nede i pris** (lavere enn før, eller lavere enn vanlig), eller
3. en vare med **ekstra god pris** som er verdt å kjøpe mye av.

Brukeren har **digitale kvitteringer i appene** (Trumf, Coop, Rema Æ) og vil prøve
**Jev** (beslutningsmodell fra TypeSafe AI, lansert sept. 2026, svarer med
ja/nei, valg og score i stedet for tekst) der det gir mening.

---

## Steg 0 – Opprett `CLAUDE.md` (første leveranse)
Fil: `C:\Users\khogs\Prosjekter\matTilbud\CLAUDE.md`. Innhold (på norsk):

- **Prosjektmål**: målet og de tre kriteriene for «godt tilbud» fra over.
- **Arbeidsregler for Claude**:
  - **Spør brukeren (AskUserQuestion) ved all tvil** om krav, valg av tjeneste,
    kostnader, personvern og hva som er «godt». Ikke gjett.
  - **Tenk stort**: ved hvert designvalg, vis 3–5 alternativer med fordeler og
    ulemper, også ambisiøse idéer. Anbefal ett av dem og la brukeren velge.
  - Skriv kode og kommentarer på norsk, slik som i `nettsideHenter.py`.
  - Hold steg små, og vis brukeren resultatet etter hvert steg.
- **Personvern og hemmeligheter**: kvitteringer, e-postadresser og API-nøkler skal
  aldri i git. Bruk `.env` og legg `data/kvitteringer/` i `.gitignore`. Spør før
  data sendes til en ekstern tjeneste (AI-API eller e-posttjeneste).
- **Teknisk oversikt**: Tjek-API (`squid-api.tjek.com/v2`), endepunkter
  (`/catalogs`, `/offers`, `/catalogs/{id}/pages`), `dealer_id`-tabellen og
  hvordan skriptet kjøres.
- **Fasestatus**: en sjekkliste over fasene under, som oppdateres underveis.

---

## Arkitektur (målbilde)
```
[Søndag kveld, planlagt kjøring]
  1. hent      -> nye kundeaviser (gyldige fra mandag) via Tjek  (gjenbruk nettsideHenter.py)
  2. lagre     -> SQLite-prishistorikk (alle uker)
  3. profil    -> hva hver person kjøper ofte (fra kvitteringer)
  4. vurder    -> score hvert tilbud: favoritt? prisfall? toppris?   (regler + Jev)
  5. rapport   -> topp-N per person, gruppert per butikk
  6. varsle    -> e-post (og ev. andre kanaler) til alle mottakere
```

Foreslått filstruktur, som en refaktorering av dagens skript:
- `mattilbud/hent.py`: funksjonene `hent`, `hent_kundeaviser_i_naerheten`,
  `hent_tilbud` og `hent_sidebilder` flyttes uendret fra `nettsideHenter.py`
- `mattilbud/db.py`: SQLite (`data/mattilbud.db`) med tabellene `uke_tilbud`,
  `vare` (normalisert navn og kategori), `kjop` (kvitteringslinjer) og `person`
- `mattilbud/kvitteringer.py`: import og tolking av kvitteringer
- `mattilbud/vurder.py`: scoring
- `mattilbud/rapport.py` og `mattilbud/varsle.py`: e-post-HTML og utsending
- `config/personer.yaml`: mottakere og innstillinger per person
- `main.py`: kjører hele kjeden og har et `--dry-run`-flagg som lagrer e-posten
  som HTML lokalt i stedet for å sende den

---

## Lagring og drift (bestemt 16.12.2026)
**Drift:** GitHub Actions i en **privat** GitHub-repo.
- `.github/workflows/ukentlig.yml` har `schedule` (søndag ca. 18:00 UTC, altså 19:00
  norsk vintertid) og `workflow_dispatch` for manuelle testkjøringer.
- Stegene er: sjekk ut → `pip install -r requirements.txt` → `python main.py` → commit
  databasen.
- Cron kan starte opptil ca. 30 min for sent. GitHub pauser planlagte jobber etter
  60 dager uten aktivitet, men den ukentlige commiten holder repoen aktiv.
- Koden skal kjøre likt lokalt (`python main.py --dry-run`), så vi kan bytte til PC
  eller Raspberry Pi senere uten endringer.

**Lagring:** Alt lagres ukryptert, men ingenting sensitivt kommer i kodehistorikken.

| Data | Hvor |
|---|---|
| Prishistorikk `data/mattilbud.db` (SQLite) | Egen **`data`-gren** i den private repoen |
| Rå kvitteringer `data/kvitteringer/` | **Bare på PC-en** (står i `.gitignore`) |
| Profiler `config/profiler/<person>.yaml` | Ukryptert YAML i den private repoen (bare et sammendrag, ikke kvitteringer) |
| E-postadresser og nøkler (SMTP, Jev) | **GitHub Secrets**, lokalt i `.env`. `personer.yaml` bruker bare navn. |

Bilder lagres ikke. Vi tar vare på bildelenkene fra Tjek, som virker så lenge avisen
gjelder.

Før vi bygger mer, må vi sjekke at Tjek-API-et svarer fra GitHub sine maskiner. Det
gjøres i fase 1 med en `workflow_dispatch`-kjøring som bare henter tilbud.

---

## Fase 1 – Grunnmur
- `git init`, privat GitHub-repo, `.gitignore` (`.env`, `data/kvitteringer/`, `*.db`),
  `requirements.txt` (`requests`, `python-dotenv`, `pyyaml`).
- En minimal workflow med bare `workflow_dispatch`, som tester om Tjek-API-et kan nås
  fra GitHub Actions.
- Refaktorer `nettsideHenter.py` til `mattilbud/hent.py` uten å endre hvordan den virker.
- **Lagre hver uke i SQLite** for å bygge prishistorikk fra dag én. Det trengs for
  å se «nede i pris».
- **Søndagslogikk**: velg kundeaviser der `run_from` er i kommende uke. Uke 48
  hadde `run_from` = søndag kl. 23:00 UTC. Sjekk om neste ukes aviser faktisk er
  publisert søndag kveld. Hvis ikke, må varselet flyttes til mandag morgen
  (spør brukeren).
- Slett `side.html`, som ikke trengs lenger.

## Fase 2 – Lære hva du handler (kvitteringer)
Alternativer for å få kvitteringene ut av appene (undersøkes, og brukeren velger):
1. **GDPR-innsyn**: be Trumf, Coop og Rema om en dataeksport. Det gir ofte hele
   kjøpshistorikken som fil. Mest komplett, men tar dager eller uker.
2. **Skjermbilder eller PDF fra appen**: tolkes av Claude (bildeforståelse) til
   strukturerte linjer (vare, pris, antall, dato, butikk).
3. **E-postkvitteringer**: hvis appen kan sende kvitteringer på e-post, kan de
   leses automatisk via Gmail.
4. **Manuell favorittliste** i `personer.yaml` som start og reserve.
5. *Stort:* en enkel opplastingsside der hver person laster opp egne kvitteringer.

**Normalisering** gjør om «TINE LETTMELK 1L» og «Lettmelk 1 liter Q» til samme vare
og kategori. Dette er en god første oppgave for Jev:
- Jev **klassifiserer** hver kvitteringslinje og hvert tilbud i en fast
  kategoriliste (meieri/melk, kjøtt/kylling ...).
- Jev svarer **ja/nei med sannsynlighet** på «er tilbud X samme vare som kjøp Y?».
- Claude brukes bare der det trengs fri tekst eller tolking av bilder.

Resultat: en **profil per person** med varer, kjøpsfrekvens og vanlig pris.

## Fase 3 – Vurdere tilbud (scoring)
Hvert tilbud får en samlet score fra regler og Jev:
- **Favoritt**: matcher en vare personen kjøper ofte. Vekt etter frekvens.
- **Prisfall**: `førpris` fra API-et, i tillegg til egen historikk. Sammenlign
  laveste pris de siste N ukene med kvitteringsprisen.
- **Toppris / «hamstre»**: pris per kg eller liter i laveste persentil i
  historikken eller på tvers av kjedene denne uka. Holdbare varer vektes opp.
- **Jev som dommer**: «Er dette et godt kjøp for denne personen?» → score med
  sannsynlighet, basert på profil og prisdata. Sammenlign med en ren regelmodell
  for å se om Jev faktisk gir bedre resultat.
- Gi maks 1–2 butikker som anbefaling («handle alt på KIWI og REMA»), så man
  slipper å kjøre rundt.

Jev-tilgang: API-et direkte fra TypeSafe eller via OpenRouter/AIMLAPI.
Versjonen (1.13/1.14) og API-formatet må sjekkes i offisiell dokumentasjon før vi
koder. Nøkkelen legges i `.env`.

## Fase 4 – E-post og varsling
- **E-post** (alternativer): Gmail SMTP med app-passord (enkelt og gratis),
  Resend eller Brevo (penere og pålitelig levering), eller Gmail-tilkoblingen.
- **Innhold**: topp 10 per person, gruppert per butikk, med bilde, pris, førpris,
  rabatt i %, hvorfor varen er valgt («du kjøper denne hver uke») og lenke til
  kundeavisen.
- **Flere personer**: `config/personer.yaml` med navn, e-post, egen profil og
  innstillinger (butikker, radius, antall tips og hvilke kategorier som ikke
  skal med).
- **Andre kanaler** (valgfritt): ntfy eller Telegram for push på mobil, en
  delt handleliste, eller en kalenderhendelse søndag.

## Fase 5 – Ukentlig kjøring
**Valgt: GitHub Actions cron** (se «Lagring og drift»).
- Legg til `schedule` i `ukentlig.yml`, og commit `data/mattilbud.db` til `data`-grenen.
- Secrets: `EPOST_<NAVN>`, `SMTP_*` og `JEV_API_KEY`.
- Reserve hvis Actions ikke fungerer: Oppgaveplanlegger, Raspberry Pi eller VPS. Koden
  er den samme.

## Store idéer for senere
- Ukemeny og oppskrifter laget fra ukens tilbud og det personen liker.
- Prisgraf per favorittvare, og varsel når en vare er «laveste pris på 3 måneder».
- Svar på e-posten («legg til kaffe») for å oppdatere profilen.
- Spareberegning: «denne uka sparer du ca. X kr».
- Utvide radius eller legge til flere steder per person.
- **AWS som læringsprosjekt** (brukeren vil lære AWS, men tar det senere). Rekkefølgen
  er:
  1. SQLite-filen i S3 i stedet for `data`-grenen (med OIDC fra GitHub, uten lagrede
     nøkler)
  2. E-post med SES
  3. Kjøringen flyttes til Lambda + EventBridge Scheduler, deployet med SAM fra GitHub
  4. Bedrock til kvitteringer og en webside (API Gateway, Lambda og Cognito)

  Brukeren har godkjent at e-postadresser og profiler kan ligge i AWS, i EU-region
  `eu-north-1` (Stockholm). Sett opp budsjettalarm først.

---

## Verifisering
- Fase 1: `python main.py --dry-run` henter data og fyller SQLite. Sjekk antall
  tilbud per butikk mot dagens `tilbud.json`.
- Fase 2: importer noen ekte kvitteringer og se over profilen (topp 20 varer) sammen.
- Fase 3: kjør scoringen på uke 48 og 49, og vurder topplisten manuelt sammen
  med brukeren.
- Fase 4: `--dry-run` lagrer e-posten som HTML og åpner den. Send deretter en
  testmail til brukeren alene.
- Fase 5: kjør jobben manuelt én gang (`workflow_dispatch`) og deretter én ekte
  søndag.

## Åpne spørsmål (stilles underveis)
- Hvilken kvitteringskilde er realistisk å bruke (svaret fra GDPR, eller hva
  appen kan eksportere)?
- E-posttjeneste (fase 4). Kjøreplattformen er bestemt: GitHub Actions.
- Hvem andre skal få e-post, og skal de ha egne profiler eller dele én?
- Budsjett for AI-kall (Jev og Claude) per uke.
