import { StrictMode, useEffect, useState } from 'react';
import { createRoot } from 'react-dom/client';
import { AnalyticsDashboard } from './analytics';
import { formatBRL, getJson } from './api';
import { ProductCatalog } from './products';
import './styles.css';

const PAGE_SIZE = 20;
const dateFormat = new Intl.DateTimeFormat('en-GB', {
  dateStyle: 'medium', timeStyle: 'short', timeZone: 'UTC', hourCycle: 'h23',
});

function sourceDate(value) {
  // PostgreSQL returns source-local times without a time zone. Keep the source clock time.
  return value ? dateFormat.format(new Date(`${value}Z`)) : '—';
}

function Status({ value }) {
  return <span className="status" data-status={value}>{value}</span>;
}

function OrderDetail({ order }) {
  return (
    <>
      <div className="detail-heading">
        <div>
          <h2 id="order-heading">Order details</h2>
          <p className="identifier break">{order.order_id}</p>
        </div>
        <Status value={order.order_status} />
      </div>
      <dl className="milestones">
        <div><dt>Purchased</dt><dd>{sourceDate(order.order_purchase_timestamp)}</dd></div>
        <div><dt>Approved</dt><dd>{sourceDate(order.order_approved_at)}</dd></div>
        <div><dt>Delivered</dt><dd>{sourceDate(order.order_delivered_customer_date)}</dd></div>
        <div><dt>Destination</dt><dd>{order.customer_city}, {order.customer_state}</dd></div>
      </dl>
      <section className="detail-section" aria-labelledby="items-heading">
        <h3 id="items-heading">Items <span>{order.items.length}</span></h3>
        {order.items.length === 0 ? <p className="muted">No items recorded.</p> : (
          <div className="table-wrap" tabIndex={0} role="region" aria-label="Order items">
            <table>
              <thead><tr><th scope="col">Item</th><th scope="col">Price</th><th scope="col">Freight</th></tr></thead>
              <tbody>{order.items.map((item) => (
                <tr key={item.order_item_id}>
                  <th scope="row">
                    <span>{item.category_label.replaceAll('_', ' ')}</span>
                    <small className="identifier">{item.product_id}</small>
                  </th>
                  <td>{formatBRL(item.price)}</td>
                  <td>{formatBRL(item.freight_value)}</td>
                </tr>
              ))}</tbody>
            </table>
          </div>
        )}
      </section>
      <section className="detail-section" aria-labelledby="payments-heading">
        <h3 id="payments-heading">Payments <span>{order.payments.length}</span></h3>
        {order.payments.length === 0 ? <p className="muted">No payments recorded.</p> : (
          <ul className="record-list" aria-label="Order payments">
            {order.payments.map((payment) => (
              <li className="payment" key={payment.payment_sequential}>
                <div>
                  <strong className="payment-type">{payment.payment_type.replaceAll('_', ' ')}</strong>
                  <small>{payment.payment_installments} installment(s)</small>
                </div>
                <strong>{formatBRL(payment.payment_value)}</strong>
              </li>
            ))}
          </ul>
        )}
      </section>
      <section className="detail-section" aria-labelledby="reviews-heading">
        <h3 id="reviews-heading">Reviews <span>{order.reviews.length}</span></h3>
        {order.reviews.length === 0 ? <p className="muted">No reviews recorded.</p> : (
          <ul className="record-list" aria-label="Order reviews">
            {order.reviews.map((review) => (
              <li className="review" key={review.review_id}>
                <div className="review-heading">
                  <strong>{review.review_score} / 5</strong>
                  <small>{sourceDate(review.review_creation_date)}</small>
                </div>
                {review.review_comment_title && <strong>{review.review_comment_title}</strong>}
                {review.review_comment_message && <p className="review-message">{review.review_comment_message}</p>}
              </li>
            ))}
          </ul>
        )}
      </section>
    </>
  );
}

