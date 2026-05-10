# WebScraper

Python aplikacija za web scraping, shranjevanje rezultatov v PostgreSQL bazo in prikaz rezultatov v Streamlit dashboardu.

Projekt vsebuje tudi FastAPI API za programski dostop do scraping funkcij in lokalno demo stran za varno testiranje scraperja.

> Projekt uporabljaj samo na spletnih straneh, ki jih imaš v lasti, jih nadzoruješ ali imaš dovoljenje za testiranje.

---

## Tehnologije

- Python 3.11
- Streamlit
- FastAPI
- PostgreSQL
- SQLAlchemy
- Requests
- BeautifulSoup
- Docker Compose
- Ollama integracija za lokalno LLM analizo

---

## Zagon z Dockerjem

Najlažji način zagona je z Docker Compose.

Iz root mape projekta zaženi:

```bash
docker compose up --build
```

Po zagonu bodo dostopne naslednje storitve:

| Storitev | Namen | Naslov |
|---|---|---|
| Streamlit dashboard | glavni uporabniški vmesnik | `http://localhost:8501` |
| FastAPI backend | API strežnik | `http://localhost:8000` |
| PostgreSQL | baza podatkov | `localhost:5432` |
| Demo target | lokalna testna stran | `http://localhost:8001/demo.html` |

Glavno aplikacijo odpri tukaj:

```text
http://localhost:8501
```

---

## Priporočen test

Za varen lokalni test v dashboard vnesi:

```text
http://demo_target:8001/demo.html
```

Ta naslov uporabi znotraj aplikacije, ker `demo_target` deluje kot ime Docker Compose servisa.

Če demo stran odpiraš neposredno v brskalniku na svojem računalniku, uporabi:

```text
http://localhost:8001/demo.html
```

---

## PostgreSQL baza

Privzete nastavitve baze so:

```text
Host: localhost
Port: 5432
Database: webscraper
User: scraper
Password: scraper
```

Aplikacija se znotraj Docker omrežja poveže prek:

```text
postgresql://scraper:scraper@postgres:5432/webscraper
```

Shema baze se ob prvem zagonu ustvari iz datoteke:

```text
database/init.sql
```

Ustvarjene so naslednje tabele:

- `scrape_jobs` — vsak scraping poskus in njegov status
- `scraped_pages` — shranjene strani, URL, naslov, status, hash in HTML
- `scraped_items` — ekstrahirani podatki iz strani

Trenutni scraper išče predvsem:

- e-mail naslove
- uporabniška imena oziroma handle
- časovne vzorce
- vloge oziroma funkcije oseb
- interese, hobije in druge besedilne vzorce

---

## Reset baze

Če želiš izbrisati vse podatke in ponovno ustvariti bazo:

```bash
docker compose down -v
docker compose up --build
```

Pozor: ukaz `docker compose down -v` izbriše PostgreSQL volume in vse shranjene rezultate.

---

## Struktura projekta

```text
webScraper/
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── database/
│   └── init.sql
└── src/
    ├── app.py              Streamlit dashboard
    ├── main.py             FastAPI backend
    ├── scraper.py          scraping in analiza vsebine
    ├── database.py         SQLAlchemy povezava z bazo
    ├── localLLM_Luka.py    Ollama integracija
    ├── demo.html           lokalna demo stran
    ├── demo1.html          dodatna demo stran
    └── storitve.html       dodatna testna HTML stran
```

V repozitoriju sta lahko prisotna tudi `package.json` in `node_modules`, vendar trenutna Docker konfiguracija uporablja Python aplikacijo, ne Node.js aplikacije.

Če Node.js verzije ne potrebuješ več, lahko za čistejši projekt odstraniš:

```text
package.json
package-lock.json
node_modules/
```

---

## Streamlit dashboard

Dashboard je dostopen na:

```text
http://localhost:8501
```

V dashboardu so glavni zavihki:

### 1. Globalni pregled & arhiv

Prikaže globalno statistiko baze, grafe in arhiv preteklih analiz.

### 2. Novo skeniranje

Omogoča vnos URL-ja in zagon nove scraping analize.

