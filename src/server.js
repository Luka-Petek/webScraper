import 'dotenv/config';
import express from 'express';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { checkDatabase, closeDatabase, query } from './db.js';
import { scrapeUrl } from './scraper.js';

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

const app = express();
const port = Number(process.env.PORT || 3000);

app.use(express.json({ limit: '1mb' }));
app.use(express.static(path.join(__dirname, '..', 'public')));

app.get('/health', async (_request, response) => {
  try {
    const database = await checkDatabase();
    response.json({ status: 'ok', database });
  } catch (error) {
    response.status(500).json({ status: 'error', message: error.message });
  }
});

app.get('/api/jobs', async (_request, response) => {
  const result = await query(
    `SELECT id, url, status, started_at, finished_at, error, created_at, updated_at
     FROM scrape_jobs
     ORDER BY created_at DESC
     LIMIT 50`,
  );

  response.json(result.rows);
});

app.get('/api/pages', async (_request, response) => {
  const result = await query(
    `SELECT
       p.id,
       p.job_id,
       p.url,
       p.final_url,
       p.http_status,
       p.title,
       p.description,
       p.content_hash,
       p.scraped_at,
       j.status AS job_status,
       COUNT(i.id)::int AS item_count
     FROM scraped_pages p
     LEFT JOIN scrape_jobs j ON j.id = p.job_id
     LEFT JOIN scraped_items i ON i.page_id = p.id
     GROUP BY p.id, j.status
     ORDER BY p.scraped_at DESC
     LIMIT 50`,
  );

  response.json(result.rows);
});

app.get('/api/pages/:id/items', async (request, response) => {
  const pageId = Number(request.params.id);

  if (!Number.isInteger(pageId)) {
    return response.status(400).json({ message: 'Neveljaven page id.' });
  }

  const result = await query(
    `SELECT id, item_type, selector, text, href, created_at
     FROM scraped_items
     WHERE page_id = $1
     ORDER BY id ASC`,
    [pageId],
  );

  return response.json(result.rows);
});

app.post('/api/scrape', async (request, response) => {
  const { url } = request.body;

  if (!url) {
    return response.status(400).json({ message: 'Manjka polje url.' });
  }

  try {
    const result = await scrapeUrl(url);
    return response.status(201).json(result);
  } catch (error) {
    return response.status(400).json({ message: error.message });
  }
});

const server = app.listen(port, () => {
  console.log(`WebScraper app teče na http://localhost:${port}`);
});

async function shutdown() {
  console.log('Ustavljam aplikacijo ...');
  server.close(async () => {
    await closeDatabase();
    process.exit(0);
  });
}

process.on('SIGINT', shutdown);
process.on('SIGTERM', shutdown);
