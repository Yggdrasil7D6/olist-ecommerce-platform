import { useEffect, useRef, useState } from 'react';
import { formatBRL, getJson } from './api';

const formatCount = new Intl.NumberFormat('en-US').format;
const formatDecimal = new Intl.NumberFormat('en-US', { maximumFractionDigits: 1 }).format;
const monthFormat = new Intl.DateTimeFormat('en-US', { month: 'short', year: 'numeric', timeZone: 'UTC' });
const axisMonthFormat = new Intl.DateTimeFormat('en-US', { month: 'short', timeZone: 'UTC' });

const TREND_METRICS = {
  order_count: { label: 'Orders', format: formatCount },
  payment_value: { label: 'Recorded payments', format: formatBRL },
  order_item_total: { label: 'Items plus freight', format: formatBRL },
};

const LEADERBOARDS = {
  categories: { label: 'Categories', metric: 'merchandise_value', name: (row) => row.category_label.replaceAll('_', ' '),
    key: (row) => JSON.stringify(row.category_key) },
  sellers: { label: 'Sellers', metric: 'merchandise_value', name: (row) => row.seller_id, key: (row) => row.seller_id },
  buyers: { label: 'Buyers', metric: 'payment_value', name: (row) => row.customer_unique_id, key: (row) => row.customer_unique_id },
};

const DELIVERY_LABELS = {
  purchase_to_approval: 'Purchase to approval',
  approval_to_carrier: 'Approval to carrier',
  carrier_to_customer: 'Carrier to customer',
  purchase_to_customer: 'Purchase to delivery',
  on_time_delivery: 'On or before promised day',
};

function formatPercent(value) {
  return value === null || value === undefined ? '—' : `${formatDecimal(value)}%`;
}

function monthDate(value) {
  return new Date(`${value}T00:00:00Z`);
}

function TrendPanel({ months }) {
  const [metric, setMetric] = useState('order_count');
  const [selected, setSelected] = useState(null);
  const plot = useRef(null);
  const current = months.find((month) => month.month_start === selected)
    ?? months.findLast((month) => !month.is_boundary_month) ?? months.at(-1);
  const currentMonth = current?.month_start;
  const { label, format } = TREND_METRICS[metric];
  const max = Math.max(0, ...months.map((month) => Number(month[metric])));

  useEffect(() => {
    const track = plot.current;
    const bar = track?.querySelector('button[aria-pressed="true"]');
    if (!bar) return;
    const visible = track.getBoundingClientRect();
    const active = bar.getBoundingClientRect();
    if (active.left < visible.left || active.right > visible.right) {
      track.scrollLeft += active.left - visible.left - (track.clientWidth - active.width) / 2;
    }
  }, [currentMonth]);

  return (
    <section className="panel analytics-panel analytics-trend" aria-labelledby="trend-heading">
      <div className="analytics-panel-header">
        <div>
          <h2 id="trend-heading">Monthly trends</h2>
          <p className="muted">Grouped by the month the order was placed.</p>
        </div>
        <div className="trend-select">
          <label htmlFor="trend-metric">Measure</label>
          <select id="trend-metric" value={metric} onChange={(event) => setMetric(event.target.value)}>
            {Object.entries(TREND_METRICS).map(([key, measure]) => <option key={key} value={key}>{measure.label}</option>)}
          </select>
        </div>
      </div>
      {current ? (
        <>
          <p className="trend-reading" aria-live="polite">
            <strong>{format(current[metric])}</strong>
            <span>{label} · {monthFormat.format(monthDate(current.month_start))}
              {current.is_boundary_month && ' · Partial month'}</span>
          </p>
          <div className="trend-scroll" ref={plot} tabIndex={0} role="region" aria-label={`Monthly ${label.toLowerCase()}`}>
            <div className="trend-chart" style={{ '--columns': months.length }}>
              {months.map((month) => {
                const date = monthDate(month.month_start);
                const height = max ? Number(month[metric]) / max * 100 : 0;
                const description = `${monthFormat.format(date)}, ${format(month[metric])}${month.is_boundary_month ? ', partial month' : ''}`;
                const monthIndex = date.getUTCMonth();
                const tick = monthIndex === 0 ? date.getUTCFullYear()
                  : monthIndex % 3 === 0 ? axisMonthFormat.format(date) : '';
                return (
                  <div className="trend-column" key={month.month_start}>
                    <button type="button" className="trend-bar" aria-label={description}
                      aria-pressed={current.month_start === month.month_start} title={description}
                      data-boundary={month.is_boundary_month} onClick={() => setSelected(month.month_start)}>
                      <span style={{ '--bar-height': `${height}%` }} data-positive={height > 0} />
                    </button>
                    <span className="trend-tick" aria-hidden="true">{tick}</span>
                  </div>
                );
              })}
            </div>
          </div>
          <p className="analytics-note"><span className="trend-scroll-note">Scroll to see more months. </span>
            Striped bars show partial months at the edges of the dataset.</p>
        </>
      ) : <p className="analytics-note">No orders recorded.</p>}
    </section>
  );
}