Primer za testiranje:

```text
http://demo_target:8001/demo.html
```

### 3. Ročni vnos

Omogoča ročno shranjevanje strani oziroma tarče v bazo.

### 4. Ollama LLM assistant

Omogoča lokalno LLM analizo že shranjenih scraping rezultatov.

---

## API

FastAPI backend teče na:

```text
http://localhost:8000
```

Na voljo so naslednje poti:

```http
GET  /health
GET  /api/jobs
GET  /api/pages
GET  /api/pages/{id}/items
POST /api/scrape
```

Primer scrape requesta:

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url":"http://demo_target:8001/demo.html"}'
```

Če kličeš API iz host računalnika in želiš testirati demo stran, uporabi:

```bash
curl -X POST http://localhost:8000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url":"http://localhost:8001/demo.html"}'
```

Health check:

```bash
curl http://localhost:8000/health
```

---

## Ollama integracija

Projekt vsebuje podporo za lokalni LLM prek Ollame.

Privzete nastavitve so v datoteki:

```text
src/localLLM_Luka.py
```

Privzeti Ollama endpoint:

```text
http://host.docker.internal:11434/api/generate
```

Privzeti model:

```text
mistral-nemo:12b
```

Za uporabo LLM zavihka mora lokalno teči Ollama in model mora biti naložen:

```bash
ollama pull mistral-nemo:12b
```

Nato zaženi Ollamo in uporabi zavihek `Ollama LLM assistant` v dashboardu.

Če želiš uporabiti drug model, spremeni vrednost `MODEL_NAME` v:

```text
src/localLLM_Luka.py
```

---

## Lokalni razvoj brez Dockerja

Docker je priporočena možnost, lahko pa projekt zaženeš tudi lokalno.

Najprej ustvari virtualno okolje:

```bash
python -m venv .venv
source .venv/bin/activate
```

Na Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Namesti dependencyje:

```bash
pip install -r requirements.txt
```

Nastavi povezavo do baze:

```bash
export DATABASE_URL=postgresql://scraper:scraper@localhost:5432/webscraper
```

Na Windows PowerShell:

```powershell
$env:DATABASE_URL="postgresql://scraper:scraper@localhost:5432/webscraper"
```

Zaženi API:

```bash
python src/main.py
```

V drugem terminalu zaženi dashboard:

```bash
streamlit run src/app.py
```

Pri lokalnem zagonu mora PostgreSQL baza že teči in imeti ustvarjeno shemo iz `database/init.sql`.

---

## Pogoste težave

### Dashboard se ne odpre na portu 3000

To je pričakovano. Projekt ne uporablja porta `3000`. Dashboard teče na:

```text
http://localhost:8501
```

API teče na:

```text
http://localhost:8000
```

### `demo_target` ne deluje v brskalniku

`demo_target` je ime Docker servisa in deluje znotraj Docker omrežja.

V brskalniku uporabi:

```text
http://localhost:8001/demo.html
```

V dashboardu oziroma iz aplikacije znotraj Dockerja uporabi:

```text
http://demo_target:8001/demo.html
```

### Baza se ne resetira

Če želiš popoln reset, moraš odstraniti tudi volume:

```bash
docker compose down -v
```

Nato ponovno zaženi projekt:

```bash
docker compose up --build
```

---

## Naslednji koraki za dograditev

- dodaj prijavo uporabnikov in pravice dostopa
- dodaj queue sistem za obdelavo več URL-jev
- dodaj Playwright za strani, ki zahtevajo JavaScript rendering
- dodaj migracije baze namesto samo `init.sql`
- dodaj validacijo dovoljenih domen
- dodaj izvoz rezultatov v CSV ali JSON
- dodaj bolj strukturirane kategorije najdenih podatkov
- dodaj testne primere za scraper in API

---

## Opomba o varni uporabi

Scraper lahko zbira podatke, ki so javno prikazani na spletnih straneh. Pred uporabo vedno preveri, ali imaš dovoljenje za scraping izbrane strani in ali je uporaba skladna s pogoji uporabe ciljne spletne strani.
