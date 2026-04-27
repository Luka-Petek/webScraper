CREATE TABLE IF NOT EXISTS scrape_jobs (
  id BIGSERIAL PRIMARY KEY,
  url TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'queued' CHECK (status IN ('queued', 'running', 'success', 'failed')),
  started_at TIMESTAMPTZ,
  finished_at TIMESTAMPTZ,
  error TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  updated_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scraped_pages (
  id BIGSERIAL PRIMARY KEY,
  job_id BIGINT REFERENCES scrape_jobs(id) ON DELETE CASCADE,
  url TEXT NOT NULL,
  final_url TEXT,
  http_status INTEGER,
  title TEXT,
  description TEXT,
  content_hash TEXT,
  raw_html TEXT,
  scraped_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS scraped_items (
  id BIGSERIAL PRIMARY KEY,
  page_id BIGINT NOT NULL REFERENCES scraped_pages(id) ON DELETE CASCADE,
  item_type TEXT NOT NULL,
  selector TEXT,
  text TEXT,
  href TEXT,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now()
);

CREATE INDEX IF NOT EXISTS idx_scrape_jobs_status ON scrape_jobs(status);
CREATE INDEX IF NOT EXISTS idx_scrape_jobs_created_at ON scrape_jobs(created_at DESC);
CREATE INDEX IF NOT EXISTS idx_scraped_pages_job_id ON scraped_pages(job_id);
CREATE INDEX IF NOT EXISTS idx_scraped_pages_url ON scraped_pages(url);
CREATE INDEX IF NOT EXISTS idx_scraped_items_page_id ON scraped_items(page_id);
CREATE INDEX IF NOT EXISTS idx_scraped_items_type ON scraped_items(item_type);

CREATE OR REPLACE FUNCTION set_updated_at()
RETURNS TRIGGER AS $$
BEGIN
  NEW.updated_at = now();
  RETURN NEW;
END;
$$ LANGUAGE plpgsql;

DROP TRIGGER IF EXISTS trg_scrape_jobs_updated_at ON scrape_jobs;
CREATE TRIGGER trg_scrape_jobs_updated_at
BEFORE UPDATE ON scrape_jobs
FOR EACH ROW
EXECUTE FUNCTION set_updated_at();