function Leaderboard({ data }) {
  const [group, setGroup] = useState('categories');
  const { metric, name, key } = LEADERBOARDS[group];
  const rows = data[group];
  const largest = Number(rows[0]?.[metric] ?? 0);

  return (
    <section className="panel analytics-panel" aria-labelledby="leaders-heading">
      <h2 id="leaders-heading">Sales and buyer rankings</h2>
      <div className="analytics-tabs" role="group" aria-label="Ranking group">
        {Object.entries(LEADERBOARDS).map(([id, entry]) => (
          <button key={id} type="button" aria-pressed={group === id} onClick={() => setGroup(id)}>{entry.label}</button>
        ))}
      </div>
      <p className="analytics-note">{group === 'buyers'
        ? 'Ranked by total recorded payments per buyer.'
        : 'Ranked by merchandise value, excluding freight.'}</p>
      {rows.length ? (
        <ol className="ranking-list">
          {rows.map((row, index) => (
            <li key={key(row)}>
              <div className="ranking-line">
                <span className="ranking-rank" aria-label={`Rank ${row.sales_rank ?? index + 1}`}>{row.sales_rank ?? index + 1}</span>
                <strong className={`break${group === 'categories' ? '' : ' identifier'}`}>{name(row)}</strong>
                <span>{formatBRL(row[metric])}</span>
              </div>
              <div className="ranking-bar" aria-hidden="true">
                <span style={{ width: `${largest ? Number(row[metric]) / largest * 100 : 0}%` }} />
              </div>
              <span className="analytics-note">{formatCount(row.order_count)} {row.order_count === 1 ? 'order' : 'orders'}
                {group === 'sellers' && ` · ${row.seller_city}, ${row.seller_state}`}</span>
            </li>
          ))}
        </ol>
      ) : <p className="analytics-note">No records in this ranking.</p>}
    </section>
  );
}

function DeliveryPanel({ data }) {
  const rows = Object.entries(DELIVERY_LABELS).map(([id, label]) => (
    { label, row: data.find((entry) => entry.metric_name === id) }
  )).filter(({ row }) => row);

  return (
    <section className="panel analytics-panel" aria-labelledby="delivery-heading">
      <h2 id="delivery-heading">Delivery performance</h2>
      <p className="analytics-note">Each measure uses delivered orders with valid timestamps for that measure.</p>
      {rows.length ? (
        <div className="table-wrap analytics-table" tabIndex={0} role="region" aria-label="Delivery measures">
          <table>
            <thead><tr><th scope="col">Measure</th><th scope="col">Result</th>
              <th scope="col">Eligible</th><th scope="col">Excluded</th></tr></thead>
            <tbody>{rows.map(({ label, row }) => (
              <tr key={row.metric_name}>
                <th scope="row">{label}</th>
                <td>{row.metric_unit === 'fraction' ? formatPercent(row.on_time_rate_pct)
                  : row.mean_duration === null ? '—' : `${formatDecimal(row.mean_duration)} ${row.metric_unit}`}</td>
                <td>{formatCount(row.valid_count)}</td>
                <td>{formatCount(row.excluded_count)}</td>
              </tr>
            ))}</tbody>
          </table>
        </div>
      ) : <p className="analytics-note">No deliveries recorded.</p>}
    </section>
  );
}

