// static/js/ai.js

// ─── 1. Demand Forecast Chart ────────────────────────────────────────────────
function loadDemandForecast(partId) {
    const container = document.getElementById('forecast-container');
    if (!container) return;

    fetch(`/ml/forecast/${partId}/`)
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                container.innerHTML = `<p class="text-muted">No forecast data available for this part.</p>`;
                return;
            }

            const peak      = Math.max(...data.forecasts);
            const peakMonth = data.months[data.forecasts.indexOf(peak)];

            container.innerHTML = `
                <canvas id="forecastChart" height="120"></canvas>
                <p class="mt-2 text-info small">
                    <strong>Peak month:</strong> ${peakMonth}
                    — Predicted demand: <strong>${peak} units</strong>
                </p>`;

            const ctx = document.getElementById('forecastChart').getContext('2d');
            new Chart(ctx, {
                type: 'bar',
                data: {
                    labels: data.months,
                    datasets: [{
                        label: 'Predicted Demand',
                        data: data.forecasts,
                        backgroundColor: 'rgba(54, 162, 235, 0.6)',
                        borderColor:     'rgba(54, 162, 235, 1)',
                        borderWidth: 1
                    }]
                },
                options: {
                    responsive: true,
                    plugins: { legend: { display: false } },
                    scales:  { y: { beginAtZero: true } }
                }
            });
        })
        .catch(() => {
            container.innerHTML = `<p class="text-danger">Failed to load forecast.</p>`;
        });
}


// ─── 2. Part Recommendations ──────────────────────────────────────────────────
function loadRecommendations(partId) {
    const container = document.getElementById('recommendations-container');
    if (!container) return;

    if (!partId || partId.trim() === '') {
        container.innerHTML = `<p class="text-muted small">Enter a Part ID to see suggestions.</p>`;
        return;
    }

    container.innerHTML = `<p class="text-muted small">Loading...</p>`;

    fetch(`/ml/recommendations/${partId}/`)
        .then(res => res.json())
        .then(data => {
            if (!data.recommendations || data.recommendations.length === 0) {
                container.innerHTML = `<p class="text-muted small">No recommendations available.</p>`;
                return;
            }

            let html = '<ul class="list-group list-group-flush">';
            data.recommendations.forEach(rec => {
                html += `
                    <li class="list-group-item d-flex justify-content-between align-items-center bg-transparent">
                        <a href="/parts/${rec.part_id}/" class="text-warning text-decoration-none">${rec.name}</a>
                        <span class="badge bg-success">${rec.confidence}%</span>
                    </li>`;
            });
            html += '</ul>';
            container.innerHTML = html;
        })
        .catch(() => {
            container.innerHTML = `<p class="text-danger small">Failed to load recommendations.</p>`;
        });
}


// ─── 3. Raise Reorder (AJAX button) ──────────────────────────────────────────
function raiseReorder(alertId, btn) {
    btn.disabled    = true;
    btn.textContent = 'Processing...';

    fetch(`/ml/reorder/raise/${alertId}/`, {
        method: 'POST',
        headers: { 'X-CSRFToken': getCookie('csrftoken') }
    })
        .then(res => res.json())
        .then(data => {
            if (data.success) {
                btn.textContent = '✓ Raised';
                btn.classList.replace('btn-warning', 'btn-success');
                const row   = btn.closest('tr');
                const badge = row && row.querySelector('.status-badge');
                if (badge) {
                    badge.textContent = 'Raised';
                    badge.className   = 'badge bg-success status-badge';
                }
            } else {
                btn.textContent = 'Retry';
                btn.disabled    = false;
            }
        })
        .catch(() => {
            btn.textContent = 'Error';
            btn.disabled    = false;
        });
}


// ─── 4. Trigger Reorder Check ─────────────────────────────────────────────────
function runReorderCheck() {
    const btn       = document.getElementById('reorder-check-btn');
    const resultDiv = document.getElementById('reorder-result');
    if (!btn) return;

    btn.disabled    = true;
    btn.textContent = 'Checking...';

    fetch('/ml/reorder/check/', {
        method: 'POST',
        headers: { 'X-CSRFToken': getCookie('csrftoken') }
    })
        .then(res => res.json())
        .then(data => {
            btn.textContent = '🔍 Run Check Again';
            btn.disabled    = false;
            if (resultDiv) {
                resultDiv.innerHTML =
                    `<div class="alert alert-info mt-2">${data.message} Refresh to see updated alerts.</div>`;
            }
        })
        .catch(() => {
            btn.textContent = '🔍 Run Reorder Check';
            btn.disabled    = false;
        });
}


