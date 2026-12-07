import { useEffect, useState } from 'react';
import { formatBRL, getJson } from './api';

const PAGE_SIZE = 20;
const EMPTY_FILTERS = { category: undefined, keyword: '', minimum: '', maximum: '' };

function productsQuery(filters, offset) {
  const params = new URLSearchParams({ limit: PAGE_SIZE, offset });
  if (filters.category !== undefined) params.set('category', filters.category ?? '');
  if (filters.keyword.trim()) params.set('keyword', filters.keyword.trim());
  if (filters.minimum !== '') params.set('min_price', filters.minimum);
  if (filters.maximum !== '') params.set('max_price', filters.maximum);
  return `/products?${params}`;
}

export function ProductCatalog() {
  const [form, setForm] = useState(EMPTY_FILTERS);
  const [search, setSearch] = useState({ filters: EMPTY_FILTERS, offset: 0 });
  const [categories, setCategories] = useState([]);
  const [categoryError, setCategoryError] = useState('');
  const [formError, setFormError] = useState('');
  const [result, setResult] = useState({ status: 'loading' });

  useEffect(() => {
    const controller = new AbortController();
    getJson('/products/categories', controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setCategories(data);
      })
      .catch(() => {
        if (!controller.signal.aborted) setCategoryError('Categories could not be loaded.');
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    getJson(productsQuery(search.filters, search.offset), controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setResult({ status: 'ready', data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ status: 'error', message: error.message });
      });
    return () => controller.abort();
  }, [search]);

  function updateField(name, value) {
    setForm((previous) => ({ ...previous, [name]: value }));
    setFormError('');
  }

  function loadPage(filters, offset = 0) {
    setSearch({ filters, offset });
    setResult({ status: 'loading' });
  }

  function applyFilters(event) {
    event.preventDefault();
    const { minimum, maximum } = form;
    if (minimum !== '' && maximum !== '' && Number(minimum) > Number(maximum)) {
      setFormError('Minimum price must be less than or equal to maximum price.');
      return;
    }
    loadPage(form);
  }

  function resetFilters() {
    setForm(EMPTY_FILTERS);
    setFormError('');
    loadPage(EMPTY_FILTERS);
  }

  return (
    <main className="workspace">
      <h1>Product catalog</h1>
      <p className="description">Browse products by category, product ID or historical price.</p>

      <form className="lookup" onSubmit={applyFilters}>
        <div className="catalog-fields">
          <div>
            <label htmlFor="product-keyword">Keyword</label>
            <input id="product-keyword" value={form.keyword}
              onChange={(event) => updateField('keyword', event.target.value)}
              placeholder="Product ID or category" maxLength={128} />
          </div>
          <div>
            <label htmlFor="product-category">Category</label>
            <select id="product-category" value={form.category === undefined ? '' : JSON.stringify(form.category)}
              onChange={(event) => {
                const { value } = event.target;
                updateField('category', value === '' ? undefined : JSON.parse(value));
              }}>
              <option value="">All categories</option>
              {categories.map((category) => (
                <option key={JSON.stringify(category.product_category_name)}
                  value={JSON.stringify(category.product_category_name)}>{category.category_label}</option>
              ))}
            </select>
            {categoryError && <p className="catalog-help" role="status">{categoryError}</p>}
          </div>
          <div>
            <label htmlFor="minimum-price">Min. price (BRL)</label>
            <input id="minimum-price" type="number" min="0" max="9999999999.99" step="0.01"
              value={form.minimum} onChange={(event) => updateField('minimum', event.target.value)} />
          </div>
          <div>
            <label htmlFor="maximum-price">Max. price (BRL)</label>
            <input id="maximum-price" type="number" min="0" max="9999999999.99" step="0.01"
              value={form.maximum} onChange={(event) => updateField('maximum', event.target.value)} />
          </div>
        </div>
        <p className="catalog-help">Price filters use the lowest recorded item price, excluding freight.</p>
        {formError && <p className="catalog-help error" role="alert">{formError}</p>}
        <div className="catalog-actions">
          <button className="primary-button" type="submit">Apply filters</button>
          <button className="secondary-button" type="button" onClick={resetFilters}>Reset</button>
        </div>
      </form>

      <section className="panel" aria-labelledby="catalog-heading" aria-busy={result.status === 'loading'}>
        <div className="panel-heading"><h2 id="catalog-heading">Products</h2></div>
        {result.status === 'loading' && <p className="panel-message" role="status">Loading products…</p>}
        {result.status === 'error' && <p className="panel-message error" role="alert">{result.message}</p>}
        {result.status === 'ready' && (
          <>
            {result.data.products.length ? (
              <div className="table-wrap catalog-table" tabIndex={0} role="region" aria-label="Products">
                <table>
                  <thead>
                    <tr><th scope="col">Product ID</th><th scope="col">Category</th>
                      <th scope="col">Lowest historical price</th></tr>
                  </thead>
                  <tbody>
                    {result.data.products.map((product) => (
                      <tr key={product.product_id}>
                        <th scope="row" className="identifier">{product.product_id}</th>
                        <td>{product.category_label}</td>
                        <td>{product.historical_min_price === null ? 'No price recorded' : formatBRL(product.historical_min_price)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            ) : <p className="panel-message">No products match these filters.</p>}
            {(result.data.offset > 0 || result.data.has_more) && (
              <div className="pagination">
                <button type="button" disabled={result.data.offset === 0}
                  onClick={() => loadPage(search.filters, result.data.offset - result.data.limit)}>Previous</button>
                <span>Page {result.data.offset / result.data.limit + 1}</span>
                <button type="button" disabled={!result.data.has_more}
                  onClick={() => loadPage(search.filters, result.data.offset + result.data.limit)}>Next</button>
              </div>
            )}
          </>
        )}
      </section>
    </main>
  );
}
