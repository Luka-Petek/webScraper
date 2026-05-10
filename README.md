# WebScraper

Osnovna Node.js aplikacija za web scraping, PostgreSQL bazo in preprost dashboard.

## Zagon

```bash
docker compose up --build
```

Aplikacija bo dostopna na:

```text
http://localhost:3000
```

PostgreSQL bo dostopen lokalno na:

```text
Host: localhost
Port: 5432
Database: webscraper
User: scraper
Password: scraper
```

## Struktura

```text
src/server.js        Express API in dashboard server
src/scraper.js       Osnovna scraping logika z axios + cheerio
src/db.js            PostgreSQL povezava
database/init.sql    Osnovne tabele
docker-compose.yml   App + PostgreSQL
Dockerfile           Node.js Docker image
public/              Preprost dashboard
```

## Baza

Osnovne tabele:

- `scrape_jobs` — vsak scrape poskus in njegov status
- `scraped_pages` — shranjena stran, naslov, opis, status, HTML hash
- `scraped_items` — osnovni ekstrahirani podatki, trenutno headingi in linki

`database/init.sql` se izvede ob prvem ustvarjanju PostgreSQL volume-a. Če želiš bazo resetirati:

```bash
docker compose down -v
docker compose up --build
```

## API

```http
GET /health
GET /api/jobs
GET /api/pages
GET /api/pages/:id/items
POST /api/scrape
```

Primer scrape requesta:

```bash
curl -X POST http://localhost:3000/api/scrape \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
```

## Naslednji koraki za dograditev

- dodaj login/uporabnike
- dodaj pravo queue logiko za več URL-jev
- dodaj Playwright za strani, ki potrebujejo JavaScript rendering
- dodaj migracije namesto samo `init.sql`
- dodaj ločene tipe itemov glede na ciljne strani


