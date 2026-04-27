const form = document.querySelector('#scrapeForm');
const message = document.querySelector('#message');
const pagesBody = document.querySelector('#pagesBody');
const itemsContainer = document.querySelector('#items');
const refreshButton = document.querySelector('#refreshButton');

function setMessage(text, isError = false) {
  message.textContent = text;
  message.classList.toggle('error', isError);
}

function formatDate(value) {
  if (!value) return '-';
  return new Intl.DateTimeFormat('sl-SI', {
    dateStyle: 'short',
    timeStyle: 'short',
  }).format(new Date(value));
}

function shortText(value, maxLength = 80) {
  if (!value) return '-';
  return value.length > maxLength ? `${value.slice(0, maxLength)}...` : value;
}

function createCell(text) {
  const cell = document.createElement('td');
  cell.textContent = text;
  return cell;
}

function safeHttpUrl(value) {
  try {
    const url = new URL(value, window.location.origin);
    return ['http:', 'https:'].includes(url.protocol) ? url.toString() : null;
  } catch {
    return null;
  }
}

async function loadPages() {
  const response = await fetch('/api/pages');
  const pages = await response.json();

  pagesBody.textContent = '';

  if (pages.length === 0) {
    const row = document.createElement('tr');
    const cell = createCell('Ni še podatkov.');
    cell.colSpan = 7;
    cell.className = 'muted';
    row.appendChild(cell);
    pagesBody.appendChild(row);
    return;
  }

  for (const page of pages) {
    const row = document.createElement('tr');
    row.tabIndex = 0;

    row.appendChild(createCell(String(page.id)));

    const statusCell = document.createElement('td');
    const badge = document.createElement('span');
    badge.className = 'badge';
    badge.textContent = page.job_status || '-';
    statusCell.appendChild(badge);
    row.appendChild(statusCell);

    row.appendChild(createCell(String(page.http_status || '-')));
    row.appendChild(createCell(shortText(page.title)));

    const urlCell = document.createElement('td');
    const link = document.createElement('a');
    link.textContent = shortText(page.url);
    link.href = safeHttpUrl(page.final_url || page.url) || '#';
    link.target = '_blank';
    link.rel = 'noreferrer';
    urlCell.appendChild(link);
    row.appendChild(urlCell);

    row.appendChild(createCell(String(page.item_count)));
    row.appendChild(createCell(formatDate(page.scraped_at)));

    row.addEventListener('click', () => loadItems(page.id));
    row.addEventListener('keydown', (event) => {
      if (event.key === 'Enter') loadItems(page.id);
    });
    pagesBody.appendChild(row);
  }
}

async function loadItems(pageId) {
  const response = await fetch(`/api/pages/${pageId}/items`);
  const items = await response.json();

  itemsContainer.textContent = '';

  if (items.length === 0) {
    itemsContainer.textContent = 'Za to stran ni shranjenih itemov.';
    return;
  }

  for (const item of items) {
    const article = document.createElement('article');
    article.className = 'item';

    const type = document.createElement('strong');
    type.textContent = item.item_type;

    const text = document.createElement('span');
    text.textContent = shortText(item.text || '-', 140);

    article.append(type, text);

    const safeHref = item.href ? safeHttpUrl(item.href) : null;
    if (safeHref) {
      const link = document.createElement('a');
      link.href = safeHref;
      link.target = '_blank';
      link.rel = 'noreferrer';
      link.textContent = shortText(item.href, 60);
      article.appendChild(link);
    }

    itemsContainer.appendChild(article);
  }
}

form.addEventListener('submit', async (event) => {
  event.preventDefault();
  const formData = new FormData(form);
  const url = formData.get('url');

  setMessage('Scrapam ...');

  try {
    const response = await fetch('/api/scrape', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ url }),
    });

    const result = await response.json();

    if (!response.ok) {
      throw new Error(result.message || 'Scrape ni uspel.');
    }

    setMessage(`Shranjeno. Page ID: ${result.page.id}, itemov: ${result.itemCount}.`);
    form.reset();
    await loadPages();
  } catch (error) {
    setMessage(error.message, true);
  }
});

refreshButton.addEventListener('click', loadPages);
loadPages().catch((error) => setMessage(error.message, true));
