'use strict';

const ICON_BASE = 'https://cdn.jsdelivr.net/npm/@meteocons/svg/fill';

const form        = document.getElementById('search-form');
const cityInput   = document.getElementById('city-input');
const searchBtn   = document.getElementById('search-btn');
const loadingEl   = document.getElementById('loading');
const errorEl     = document.getElementById('error-msg');
const resultEl    = document.getElementById('weather-result');
const currentCard = document.getElementById('current-card');
const forecastGrid= document.getElementById('forecast-grid');

/* ── Event listeners ── */

form.addEventListener('submit', (e) => {
  e.preventDefault();
  const city = cityInput.value.trim();
  if (city) fetchWeather(city);
});

/* ── Main fetch ── */

async function fetchWeather(city) {
  setLoading(true);
  hideError();
  hideResults();

  try {
    const res  = await fetch(`/api/weather?city=${encodeURIComponent(city)}`);
    const data = await res.json();

    if (!res.ok) {
      showError(data.error || 'Erro ao buscar dados. Tente novamente.');
      return;
    }

    renderWeather(data);
  } catch {
    showError('Erro de conexão. Verifique sua internet e tente novamente.');
  } finally {
    setLoading(false);
  }
}

/* ── UI state helpers ── */

function setLoading(on) {
  loadingEl.classList.toggle('hidden', !on);
  searchBtn.disabled = on;
}

function hideError() {
  errorEl.classList.add('hidden');
  errorEl.textContent = '';
}

function showError(msg) {
  errorEl.textContent = msg;
  errorEl.classList.remove('hidden');
}

function hideResults() {
  resultEl.classList.add('hidden');
}

/* ── Render ── */

function iconUrl(slug) {
  return `${ICON_BASE}/${slug}.svg`;
}

function renderWeather(data) {
  renderCurrentCard(data);
  renderForecastCards(data.forecast);
  resultEl.classList.remove('hidden');
}

function renderCurrentCard(data) {
  const c = data.current;

  currentCard.innerHTML = `
    <div class="current-header">
      <div class="current-location">
        <span class="city-name">${escHtml(data.city)}</span>
        <span class="country-name">${escHtml(data.country)}</span>
      </div>
      <span class="today-label">Hoje</span>
    </div>

    <div class="current-body">
      <div class="current-icon-temp">
        <img
          src="${iconUrl(c.icon_slug)}"
          alt="${escHtml(c.description)}"
          class="current-icon"
          width="110"
          height="110"
        />
        <div class="current-temp-block">
          <span class="current-temp">${Math.round(c.temperature)}°C</span>
          <span class="current-desc">${escHtml(c.description)}</span>
          <span class="current-feels">Sensação: ${Math.round(c.feels_like)}°C</span>
        </div>
      </div>

      <div class="current-details">
        ${detailItem('Umidade',        `${c.humidity}%`)}
        ${detailItem('Vento',          `${c.wind_speed} km/h`)}
        ${detailItem('Precipitação',   `${c.precipitation} mm`)}
        ${detailItem('Nascer do sol',  c.sunrise)}
        ${detailItem('Pôr do sol',     c.sunset)}
      </div>
    </div>
  `;
}

function detailItem(label, value) {
  return `
    <div class="detail-item">
      <span class="detail-label">${label}</span>
      <span class="detail-value">${escHtml(String(value))}</span>
    </div>
  `;
}

function renderForecastCards(forecast) {
  forecastGrid.innerHTML = forecast.map((day) => `
    <article class="forecast-card" aria-label="${escHtml(day.weekday)}">
      <span class="forecast-weekday">${escHtml(day.weekday)}</span>
      <img
        src="${iconUrl(day.icon_slug)}"
        alt="${escHtml(day.description)}"
        class="forecast-icon"
        width="58"
        height="58"
        loading="lazy"
      />
      <span class="forecast-desc">${escHtml(day.description)}</span>
      <div class="forecast-temps">
        <span class="temp-max">${Math.round(day.temp_max)}°</span>
        <span class="temp-min">${Math.round(day.temp_min)}°</span>
      </div>
      <div class="forecast-meta">
        <span title="Precipitação">💧 ${day.precipitation} mm</span>
        <span title="Vento">💨 ${day.wind_max} km/h</span>
      </div>
    </article>
  `).join('');
}

/* ── Security helper ── */

function escHtml(str) {
  return String(str)
    .replace(/&/g, '&amp;')
    .replace(/</g, '&lt;')
    .replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;')
    .replace(/'/g, '&#x27;');
}
