const brl = new Intl.NumberFormat('en-US', { style: 'currency', currency: 'BRL' });

export function formatBRL(amount) {
  return brl.format(Number(amount));
}

export async function getJson(path, signal) {
  const response = await fetch(`/api${path}`, { signal });
  if (!response.ok) {
    const body = await response.json().catch(() => null);
    const message = typeof body?.detail === 'string' ? body.detail : 'Could not load data. Try again.';
    throw new Error(message);
  }
  return response.json();
}