// ─── 5. AJAX Live Part Search ─────────────────────────────────────────────────
let _searchTimer = null;

function ajaxPartSearch(query) {
    const resultsDiv = document.getElementById('live-search-results');
    if (!resultsDiv) return;

    clearTimeout(_searchTimer);

    if (query.trim().length < 2) {
        resultsDiv.innerHTML = '';
        return;
    }

    _searchTimer = setTimeout(() => {
        fetch(`/parts/ajax-search/?q=${encodeURIComponent(query)}`)
            .then(res => res.json())
            .then(data => {
                if (!data.results || data.results.length === 0) {
                    resultsDiv.innerHTML =
                        `<div class="list-group-item bg-dark text-muted">No parts found.</div>`;
                    return;
                }

                let html = '';
                data.results.forEach(p => {
                    html += `
                        <a href="/parts/${p.part_id}/"
                           class="list-group-item list-group-item-action bg-dark text-light border-secondary">
                            <div class="d-flex justify-content-between">
                                <span>
                                    <code class="text-warning">${p.part_id}</code>
                                    &nbsp;${p.name}
                                </span>
                                <span class="text-muted small">₹${p.price}</span>
                            </div>
                            <small class="text-muted">${p.category}</small>
                        </a>`;
                });
                resultsDiv.innerHTML = html;
            })
            .catch(() => {
                resultsDiv.innerHTML =
                    `<div class="list-group-item bg-dark text-danger">Search failed.</div>`;
            });
    }, 300);  // 300ms debounce — avoids spamming on every keystroke
}


// ─── 6. AJAX Shipment Tracker ─────────────────────────────────────────────────
function trackShipment() {
    const input     = document.getElementById('tracker-input');
    const resultDiv = document.getElementById('tracker-result');
    if (!input || !resultDiv) return;

    const trackingId = input.value.trim();
    if (!trackingId) {
        resultDiv.innerHTML = `<div class="alert alert-warning mt-2">Please enter a Tracking ID.</div>`;
        return;
    }

    resultDiv.innerHTML = `<p class="text-muted mt-2">Looking up ${trackingId}...</p>`;

    fetch(`/shipments/track/${trackingId}/`)
        .then(res => res.json())
        .then(data => {
            if (data.error) {
                resultDiv.innerHTML =
                    `<div class="alert alert-danger mt-2">Not found: <strong>${trackingId}</strong></div>`;
                return;
            }

            const stageLabels = { pending: 'Ordered', in_transit: 'In Transit', delivered: 'Delivered' };

            const steps = data.stages.map((s, i) => {
                const done   = i <= data.current_stage;
                const isCurr = i === data.current_stage;
                return `
                    <div class="d-flex flex-column align-items-center" style="flex:1; min-width:0">
                        <div class="rounded-circle d-flex align-items-center justify-content-center fw-bold"
                             style="width:40px;height:40px;flex-shrink:0;
                                    background:${done ? '#198754' : '#495057'};
                                    color:#fff;
                                    border:${isCurr ? '3px solid #ffc107' : '2px solid transparent'}">
                            ${i + 1}
                        </div>
                        <small class="mt-1 text-center ${done ? 'text-success fw-bold' : 'text-muted'}">
                            ${stageLabels[s]}
                        </small>
                    </div>`;
            }).join(`<div class="flex-grow-1 border-top border-secondary align-self-center" style="margin-top:-12px"></div>`);

            resultDiv.innerHTML = `
                <div class="card bg-dark border-secondary mt-2">
                    <div class="card-body">
                        <div class="d-flex justify-content-between align-items-center mb-3">
                            <strong class="text-warning">${data.tracking_id}</strong>
                            <span class="badge bg-info text-dark">${data.status_display}</span>
                        </div>
                        <div class="d-flex align-items-start mb-3">${steps}</div>
                        <small class="text-muted">
                            From <strong>${data.origin}</strong> →
                            <strong>${data.destination}</strong> |
                            Created: ${data.created_at}
                        </small>
                        <div class="mt-2">
                            <a href="/shipments/${data.tracking_id}/"
                               class="btn btn-sm btn-outline-warning">Full Details →</a>
                        </div>
                    </div>
                </div>`;
        })
        .catch(() => {
            resultDiv.innerHTML = `<div class="alert alert-danger mt-2">Failed to fetch tracking info.</div>`;
        });
}


// ─── Helper: get CSRF cookie ──────────────────────────────────────────────────
function getCookie(name) {
    let value = null;
    if (document.cookie) {
        document.cookie.split(';').forEach(c => {
            c = c.trim();
            if (c.startsWith(name + '=')) {
                value = decodeURIComponent(c.substring(name.length + 1));
            }
        });
    }
    return value;
}