function ReviewsPanel({ reviews, deliveryGroups }) {
  return (
    <section className="panel analytics-panel" aria-labelledby="reviews-heading">
      <h2 id="reviews-heading">Review scores</h2>
      <p className="analytics-note">{formatCount(reviews.reduce((total, row) => total + row.review_count, 0))} reviews across all orders.</p>
      <ul className="review-distribution">
        {[...reviews].reverse().map((row) => (
          <li key={row.review_score}>
            <span>{row.review_score} / 5</span>
            <div className="ranking-bar" aria-hidden="true"><span style={{ width: `${row.review_pct ?? 0}%` }} /></div>
            <span>{formatCount(row.review_count)}</span>
            <span>{formatPercent(row.review_pct)}</span>
          </li>
        ))}
      </ul>
      <h3 className="review-compare-heading">Average score by delivery timing</h3>
      <dl className="review-comparison">
        {deliveryGroups.map((row) => (
          <div key={row.delivery_group}>
            <dt>{row.delivery_group === 'on_time' ? 'On time' : 'Late'}</dt>
            <dd><strong>{row.avg_review_score === null ? '—' : `${formatDecimal(row.avg_review_score)} / 5`}</strong>
              <small>{formatCount(row.review_count)} {row.review_count === 1 ? 'review' : 'reviews'}</small></dd>
          </div>
        ))}
      </dl>
    </section>
  );
}

export function AnalyticsDashboard() {
  const [result, setResult] = useState({ status: 'loading' });
  const [attempt, setAttempt] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getJson('/analytics', controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setResult({ status: 'ready', data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ status: 'error', message: error.message });
      });
    return () => controller.abort();
  }, [attempt]);

  function retry() {
    setResult({ status: 'loading' });
    setAttempt((previous) => previous + 1);
  }

  const data = result.data;
  const onTime = data?.delivery.find((row) => row.metric_name === 'on_time_delivery');

  return (
    <main className="workspace" aria-busy={result.status === 'loading'}>
      <h1>Analytics</h1>
      <p className="description">Sales, buyer value, delivery and reviews across the Olist dataset.</p>
      {result.status === 'loading' && <p className="analytics-note" role="status">Loading analytics…</p>}
      {result.status === 'error' && (
        <div className="panel analytics-panel analytics-retry">
          <p className="error" role="alert">{result.message}</p>
          <button className="secondary-button" type="button" onClick={retry}>Retry</button>
        </div>
      )}
      {data && (
        <>
          <dl className="analytics-overview">
            <div><dt>Orders</dt><dd>{formatCount(data.headline.order_count)}</dd></div>
            <div><dt>Recorded payments</dt><dd>{formatBRL(data.headline.payment_value)}</dd><small>Across all order statuses</small></div>
            <div><dt>On-time delivery</dt><dd>{formatPercent(onTime?.on_time_rate_pct)}</dd>
              <small>{onTime ? `${formatCount(onTime.valid_count)} eligible delivered orders` : 'No delivery sample'}</small></div>
          </dl>
          <div className="analytics-grid">
            <TrendPanel months={data.monthly} />
            <Leaderboard data={data} />
            <div className="analytics-detail">
              <DeliveryPanel data={data.delivery} />
              <ReviewsPanel reviews={data.reviews} deliveryGroups={data.reviews_by_delivery} />
            </div>
          </div>
        </>
      )}
    </main>
  );
}
