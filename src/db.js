import pg from 'pg';

const { Pool } = pg;

const databaseUrl = process.env.DATABASE_URL || 'postgres://scraper:scraper@localhost:5432/webscraper';

export const pool = new Pool({
  connectionString: databaseUrl,
  max: 10,
  idleTimeoutMillis: 30_000,
  connectionTimeoutMillis: 5_000,
});

export async function query(text, params = []) {
  return pool.query(text, params);
}

export async function checkDatabase() {
  const result = await query('SELECT now() AS current_time');
  return result.rows[0];
}

export async function closeDatabase() {
  await pool.end();
}