function OrderLookup() {
  const [input, setInput] = useState('');
  const [search, setSearch] = useState(null);
  const [page, setPage] = useState({ status: 'idle' });
  const [selection, setSelection] = useState(null);
  const [detail, setDetail] = useState({ status: 'idle' });
  const orderId = selection?.id;

  useEffect(() => {
    if (!search) return undefined;
    const controller = new AbortController();
    const params = new URLSearchParams({
      customer_unique_id: search.buyerId, limit: PAGE_SIZE, offset: search.offset,
    });

    getJson(`/orders?${params}`, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setPage({ status: 'ready', data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setPage({ status: 'error', message: error.message });
      });
    return () => controller.abort();
  }, [search]);

  useEffect(() => {
    if (!selection) return undefined;
    const controller = new AbortController();
    getJson(`/orders/${encodeURIComponent(selection.id)}`, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setDetail({ status: 'ready', data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setDetail({ status: 'error', message: error.message });
      });
    return () => controller.abort();
  }, [selection]);

  function loadPage(buyerId, offset) {
    setSearch({ buyerId, offset });
    setPage({ status: 'loading' });
    setSelection(null);
    setDetail({ status: 'idle' });
  }

  function submitSearch(event) {
    event.preventDefault();
    const buyerId = input.trim();
    if (buyerId) loadPage(buyerId, 0);
  }

  function selectOrder(id) {
    if (id === orderId && detail.status !== 'error') return;
    // A failed selection can be retried by selecting the same order again.
    setDetail({ status: 'loading' });
    setSelection({ id });
  }

  return (
    <main className="workspace">
        <h1>Order lookup</h1>
        <p className="description">Find a buyer’s orders and inspect their items, payments and reviews.</p>

        <form className="lookup" onSubmit={submitSearch}>
          <label htmlFor="buyer-id">Buyer ID</label>
          <div className="form-row">
            <input id="buyer-id" value={input} onChange={(event) => setInput(event.target.value)}
              placeholder="Enter customer_unique_id" spellCheck={false} autoComplete="off" maxLength={128} required />
            <button type="submit" disabled={!input.trim()}>Find orders</button>
          </div>
        </form>

        <div className="results">
          <section className="panel" aria-labelledby="orders-heading" aria-busy={page.status === 'loading'}>
            <div className="panel-heading"><h2 id="orders-heading">Orders</h2></div>
            {page.status === 'idle' && <p className="panel-message">Enter a buyer ID to see order history.</p>}
            {page.status === 'loading' && <p className="panel-message" role="status">Loading orders…</p>}
            {page.status === 'error' && <p className="panel-message error" role="alert">{page.message}</p>}
            {page.status === 'ready' && (
              <>
                {page.data.orders.length === 0 && <p className="panel-message">No orders found for this buyer.</p>}
                <ul className="orders-list" aria-label="Buyer orders">
                  {page.data.orders.map((order) => (
                    <li key={order.order_id}>
                      <button type="button" className="order-row" aria-pressed={orderId === order.order_id}
                        onClick={() => selectOrder(order.order_id)}>
                        <span className="identifier break">{order.order_id}</span>
                        <span className="order-meta"><span>{sourceDate(order.order_purchase_timestamp)}</span>
                          <Status value={order.order_status} /></span>
                      </button>
                    </li>
                  ))}
                </ul>
                {(page.data.offset > 0 || page.data.has_more) && (
                  <div className="pagination">
                    <button type="button" disabled={page.data.offset === 0}
                      onClick={() => loadPage(search.buyerId, page.data.offset - page.data.limit)}>Previous</button>
                    <span>Page {page.data.offset / page.data.limit + 1}</span>
                    <button type="button" disabled={!page.data.has_more}
                      onClick={() => loadPage(search.buyerId, page.data.offset + page.data.limit)}>Next</button>
                  </div>
                )}
              </>
            )}
          </section>
          <section className="panel details" aria-labelledby="order-heading" aria-busy={detail.status === 'loading'}>
            {detail.status === 'ready' ? <OrderDetail order={detail.data} /> : (
              <>
                <h2 id="order-heading">Order details</h2>
                {detail.status === 'idle' && <p className="muted">Select an order to see its details.</p>}
                {detail.status === 'loading' && <p className="muted" role="status">Loading order details…</p>}
                {detail.status === 'error' && <p className="error" role="alert">{detail.message}</p>}
              </>
            )}
          </section>
        </div>
    </main>
  );
}

const PAGES = [
  { path: '/', label: 'Orders', title: 'Order lookup', Component: OrderLookup },
  { path: '/products', label: 'Products', title: 'Product catalog', Component: ProductCatalog },
  { path: '/analytics', label: 'Analytics', title: 'Analytics', Component: AnalyticsDashboard },
];

function App() {
  const path = window.location.pathname.replace(/\/$/, '') || '/';
  const page = PAGES.find((entry) => entry.path === path) ?? PAGES[0];
  const { Component } = page;

  useEffect(() => {
    document.title = `${page.title} | Olist`;
  }, [page]);

  return (
    <>
      <header className="site-header">
        <div className="site-header-inner">
          <span className="brand-mark" aria-hidden="true">O</span>
          <span className="brand">Olist</span>
          <nav className="site-nav" aria-label="Main navigation">
            {PAGES.map((entry) => (
              <a key={entry.path} href={entry.path} aria-current={entry === page ? 'page' : undefined}>{entry.label}</a>
            ))}
          </nav>
        </div>
      </header>
      <Component />
    </>
  );
}

createRoot(document.getElementById('root')).render(<StrictMode><App /></StrictMode>);
