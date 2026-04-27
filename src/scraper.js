import axios from 'axios';
import * as cheerio from 'cheerio';
import crypto from 'node:crypto';
import { query } from './db.js';

function normalizeUrl(input) {
  const url = new URL(input);

  if (!['http:', 'https:'].includes(url.protocol)) {
    throw new Error('URL mora uporabljati http ali https.');
  }

  return url.toString();
}

function cleanText(value = '') {
  return value.replace(/\s+/g, ' ').trim();
}

async function createJob(url) {
  const result = await query(
    `INSERT INTO scrape_jobs (url, status)
     VALUES ($1, 'queued')
     RETURNING *`,
    [url],
  );

  return result.rows[0];
}

async function markJobRunning(jobId) {
  await query(
    `UPDATE scrape_jobs
     SET status = 'running', started_at = now(), error = NULL
     WHERE id = $1`,
    [jobId],
  );
}

async function markJobSuccess(jobId) {
  await query(
    `UPDATE scrape_jobs
     SET status = 'success', finished_at = now()
     WHERE id = $1`,
    [jobId],
  );
}

async function markJobFailed(jobId, error) {
  await query(
    `UPDATE scrape_jobs
     SET status = 'failed', finished_at = now(), error = $2
     WHERE id = $1`,
    [jobId, error.message],
  );
}

function extractItems($) {
  const items = [];

  $('h1, h2, h3').slice(0, 50).each((_, element) => {
    const tag = element.tagName?.toLowerCase() || 'heading';
    const text = cleanText($(element).text());

    if (text) {
      items.push({
        item_type: 'heading',
        selector: tag,
        text,
        href: null,
      });
    }
  });

  $('a[href]').slice(0, 100).each((_, element) => {
    const text = cleanText($(element).text());
    const href = $(element).attr('href');

    if (href) {
      items.push({
        item_type: 'link',
        selector: 'a[href]',
        text,
        href,
      });
    }
  });

  return items;
}

export async function scrapeUrl(inputUrl) {
  const url = normalizeUrl(inputUrl);
  const job = await createJob(url);

  try {
    await markJobRunning(job.id);

    const response = await axios.get(url, {
      timeout: 20_000,
      maxRedirects: 5,
      responseType: 'text',
      headers: {
        'User-Agent': 'webscraper-basic/0.1 (+https://localhost)',
        Accept: 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
      },
      validateStatus: (status) => status >= 200 && status < 500,
    });

    const html = String(response.data || '');
    const $ = cheerio.load(html);
    const title = cleanText($('title').first().text());
    const description = cleanText($('meta[name="description"]').attr('content') || '');
    const contentHash = crypto.createHash('sha256').update(html).digest('hex');
    const finalUrl = response.request?.res?.responseUrl || url;

    const pageResult = await query(
      `INSERT INTO scraped_pages
        (job_id, url, final_url, http_status, title, description, content_hash, raw_html)
       VALUES ($1, $2, $3, $4, $5, $6, $7, $8)
       RETURNING *`,
      [job.id, url, finalUrl, response.status, title, description, contentHash, html],
    );

    const page = pageResult.rows[0];
    const items = extractItems($);

    for (const item of items) {
      await query(
        `INSERT INTO scraped_items (page_id, item_type, selector, text, href)
         VALUES ($1, $2, $3, $4, $5)`,
        [page.id, item.item_type, item.selector, item.text, item.href],
      );
    }

    await markJobSuccess(job.id);

    return {
      job: { ...job, status: 'success' },
      page,
      itemCount: items.length,
    };
  } catch (error) {
    await markJobFailed(job.id, error);
    throw error;
  }
}
