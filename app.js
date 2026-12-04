/**
 * AthleteFit Local Browser Client
 * Authoritative Backend: FastAPI at http://localhost:8000
 * Persistent Storage: MySQL 'athletefit'
 * Strictly No AI. Deterministic calculations & rule-based engine.
 */

const API = window.location.port === '4173'
  ? 'http://localhost:8000'
  : window.location.origin;
let token = null;
let currentAthlete = null;
let foodsList = [];
let templatesList = [];
let analyticsDays = 7;
let performanceMetric = 'distance';
let latestAnalyticsData = null;

const $ = (selector) => document.querySelector(selector);
const $$ = (selector) => [...document.querySelectorAll(selector)];

// Helper: HTTP API Request with Bearer Authentication
async function api(path, options = {}) {
  const headers = {
    'Content-Type': 'application/json',
    ...(token ? { 'Authorization': `Bearer ${token}` } : {}),
  };

  const response = await fetch(API + path, { ...options, headers });
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request to ${path} failed (${response.status})`);
  }
  return data;
}

// Toast Notification
function toast(message) {
  const t = $('#toast');
  if (!t) return;
  t.textContent = message;
  t.classList.add('show');
  setTimeout(() => t.classList.remove('show'), 3000);
}

// Navigation between Single-Page Application views
function showPage(pageId) {
  // If not authenticated, force login or register
  if (!token && pageId !== 'login' && pageId !== 'register') {
    pageId = 'login';
  }

  $$('.page').forEach((p) => p.classList.toggle('active', p.id === pageId));
  $$('.nav-link').forEach((link) => link.classList.toggle('active', link.dataset.page === pageId));

  // Hide or show app sidebar/topbar controls when on auth/setup pages
  const isAuthPage = (pageId === 'login' || pageId === 'register' || pageId === 'setup');
  const sidebar = $('.sidebar');
  const main = $('main');
  const topActions = $('.top-actions');
  const topbar = $('.topbar');

  if (isAuthPage) {
    if (sidebar) sidebar.style.display = 'none';
    if (topbar) topbar.style.display = (pageId === 'setup') ? 'flex' : 'none';
    if (main) {
      main.style.marginLeft = '0';
      main.style.width = '100%';
      main.style.padding = '0 20px 40px';
    }
    if (topActions) topActions.style.display = 'none';
  } else {
    if (sidebar) sidebar.style.display = 'flex';
    if (topbar) topbar.style.display = 'flex';
    if (main) {
      main.style.marginLeft = '';
      main.style.width = '';
      main.style.padding = '';
    }
    if (topActions) topActions.style.display = 'flex';
  }

  const titles = {
    dashboard: currentAthlete ? `Good morning, ${currentAthlete.name.split(' ')[0]}.` : 'Good morning, Runner.',
    checkin: 'Daily Morning Readiness Check-in',
    activity: 'Running Activity & Workout Tracker',
    nutrition: 'Predefined Nutrition & Meal Database',
    hydration: 'Running Hydration Management',
    plan: "Today's Personalized Plan & Guidance",
    analytics: 'Historical Analytics & Performance Trends',
    profile: 'Confidential Athlete Health Profile & Settings',
    setup: 'Athlete Health Onboarding & Setup',
    login: 'AthleteFit Account Login',
    register: 'Create New Athlete Account',
  };
  $('#page-title').textContent = titles[pageId] || 'AthleteFit';
  if (sidebar) sidebar.classList.remove('open');
  window.scrollTo({ top: 0, behavior: 'smooth' });

  if (pageId === 'profile') {
    loadHealthProfile();
  }
}

function meter(id, percentage) {
  const el = $(id);
  if (el) {
    el.style.width = `${Math.max(0, Math.min(100, percentage))}%`;
  }
}

function formatReadinessCategory(score) {
  if (score >= 90) return 'EXCELLENT';
  if (score >= 75) return 'GOOD';
  if (score >= 60) return 'MODERATE';
  if (score >= 40) return 'LOW';
  return 'VERY LOW';
}

function renderMacroBars(nutrition, dailySchedule = null) {
  // Aggregate planned from scheduled meals if available
  const plannedSums = {
    calories: 0,
    protein: 0,
    carbohydrates: 0,
    fat: 0,
    fiber: 0,
  };
  if (dailySchedule && dailySchedule.events) {
    dailySchedule.events.forEach((ev) => {
      if (ev.meal) {
        plannedSums.calories += ev.meal.planned_calories || 0;
        plannedSums.protein += ev.meal.planned_protein || 0;
        plannedSums.carbohydrates += ev.meal.planned_carbohydrates || 0;
        plannedSums.fat += ev.meal.planned_fat || 0;
        plannedSums.fiber += ev.meal.planned_fiber || 0;
      }
    });
  }

  const macros = [
    { label: 'Calories', key: 'calories', unit: 'kcal', color: '#27724b' },
    { label: 'Protein', key: 'protein', unit: 'g', color: '#38865b' },
    { label: 'Carbohydrates', key: 'carbohydrates', unit: 'g', color: '#e2ad45' },
    { label: 'Fat', key: 'fat', unit: 'g', color: '#d8785c' },
    { label: 'Fiber', key: 'fiber', unit: 'g', color: '#4aa4d8' },
  ];

  return macros
    .map((m) => {
      const data = nutrition.macros[m.key];
      const consumed = data ? data.consumed : 0;
      const target = data ? data.target : 1;
      const planned = plannedSums[m.key] > 0 ? Math.round(plannedSums[m.key]) : target;
      const pct = Math.min(100, Math.round((consumed / target) * 100));
      return `
        <div class="macro-row">
          <div class="macro-label">
            <span>${m.label}</span>
            <small style="font-size:10px;color:var(--muted);">
              Consumed: <b style="color:var(--ink);">${consumed}</b> · Planned: <b style="color:#427755;">${planned}</b> · Target: <b>${target} ${m.unit}</b> (${pct}%)
            </small>
          </div>
          <div class="macro-bar">
            <i style="width:${pct}%;background:${m.color}"></i>
          </div>
        </div>
      `;
    })
    .join('');
}


// Draw line chart using clean SVG
function drawLineChart(selector, seriesList) {
  const svg = $(selector);
  if (!svg) return;
  const isTall = selector === '#analytics-chart';
  const width = isTall ? 700 : 540;
  const height = isTall ? 250 : 190;
  const padding = 32;

  if (!seriesList || seriesList.length === 0) {
    svg.innerHTML = `<text x="${width / 2}" y="${height / 2}" text-anchor="middle" fill="#78827b" font-size="13">No historical check-in records yet</text>`;
    return;
  }

  const values = seriesList.map((s) => s.value ?? 0);
  const minVal = 0;
  const maxVal = 100;

  const count = seriesList.length;
  const xCoords = seriesList.map((_, i) => padding + (i * (width - padding * 2)) / Math.max(1, count - 1));
  const yCoords = values.map((v) => height - padding - ((v - minVal) / (maxVal - minVal)) * (height - padding * 2));

  const pathD = yCoords.map((y, i) => `${i === 0 ? 'M' : 'L'} ${xCoords[i]},${y}`).join(' ');

  svg.innerHTML = `
    <!-- Grid Lines -->
    <line x1="${padding}" y1="${height - padding}" x2="${width - padding}" y2="${height - padding}" stroke="#e6ebe6" stroke-width="1"/>
    <line x1="${padding}" y1="${height / 2}" x2="${width - padding}" y2="${height / 2}" stroke="#f0f3ef" stroke-dasharray="3,3"/>
    <line x1="${padding}" y1="${padding}" x2="${width - padding}" y2="${padding}" stroke="#f0f3ef" stroke-dasharray="3,3"/>
    
    <!-- Data Path -->
    <path d="${pathD}" fill="none" stroke="#27724b" stroke-width="3" stroke-linecap="round"/>
    
    <!-- Data Points & Labels -->
    ${yCoords
      .map(
        (y, i) => `
        <circle cx="${xCoords[i]}" cy="${y}" r="4" fill="#ffffff" stroke="#27724b" stroke-width="2.5"/>
        <text x="${xCoords[i]}" y="${height - 10}" text-anchor="middle" fill="#78827b" font-size="10" font-family="'DM Mono'">${seriesList[i].date.slice(5)}</text>
        <text x="${xCoords[i]}" y="${y - 8}" text-anchor="middle" fill="#17231e" font-size="9" font-weight="700" font-family="'DM Mono'">${values[i]}</text>
      `
      )
      .join('')}
  `;
}

// Draw performance chart with dynamic range scaling & rich SVG elements
function drawPerformanceChart(selector, activities, metricKey) {
  const svg = $(selector);
  if (!svg) return;
  const width = 700;
  const height = 250;
  const padding = 38;

  const unitMap = {
    distance: 'km',
    load: 'AU',
    pace: 'min/km',
    speed: 'km/h',
  };
  const unit = unitMap[metricKey] || '';

  if (!activities || activities.length === 0) {
    svg.innerHTML = `
      <text x="${width / 2}" y="${height / 2 - 8}" text-anchor="middle" fill="#78827b" font-size="14" font-weight="600">No workout records found for this period</text>
      <text x="${width / 2}" y="${height / 2 + 15}" text-anchor="middle" fill="#9db8aa" font-size="12">Log runs on the Running page to track your performance curve</text>
    `;
    return;
  }

  // Group activities by date so multiple sessions on a date are aggregated
  const mapByDate = new Map();
  activities.forEach((act) => {
    const d = act.date;
    if (!mapByDate.has(d)) {
      mapByDate.set(d, {
        date: d,
        distance: 0,
        duration: 0,
        load: 0,
        types: [],
      });
    }
    const entry = mapByDate.get(d);
    entry.distance += (act.distance_km || 0);
    entry.duration += (act.duration_minutes || 0);
    entry.load += (act.training_load || 0);
    if (act.workout_type && !entry.types.includes(act.workout_type)) {
      entry.types.push(act.workout_type);
    }
  });

  const series = Array.from(mapByDate.values())
    .sort((a, b) => a.date.localeCompare(b.date))
    .map((e) => {
      let val = 0;
      if (metricKey === 'distance') {
        val = Math.round(e.distance * 100) / 100;
      } else if (metricKey === 'load') {
        val = Math.round(e.load);
      } else if (metricKey === 'pace') {
        val = e.distance > 0 ? Math.round((e.duration / e.distance) * 100) / 100 : 0;
      } else if (metricKey === 'speed') {
        val = e.duration > 0 ? Math.round((e.distance / (e.duration / 60)) * 100) / 100 : 0;
      }
      return {
        date: e.date,
        value: val,
        workout: e.types.join(', ') || 'Run',
      };
    });

  const values = series.map((s) => s.value);
  let maxVal = Math.max(...values, 0);
  let minVal = 0;
  if (metricKey === 'pace' && values.length > 0 && Math.min(...values) > 0) {
    minVal = Math.max(0, Math.floor(Math.min(...values) * 0.8));
  }
  if (maxVal <= minVal) {
    maxVal = minVal + (metricKey === 'distance' ? 5 : metricKey === 'pace' ? 2 : 50);
  }

  // Headroom
  const range = maxVal - minVal;
  const ceilingVal = Math.ceil(maxVal + range * 0.18);
  const baselineY = height - padding;
  const count = series.length;

  const xCoords = series.map((_, i) =>
    count === 1 ? width / 2 : padding + (i * (width - padding * 2)) / Math.max(1, count - 1)
  );
  const yCoords = values.map((v) =>
    baselineY - ((v - minVal) / Math.max(1, ceilingVal - minVal)) * (baselineY - padding)
  );

  const pathD = yCoords.map((y, i) => `${i === 0 ? 'M' : 'L'} ${xCoords[i]},${y}`).join(' ');
  const areaD = count === 1
    ? ''
    : `${pathD} L ${xCoords[xCoords.length - 1]},${baselineY} L ${xCoords[0]},${baselineY} Z`;

  svg.innerHTML = `
    <defs>
      <linearGradient id="perfGrad" x1="0" y1="0" x2="0" y2="1">
        <stop offset="0%" stop-color="#27724b" stop-opacity="0.25"/>
        <stop offset="100%" stop-color="#27724b" stop-opacity="0.01"/>
      </linearGradient>
    </defs>

    <!-- Grid lines -->
    <line x1="${padding}" y1="${baselineY}" x2="${width - padding}" y2="${baselineY}" stroke="#e6ebe6" stroke-width="1"/>
    <line x1="${padding}" y1="${(baselineY + padding) / 2}" x2="${width - padding}" y2="${(baselineY + padding) / 2}" stroke="#f0f3ef" stroke-dasharray="3,3"/>
    <line x1="${padding}" y1="${padding}" x2="${width - padding}" y2="${padding}" stroke="#f0f3ef" stroke-dasharray="3,3"/>

    <!-- Y-axis bounds -->
    <text x="${padding - 8}" y="${padding + 4}" text-anchor="end" fill="#9db8aa" font-size="9" font-family="'DM Mono'">${ceilingVal}</text>
    <text x="${padding - 8}" y="${baselineY + 3}" text-anchor="end" fill="#9db8aa" font-size="9" font-family="'DM Mono'">${minVal}</text>

    <!-- Area Gradient -->
    ${areaD ? `<path d="${areaD}" fill="url(#perfGrad)" />` : ''}

    <!-- Line Path -->
    <path d="${pathD}" fill="none" stroke="#27724b" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>

    <!-- Data Points & Labels -->
    ${yCoords
      .map(
        (y, i) => `
        <g class="chart-point">
          <title>${series[i].date} - ${series[i].workout}: ${values[i]} ${unit}</title>
          <line x1="${xCoords[i]}" y1="${y}" x2="${xCoords[i]}" y2="${baselineY}" stroke="#27724b" stroke-width="1" stroke-dasharray="2,2" opacity="0.35"/>
          <circle cx="${xCoords[i]}" cy="${y}" r="5" fill="#ffffff" stroke="#27724b" stroke-width="2.5"/>
          <text x="${xCoords[i]}" y="${y - 9}" text-anchor="middle" fill="#17231e" font-size="10" font-weight="700" font-family="'DM Mono'">${values[i]} ${unit}</text>
          <text x="${xCoords[i]}" y="${height - 12}" text-anchor="middle" fill="#78827b" font-size="10" font-family="'DM Mono'">${series[i].date.slice(5)}</text>
        </g>
      `
      )
      .join('')}
  `;
}

function renderPerformanceView() {
  if (!latestAnalyticsData) return;
  const running = latestAnalyticsData.running || {};
  const metrics = running.metrics || {};
  const activities = running.activities || [];

  const metricLabels = {
    distance: 'Distance Volume',
    load: 'Training Load',
    pace: 'Average Pace',
    speed: 'Average Speed',
  };
  const activeLabel = metricLabels[performanceMetric] || 'Workout Performance';

  const perfTitle = $('#perf-period-title');
  if (perfTitle) {
    perfTitle.textContent = `Last ${analyticsDays} Days: ${activeLabel} Trajectory`;
  }

  // Update summary chip
  let summaryVal = '–';
  if (performanceMetric === 'distance') {
    summaryVal = `${metrics.distance_km || 0} km total`;
  } else if (performanceMetric === 'load') {
    summaryVal = `${Math.round(metrics.training_load || 0)} AU total`;
  } else if (performanceMetric === 'pace') {
    summaryVal = metrics.average_pace_min_per_km ? `${metrics.average_pace_min_per_km} min/km avg` : '–';
  } else if (performanceMetric === 'speed') {
    summaryVal = metrics.average_speed_kmh ? `${metrics.average_speed_kmh} km/h avg` : '–';
  }
  const summaryValEl = $('#perf-summary-val');
  if (summaryValEl) summaryValEl.textContent = summaryVal;

  // Update bottom stat boxes
  const sSessions = $('#perf-stat-sessions');
  const sDist = $('#perf-stat-distance');
  const sPace = $('#perf-stat-pace');
  const sLoad = $('#perf-stat-load');
  const sSpeed = $('#perf-stat-speed');

  if (sSessions) sSessions.textContent = metrics.count || 0;
  if (sDist) sDist.textContent = `${metrics.distance_km || 0} km`;
  if (sPace) sPace.textContent = metrics.average_pace_min_per_km ? `${metrics.average_pace_min_per_km} min/km` : '–';
  if (sLoad) sLoad.textContent = `${Math.round(metrics.training_load || 0)} AU`;
  if (sSpeed) sSpeed.textContent = metrics.average_speed_kmh ? `${metrics.average_speed_kmh} km/h` : '–';

  // Render SVG chart
  drawPerformanceChart('#performance-chart', activities, performanceMetric);
}

// 1. Dashboard Data Loader
async function loadDashboard() {
  const d = await api('/api/dashboard/today');
  const readiness = d.readiness;
  const recovery = d.recovery;
  const running = d.running;
  const hydration = d.hydration;
  const nutrition = d.nutrition;
  const plan = d.plan;

  // Readiness
  const rScore = readiness?.score ?? null;
  $('#readiness-number').textContent = rScore !== null ? rScore : '–';
  $('#readiness-ring').style.background = rScore !== null
    ? `conic-gradient(var(--lime) 0 ${rScore}%, #e8eee7 ${rScore}% 100%)`
    : '#e8eee7';
  $('#readiness-ring b').textContent = rScore !== null ? formatReadinessCategory(rScore) : 'CHECK-IN';
  $('#readiness-caption').textContent = readiness
    ? `${readiness.category} readiness calculated by backend.`
    : 'Complete morning check-in to generate readiness score.';

  // Recovery
  const recScore = recovery?.score ?? null;
  $('#recovery-number').innerHTML = recScore !== null ? `${recScore}<span>%</span>` : '–<span>%</span>';
  meter('#recovery-meter', recScore ?? 0);
  $('#recovery-caption').textContent = recovery ? `${recovery.category} recovery` : 'Awaiting daily check-in';

  // Running
  $('#load-number').textContent = Math.round(running.training_load);
  meter('#load-meter', running.training_load / 8);
  const paceStr = running.average_pace_min_per_km ? ` · ${running.average_pace_min_per_km} min/km` : '';
  $('#load-caption').textContent = `${running.distance_km} km · ${running.duration_minutes} min${paceStr}`;

  // Hydration
  $('#water-number').innerHTML = `${(hydration.consumed_ml / 1000).toFixed(1)}<span>L</span>`;
  meter('#water-meter', hydration.percentage);
  $('#water-caption').textContent = `${(hydration.remaining_ml / 1000).toFixed(1)} L remaining (${hydration.status})`;

  // Workout focus headline
  $('#plan-headline').textContent = plan.workout ? plan.workout.name : 'Check-in required';
  $('#focus-list').innerHTML = [
    ['⌁', 'Running Workout', plan.workout ? `${plan.workout.name} (${plan.workout.target_rpe} RPE)` : 'Complete check-in first'],
    ['◒', 'Protein Target', nutrition.macros.protein.remaining > 0 ? `${nutrition.macros.protein.remaining}g remaining` : 'Target reached'],
    ['◔', 'Hydration Target', `${(hydration.remaining_ml / 1000).toFixed(1)} L remaining`],
  ]
    .map(
      (item) => `
      <div class="focus-item">
        <span class="focus-icon">${item[0]}</span>
        <div>
          <b>${item[1]}</b>
          <small>${item[2]}</small>
        </div>
      </div>
    `
    )
    .join('');

  // Macro bars
  $('#macro-bars').innerHTML = renderMacroBars(nutrition);

  // Recommendations & Alerts
  const notes = [];
  if (plan.safety_alerts && plan.safety_alerts.length) {
    plan.safety_alerts.forEach((alert) => notes.push(['SAFETY', alert]));
  }
  if (plan.recommendations && plan.recommendations.length) {
    plan.recommendations.forEach((rec) => notes.push([rec.category.toUpperCase(), rec.recommendation]));
  }
  if (plan.fatigue && plan.fatigue.reasons && plan.fatigue.risk === 'HIGH') {
    notes.push(['FATIGUE', plan.fatigue.reasons[0]]);
  }

  $('#recommendation-list').innerHTML = notes.length
    ? notes
        .map(
          (n) => `
        <div class="recommendation">
          <span class="tag" style="${n[0] === 'SAFETY' ? 'color:#ca5a50;font-weight:900;' : ''}">${n[0]}</span>
          <p>${n[1]}</p>
        </div>
      `
        )
        .join('')
    : `
      <div class="recommendation">
        <span class="tag">STATUS</span>
        <p>Complete your morning check-in to activate rule-based coaching guidance.</p>
      </div>
    `;

  // 7-day trend chart
  const history = await api('/api/checkins/history?days=7');
  drawLineChart(
    '#trend-chart',
    history.map((h) => ({ date: h.date, value: h.readiness ?? 0 }))
  );
}

// 2. Predefined Foods & Meal Templates Loader
async function loadFoodsAndTemplates(searchQuery = '') {
  const endpoint = searchQuery ? `/api/foods/search?q=${encodeURIComponent(searchQuery)}` : '/api/foods?limit=50';
  foodsList = await api(endpoint);

  const choiceEl = $('#food-choice');
  if (choiceEl) {
    choiceEl.innerHTML =
      '<option value="">Select verified predefined food</option>' +
      foodsList
        .map(
          (f) => `
        <option value="${f.id}">
          ${f.food_name} (${f.serving_description}) — ${f.calories} kcal | ${f.protein_g}g Pro | ${f.carbohydrates_g}g Carb
        </option>
      `
        )
        .join('');
  }

  // Load Templates
  if (!templatesList.length) {
    templatesList = await api('/api/meals/templates');
    const templateChoice = $('#template-choice');
    if (templateChoice) {
      templateChoice.innerHTML =
        '<option value="">Select running meal template</option>' +
        templatesList
          .map(
            (t) => `
          <option value="${t.id}">
            [${t.meal_type}] ${t.name} (${t.total_calories} kcal, ${t.total_protein_g}g P)
          </option>
        `
          )
          .join('');
    }
  }
}

function updateFoodDetail() {
  const selectedId = +$('#food-choice').value;
  const food = foodsList.find((f) => f.id === selectedId);
  const detailEl = $('#food-detail');
  if (!detailEl) return;

  if (!food) {
    detailEl.textContent = 'Select a food to inspect serving size and complete nutrient breakdown.';
    return;
  }

  const micros = [];
  if (food.calcium_mg) micros.push(`Calcium: ${food.calcium_mg}mg`);
  if (food.iron_mg) micros.push(`Iron: ${food.iron_mg}mg`);
  if (food.potassium_mg) micros.push(`Potassium: ${food.potassium_mg}mg`);
  if (food.magnesium_mg) micros.push(`Magnesium: ${food.magnesium_mg}mg`);
  if (food.vitamin_c_mg) micros.push(`Vit C: ${food.vitamin_c_mg}mg`);
  if (food.vitamin_d_mcg) micros.push(`Vit D: ${food.vitamin_d_mcg}mcg`);

  detailEl.innerHTML = `
    <strong>${food.food_name}</strong> (${food.serving_description}, ${food.serving_quantity}${food.serving_unit})<br>
    <b>${food.calories} kcal</b> · Protein: ${food.protein_g}g · Carbs: ${food.carbohydrates_g}g · Fat: ${food.fat_g}g · Fiber: ${food.fiber_g ?? 0}g<br>
    <small style="color:#427755;">${micros.join(' · ')}</small>
  `;
}

function updateTemplateDetail() {
  const selectedId = +$('#template-choice').value;
  const template = templatesList.find((t) => t.id === selectedId);
  const detailEl = $('#template-detail');
  if (!detailEl) return;

  if (!template) {
    detailEl.textContent = 'Select a meal template to see included items and macronutrient sum.';
    return;
  }

  const itemsStr = template.items.map((i) => `${i.quantity}x ${i.food_name} (${i.serving_description})`).join(', ');

  detailEl.innerHTML = `
    <strong>${template.name}</strong> (${template.meal_type})<br>
    <em>${template.description || ''}</em><br>
    Total: <b>${template.total_calories} kcal</b> · ${template.total_protein_g}g Protein · ${template.total_carbohydrates_g}g Carbs · ${template.total_fat_g}g Fat<br>
    <small style="color:#427755;">Includes: ${itemsStr}</small>
  `;
}

// 3. Running Activities Loader
async function loadActivities() {
  const data = await api('/api/running/activities/today');
  const activities = data.activities || [];
  const metrics = data.metrics || {};

  $('#activity-total').textContent = `${Math.round(metrics.training_load || 0)} AU`;
  const listEl = $('#activity-list');
  if (!listEl) return;

  if (!activities.length) {
    listEl.innerHTML = '<p class="empty" style="color:var(--muted);padding:15px 0;">No running sessions logged today.</p>';
    return;
  }

  listEl.innerHTML = activities
    .map(
      (a) => `
      <div class="record">
        <span class="record-icon">↗</span>
        <div>
          <strong>${a.workout_type}</strong>
          <small>
            ${a.distance_km ? a.distance_km + ' km · ' : ''}${a.duration_minutes} min · RPE ${a.rpe}
            ${a.average_pace ? ' · ' + a.average_pace + ' min/km' : ''}
            ${a.notes ? ' · ' + a.notes : ''}
          </small>
        </div>
        <div style="text-align:right;">
          <em>${Math.round(a.training_load)} AU</em>
          <button class="delete-activity-btn" data-id="${a.id}" style="background:none;border:none;color:#ca5a50;cursor:pointer;font-size:11px;display:block;margin-top:2px;">✕ Delete</button>
        </div>
      </div>
    `
    )
    .join('');

  $$('.delete-activity-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await api(`/api/running/activities/${btn.dataset.id}`, { method: 'DELETE' });
        toast('Running activity deleted.');
        await Promise.all([loadActivities(), loadDashboard(), loadPlan()]);
      } catch (err) {
        toast(err.message);
      }
    });
  });
}

// 4. Nutrition & Meals Loader
async function loadNutrition() {
  const [nutrition, todayMeals] = await Promise.all([
    api('/api/nutrition/today'),
    api('/api/meals/today'),
  ]);

  $('#calorie-total').textContent = `${nutrition.macros.calories.consumed.toLocaleString()} kcal`;

  const mealListEl = $('#meal-list');
  if (mealListEl) {
    if (!todayMeals.length) {
      mealListEl.innerHTML = '<p style="color:var(--muted);padding:10px 0;">No foods or templates logged today.</p>';
    } else {
      mealListEl.innerHTML = todayMeals
        .map((m) => {
          const itemsStr = m.items.map((i) => `${i.quantity}x ${i.food_name}`).join(', ');
          return `
          <div class="record">
            <span class="record-icon">◒</span>
            <div>
              <strong>${m.meal_type}</strong>
              <small>${itemsStr}${m.notes ? ' · ' + m.notes : ''}</small>
            </div>
            <em>${m.calories} kcal</em>
          </div>
        `;
        })
        .join('');
    }
  }

  // Micronutrient grid
  const microEl = $('#micronutrient-grid');
  if (microEl) {
    const micros = nutrition.micronutrients || {};
    const microLabels = [
      ['Calcium', micros.calcium_mg, 'mg'],
      ['Iron', micros.iron_mg, 'mg'],
      ['Magnesium', micros.magnesium_mg, 'mg'],
      ['Potassium', micros.potassium_mg, 'mg'],
      ['Sodium', micros.sodium_mg, 'mg'],
      ['Zinc', micros.zinc_mg, 'mg'],
      ['Vitamin D', micros.vitamin_d_mcg, 'mcg'],
      ['Vitamin C', micros.vitamin_c_mg, 'mg'],
      ['Vitamin B12', micros.vitamin_b12_mcg, 'mcg'],
      ['Folate', micros.folate_mcg, 'mcg'],
    ];

    microEl.innerHTML = microLabels
      .map(([label, val, unit]) => `
        <div style="background:#f5f7f3;padding:8px 10px;border-radius:6px;border:1px solid #e7ede6;">
          <span style="color:#6e7771;display:block;font-size:10px;">${label}</span>
          <strong style="font-family:'DM Mono';color:#17231e;">${val !== null ? `${val} ${unit}` : '–'}</strong>
        </div>
      `)
      .join('');
  }
}

// 5. Hydration Loader
async function loadHydration() {
  const h = await api('/api/hydration/today');
  $('#hydration-big').innerHTML = `${(h.consumed_ml / 1000).toFixed(1)}<em>L</em>`;
  $('#water-tube-fill').style.height = `${h.percentage}%`;
  $('#water-target-label').textContent = `of ${(h.target_ml / 1000).toFixed(1)} L target`;
  $('#hydration-remaining').textContent = `${(h.remaining_ml / 1000).toFixed(1)} L`;
  $('#hydration-percentage').textContent = `${h.percentage}%`;
  $('#hydration-status').textContent = h.status;
  $('#hydration-advice').textContent = `Calculated daily fluid target: ${(h.target_ml / 1000).toFixed(1)} L based on body weight and running workload. Remaining: ${(h.remaining_ml / 1000).toFixed(1)} L.`;
}

// 6. Today's Plan & Dynamic Schedule Loader
let currentPlanData = null;
let currentNutritionData = null;
let currentProgressData = null;
let currentPlanFilter = 'all';

async function loadPlan() {
  try {
    const [planRes, nutRes, progRes] = await Promise.all([
      api('/api/plans/today'),
      api('/api/plans/today/nutrition'),
      api('/api/plans/today/progress'),
    ]);
    currentPlanData = planRes;
    currentNutritionData = nutRes;
    currentProgressData = progRes;

    const workoutEv = (planRes.events || []).find((e) => e.event_type === 'workout');
    $('#plan-title').textContent = workoutEv ? workoutEv.title : 'Personalized Running & Nutrition Schedule';
    $('#plan-subtitle').textContent = `Generated deterministically for ${currentAthlete?.name || 'Runner'} based on morning recovery biomarkers, training goals, and verified nutrition database.`;
    $('#plan-status-badge').textContent = (planRes.status || 'GENERATED').toUpperCase();
    $('#plan-date-badge').textContent = planRes.plan_date || 'TODAY';
    $('#plan-readiness-badge').textContent = planRes.readiness_score !== null && planRes.readiness_score !== undefined ? `${planRes.readiness_score} / 100` : 'Awaiting Check-in';
    $('#plan-timestamp').textContent = `Generated: ${planRes.generated_at ? planRes.generated_at.replace('T', ' ').slice(0, 16) : 'Localhost'}`;

    // Warnings
    const warnBox = $('#plan-warning-box');
    const warnText = $('#plan-warning-text');
    if (planRes.warnings && planRes.warnings.length > 0) {
      warnBox.style.display = 'block';
      warnText.textContent = planRes.warnings.join(' · ');
    } else {
      warnBox.style.display = 'none';
    }

    // Render Planned vs Actual Progress Grid
    renderPlanProgressGrid(planRes, nutRes, progRes);

    // Render Timeline Events
    renderPlanTimeline(planRes.events);

  } catch (err) {
    console.error('Failed to load daily plan:', err);
    toast(err.message);
  }
}

function renderPlanProgressGrid(plan, nut, prog) {
  const grid = $('#plan-progress-grid');
  if (!grid) return;

  const t = plan.targets || {};
  const pl = nut.planned || {};
  const c = nut.consumed || {};

  const items = [
    { label: 'CALORIES', planned: Math.round(pl.calories || 0), consumed: Math.round(c.calories || 0), target: Math.round(t.calories || 0), unit: 'kcal', color: '#27724b' },
    { label: 'PROTEIN', planned: pl.protein || 0, consumed: c.protein || 0, target: t.protein_g || 0, unit: 'g', color: '#38865b' },
    { label: 'CARBOHYDRATES', planned: pl.carbohydrates || 0, consumed: c.carbohydrates || 0, target: t.carbohydrates_g || 0, unit: 'g', color: '#e2ad45' },
    { label: 'FAT', planned: pl.fat || 0, consumed: c.fat || 0, target: t.fat_g || 0, unit: 'g', color: '#d8785c' },
    { label: 'FIBER', planned: pl.fiber || 0, consumed: c.fiber || 0, target: t.fiber_g || 0, unit: 'g', color: '#4aa4d8' },
    { label: 'HYDRATION', planned: Math.round(t.hydration_ml || 2500), consumed: Math.round(plan.events.filter(e => e.hydration && e.status === 'completed').reduce((acc, e) => acc + (e.hydration.actual_amount_ml || e.hydration.planned_amount_ml), 0)), target: Math.round(t.hydration_ml || 2500), unit: 'ml', color: '#2381b8' },
    { label: 'WORKOUT', planned: 1, consumed: plan.events.filter(e => e.workout && e.status === 'completed').length, target: 1, unit: 'session', color: '#27724b' },
  ];

  grid.innerHTML = items.map((m) => {
    const pct = m.target > 0 ? Math.min(100, Math.round((m.consumed / m.target) * 100)) : 0;
    return `
      <article class="metric-card" style="padding:14px;">
        <p>${m.label}</p>
        <div style="font-family:'DM Mono';font-size:16px;letter-spacing:-0.5px;color:var(--ink);">
          <strong>${m.consumed}</strong> <span style="font-size:11px;color:var(--muted);">consumed</span>
        </div>
        <div style="font-size:11px;color:var(--muted);margin-top:2px;">
          Planned: <b>${m.planned}</b> ${m.unit}
        </div>
        <div class="meter" style="margin-top:8px;"><i style="width:${pct}%;background:${m.color}"></i></div>
        <small style="margin-top:6px;font-size:10px;color:var(--muted);">Daily Target: ${m.target} ${m.unit} (${pct}%)</small>
      </article>
    `;
  }).join('');
}

function renderPlanTimeline(events) {
  const container = $('#schedule-timeline');
  if (!container) return;

  const filtered = (events || []).filter((e) => {
    if (currentPlanFilter === 'all') return true;
    return e.event_type === currentPlanFilter;
  });

  if (filtered.length === 0) {
    container.innerHTML = `
      <div class="panel" style="text-align:center;padding:30px;color:var(--muted);">
        <p>No events found for category: <b>${currentPlanFilter}</b></p>
      </div>
    `;
    return;
  }

  container.innerHTML = filtered.map((e) => {
    let detailsHtml = '';

    if (e.event_type === 'workout' && e.workout) {
      const w = e.workout;
      detailsHtml = `
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0;">
          <span class="chip">DURATION: <b>${w.planned_duration} min</b></span>
          ${w.planned_distance ? `<span class="chip">DISTANCE: <b>${w.planned_distance} km</b></span>` : ''}
          <span class="chip">TARGET RPE: <b>${w.target_rpe}</b></span>
          <span class="chip">TYPE: <b>${w.workout_type}</b></span>
        </div>
        <p style="font-size:12px;margin:6px 0;color:#35443c;"><b>Objective:</b> ${w.workout_objective || e.description || 'Aerobic session'}</p>
        <ul style="margin:6px 0;padding-left:18px;font-size:11px;line-height:1.7;color:#49564e;">
          <li><b>Warm-up:</b> ${w.warmup}</li>
          <li><b>Main Session:</b> ${w.main_workout}</li>
          <li><b>Cool-down:</b> ${w.cooldown}</li>
        </ul>
        ${w.actual_duration ? `<p style="font-size:11px;color:var(--green);margin-top:6px;"><b>Actual Logged:</b> ${w.actual_duration} min · ${w.actual_distance || '–'} km · RPE ${w.actual_rpe || '–'}</p>` : ''}
      `;
    } else if (e.event_type === 'meal' && e.meal) {
      const m = e.meal;
      detailsHtml = `
        <div style="display:flex;gap:8px;flex-wrap:wrap;margin:8px 0;">
          <span class="chip" style="background:#fcf9f2;border-color:#fae6c0;">CALORIES: <b>${m.planned_calories} kcal</b></span>
          <span class="chip">PROTEIN: <b>${m.planned_protein}g</b></span>
          <span class="chip">CARBS: <b>${m.planned_carbohydrates}g</b></span>
          <span class="chip">FAT: <b>${m.planned_fat}g</b></span>
          <span class="chip">FIBER: <b>${m.planned_fiber || 0}g</b></span>
        </div>
        <table class="food-table">
          <thead>
            <tr>
              <th>Predefined Food</th>
              <th>Quantity / Serving</th>
              <th>Kcal</th>
              <th>Protein</th>
              <th>Carbs</th>
              <th>Fat</th>
            </tr>
          </thead>
          <tbody>
            ${(m.items || []).map((it) => {
              const nut = it.planned_nutrients || {};
              return `
                <tr>
                  <td><b>${it.food_name}</b> <small style="color:var(--muted);">(${it.category})</small></td>
                  <td>${it.planned_quantity} × ${it.serving_unit}</td>
                  <td>${nut.calories || '–'}</td>
                  <td>${nut.protein_g ? nut.protein_g + 'g' : '–'}</td>
                  <td>${nut.carbohydrates_g ? nut.carbohydrates_g + 'g' : '–'}</td>
                  <td>${nut.fat_g ? nut.fat_g + 'g' : '–'}</td>
                </tr>
              `;
            }).join('')}
          </tbody>
        </table>
        <div style="margin-top:8px;">
          <button class="sm-btn details" data-event-id="${e.id}" data-action="view-nutrition">View Micronutrient Breakdown ↗</button>
        </div>
      `;
    } else if (e.event_type === 'hydration' && e.hydration) {
      detailsHtml = `
        <div style="display:flex;gap:8px;align-items:center;margin:8px 0;">
          <span class="chip" style="background:#f0f8fd;border-color:#c8e5f7;">RECOMMENDED FLUID: <b style="color:#2381b8;">${e.hydration.planned_amount_ml} ml</b></span>
        </div>
        <p style="font-size:11px;color:#536158;margin:4px 0;">Take <b>${e.hydration.planned_amount_ml} ml</b> water or electrolyte solution.</p>
        ${e.hydration.actual_amount_ml > 0 ? `<p style="font-size:11px;color:var(--green);"><b>Actual Recorded:</b> ${e.hydration.actual_amount_ml} ml</p>` : ''}
      `;
    } else if (e.event_type === 'recovery') {
      detailsHtml = `
        <p style="font-size:12px;margin:6px 0;color:#35443c;">${e.description || 'Active recovery protocol to accelerate metabolic recovery.'}</p>
      `;
    }

    // Actions column
    let actionsHtml = '';
    if (e.status === 'pending') {
      actionsHtml = `
        <div class="action-btn-group">
          <button class="sm-btn complete" data-event-id="${e.id}" data-action="complete">Mark Complete ✓</button>
          <button class="sm-btn skip" data-event-id="${e.id}" data-action="skip">Skip ✗</button>
          <button class="sm-btn reschedule" data-event-id="${e.id}" data-action="reschedule">Reschedule ⏱</button>
          ${e.event_type === 'meal' ? `<button class="sm-btn" data-event-id="${e.id}" data-action="replace-meal">Replace Meal ⟳</button>` : ''}
        </div>
      `;
    } else if (e.status === 'completed') {
      actionsHtml = `
        <div style="margin-top:10px;">
          <span style="color:var(--green);font-weight:800;font-size:11px;">Completed ✓</span>
          ${e.completed_at ? `<small style="display:block;color:var(--muted);font-size:10px;">${e.completed_at.slice(11, 16)}</small>` : ''}
          ${e.actual_notes ? `<small style="display:block;color:#49564e;font-size:10px;margin-top:2px;">"${e.actual_notes}"</small>` : ''}
        </div>
      `;
    } else if (e.status === 'skipped') {
      actionsHtml = `
        <div style="margin-top:10px;">
          <span style="color:#859188;font-weight:700;font-size:11px;">Skipped ✗</span>
          <button class="sm-btn" data-event-id="${e.id}" data-action="undo-skip" style="display:block;margin-top:6px;font-size:10px;">Undo Skip</button>
        </div>
      `;
    } else if (e.status === 'rescheduled') {
      actionsHtml = `
        <div class="action-btn-group">
          <button class="sm-btn complete" data-event-id="${e.id}" data-action="complete">Mark Complete ✓</button>
          <button class="sm-btn skip" data-event-id="${e.id}" data-action="skip">Skip ✗</button>
        </div>
      `;
    }

    return `
      <article class="timeline-card ${e.event_type} ${e.status}" data-id="${e.id}">
        <div>
          <div class="time-tag">${e.start_time} ${e.end_time && e.end_time !== e.start_time ? `– ${e.end_time}` : ''}</div>
          <div class="time-dur">${e.workout ? `${e.workout.planned_duration} min` : (e.event_type === 'meal' ? 'Meal slot' : (e.event_type === 'hydration' ? 'Hydration' : 'Protocol'))}</div>
          <span class="chip" style="margin-top:6px;font-size:8px;">${(e.priority || 'medium').toUpperCase()}</span>
        </div>

        <div>
          <div style="display:flex;align-items:center;gap:8px;margin-bottom:4px;">
            <span class="event-badge ${e.event_type}">${e.event_type}</span>
            <strong style="font-size:14px;color:var(--ink);">${e.title}</strong>
          </div>
          <div>${detailsHtml}</div>
          <p class="reason" style="margin-top:10px;padding-top:8px;border-top:1px solid #edf0ec;font-size:11px;color:#5a6860;line-height:1.5;">
            <b>Why this was scheduled:</b> ${e.reason}
          </p>
        </div>

        <div style="text-align:right;">
          <span class="status-chip ${e.status}">${e.status}</span>
          ${actionsHtml}
        </div>
      </article>
    `;
  }).join('');
}


// 7. Analytics Loader
async function loadAnalytics() {
  const data = await api(`/api/analytics/overview?days=${analyticsDays}`);
  const readinessList = data.readiness || [];
  const running = data.running || {};
  const metrics = running.metrics || {};
  const volumeTrends = running.volume_trends || {};

  $('#analytics-period-title').textContent = `Last ${analyticsDays} Days Trend`;

  if (readinessList.length) {
    const avg = Math.round(readinessList.reduce((acc, r) => acc + (r.value || 0), 0) / readinessList.length);
    $('#readiness-average').textContent = avg;
  } else {
    $('#readiness-average').textContent = '–';
  }

  drawLineChart('#analytics-chart', readinessList);

  const insightsEl = $('#analytics-insights');
  if (insightsEl) {
    const items = [];
    if (readinessList.length) {
      items.push(`<b>${readinessList.length} daily check-ins</b> recorded in MySQL for this period.`);
    } else {
      items.push('<b>No check-ins yet</b> for this period. Daily check-ins build your readiness trend.');
    }

    if (metrics.distance_km > 0) {
      items.push(`<b>${metrics.distance_km} km</b> total running volume across <b>${metrics.count} sessions</b>.`);
      items.push(`<b>${Math.round(metrics.training_load)} AU</b> cumulative training load.`);
      if (metrics.average_pace_min_per_km) {
        items.push(`<b>${metrics.average_pace_min_per_km} min/km</b> overall average pace.`);
      }
    } else {
      items.push('<b>No running distance logged yet</b> for this period.');
    }

    if (volumeTrends.volume_7d_km !== undefined) {
      items.push(`7-day volume: <b>${volumeTrends.volume_7d_km} km</b> · 14-day volume: <b>${volumeTrends.volume_14d_km} km</b>.`);
    }

    insightsEl.innerHTML = items.map((t) => `<div class="insight">${t}</div>`).join('');
  }

  latestAnalyticsData = data;
  renderPerformanceView();
}

// Master Boot Function
async function boot() {
  try {
    // Check localStorage for saved session token
    const savedToken = localStorage.getItem('athletefit_token');
    if (savedToken) {
      token = savedToken;
      try {
        currentAthlete = await api('/api/athlete/me');
        const healthStatus = await api('/api/health/profile').catch(() => null);

        updateUserUIHeaders();

        if (healthStatus && !healthStatus.is_profile_completed) {
          showPage('setup');
          toast('Please complete your health profile setup.');
          return;
        }

        // Load all dashboard components
        await refreshAllData();
        showPage('dashboard');
        toast(`Welcome back, ${currentAthlete.name.split(' ')[0]}.`);
        return;
      } catch (authErr) {
        // Token expired or invalid
        token = null;
        localStorage.removeItem('athletefit_token');
      }
    }

    // Default to login page if no valid session
    showPage('login');
  } catch (err) {
    console.error('Boot error:', err);
    showPage('login');
  }
}

function updateUserUIHeaders() {
  if (!currentAthlete) return;
  $('#sidebar-name').textContent = currentAthlete.name;
  $('#sidebar-sport').textContent = `${currentAthlete.sport} · ${currentAthlete.running_event || 'Endurance'}`;
  $('#top-name').textContent = currentAthlete.name.split(' ')[0];
  const initials = currentAthlete.name.split(' ').map((n) => n[0]).join('').slice(0, 2);
  $('#sidebar-avatar').textContent = initials;
  $('#top-avatar').textContent = initials;
  $('#page-title').textContent = `Good morning, ${currentAthlete.name.split(' ')[0]}.`;
}

async function refreshAllData() {
  await Promise.all([
    loadDashboard(),
    loadFoodsAndTemplates(),
    loadActivities(),
    loadNutrition(),
    loadHydration(),
    loadPlan(),
    loadAnalytics(),
  ]);
}

// Wire Event Listeners
function setupEvents() {
  // Navigation
  $$('[data-page], [data-go]').forEach((el) => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      showPage(el.dataset.page || el.dataset.go);
    });
  });

  $('.menu-btn')?.addEventListener('click', () => $('.sidebar').classList.toggle('open'));

  $('#refresh-data')?.addEventListener('click', async () => {
    toast('Refreshing local data from MySQL...');
    await Promise.all([
      loadDashboard(),
      loadActivities(),
      loadNutrition(),
      loadHydration(),
      loadPlan(),
      loadAnalytics(),
    ]);
  });

  // Date Header
  $('#today-date').textContent = new Intl.DateTimeFormat('en-GB', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
    year: 'numeric',
  })
    .format(new Date())
    .toUpperCase();

  // Check-in Sliders Live Output
  $('#checkin-form')?.addEventListener('input', (e) => {
    if (e.target.type === 'range') {
      const outputs = {
        sleepHours: 'sleep-output',
        sleepQuality: 'sleepquality-output',
        energy: 'energy-output',
        motivation: 'motivation-output',
        stress: 'stress-output',
        soreness: 'soreness-output',
      };
      const outId = outputs[e.target.name];
      if (outId) {
        $(`#${outId}`).textContent = `${e.target.value}${e.target.name === 'sleepHours' ? ' hrs' : ' / 10'}`;
      }
    }
  });

  // Check-in Submit Form
  $('#checkin-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.target));
    const payload = {
      mood: +data.mood,
      sleep_hours: +data.sleepHours,
      sleep_quality: +data.sleepQuality,
      recovery: +data.recovery,
      energy: +data.energy,
      motivation: +data.motivation || 5,
      stress: +data.stress,
      soreness: +data.soreness,
      pain: +data.pain,
      rest_requirement: +data.rest,
      fatigue: 0,
      injury: +data.pain >= 2,
    };

    try {
      const res = await api('/api/checkins', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      toast(`Check-in saved to MySQL. Readiness: ${res.readiness.score}/100 (${res.readiness.category})`);
      await Promise.all([loadDashboard(), loadPlan(), loadAnalytics()]);
      showPage('dashboard');
    } catch (err) {
      toast(err.message);
    }
  });

  // Running Activity Submit Form
  $('#activity-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.target));
    const payload = {
      workout_type: data.type,
      duration_minutes: +data.duration,
      rpe: +data.rpe,
      distance_km: data.distance ? +data.distance : null,
      calories_burned: data.calories ? +data.calories : null,
      notes: data.notes || null,
    };

    try {
      const res = await api('/api/running/activities', {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      const paceInfo = res.average_pace ? ` · Pace: ${res.average_pace} min/km` : '';
      toast(`Running session saved. Load: ${res.training_load} AU${paceInfo}`);
      e.target.reset();
      await Promise.all([loadActivities(), loadDashboard(), loadPlan(), loadAnalytics()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Food Search & Selection
  $('#food-search')?.addEventListener('input', async (e) => {
    try {
      await loadFoodsAndTemplates(e.target.value.trim());
    } catch (err) {
      toast(err.message);
    }
  });

  $('#food-choice')?.addEventListener('change', updateFoodDetail);
  $('#template-choice')?.addEventListener('change', updateTemplateDetail);

  // Tab switcher in Food & Nutrition page
  $('#tab-food-btn')?.addEventListener('click', () => {
    $('#meal-form').style.display = 'block';
    $('#template-log-form').style.display = 'none';
    $('#tab-food-btn').style.background = '#e7f3e8';
    $('#tab-food-btn').style.borderColor = 'var(--green)';
    $('#tab-template-btn').style.background = '';
    $('#tab-template-btn').style.borderColor = '';
  });

  $('#tab-template-btn')?.addEventListener('click', () => {
    $('#meal-form').style.display = 'none';
    $('#template-log-form').style.display = 'block';
    $('#tab-template-btn').style.background = '#e7f3e8';
    $('#tab-template-btn').style.borderColor = 'var(--green)';
    $('#tab-food-btn').style.background = '';
    $('#tab-food-btn').style.borderColor = '';
  });

  // Single Food Meal Log Submit
  $('#meal-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const data = Object.fromEntries(new FormData(e.target));
    if (!data.foodId) {
      toast('Please select a verified food from the dropdown.');
      return;
    }

    try {
      await api('/api/meals', {
        method: 'POST',
        body: JSON.stringify({
          meal_type: data.mealType,
          items: [{ food_id: +data.foodId, quantity: +data.servings, serving_multiplier: 1.0 }],
        }),
      });
      toast('Verified food logged to MySQL.');
      await Promise.all([loadNutrition(), loadDashboard(), loadPlan()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Predefined Template Meal Log Submit
  $('#template-log-form')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const templateId = +$('#template-choice').value;
    if (!templateId) {
      toast('Please select a running meal template.');
      return;
    }

    try {
      const res = await api(`/api/meals/template/log?template_id=${templateId}`, { method: 'POST' });
      toast(`Logged template: ${res.template_name}`);
      await Promise.all([loadNutrition(), loadDashboard(), loadPlan()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Hydration Quick Buttons
  $$('[data-water]').forEach((btn) => {
    btn.addEventListener('click', async () => {
      try {
        await api('/api/hydration', {
          method: 'POST',
          body: JSON.stringify({ amount_ml: +btn.dataset.water }),
        });
        toast(`Added ${btn.dataset.water} ml water.`);
        await Promise.all([loadHydration(), loadDashboard()]);
      } catch (err) {
        toast(err.message);
      }
    });
  });

  // Custom Hydration Form
  $('#custom-water')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const amount = +new FormData(e.target).get('amount');
    if (!amount || amount <= 0) return;

    try {
      await api('/api/hydration', {
        method: 'POST',
        body: JSON.stringify({ amount_ml: amount }),
      });
      e.target.reset();
      toast(`Added ${amount} ml water.`);
      await Promise.all([loadHydration(), loadDashboard()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Analytics Period Switcher
  $$('.period-btn').forEach((btn) => {
    btn.addEventListener('click', async () => {
      $$('.period-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      analyticsDays = +btn.dataset.days;
      await loadAnalytics();
    });
  });

  // Performance Metric Switcher
  $$('.perf-metric-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      $$('.perf-metric-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      performanceMetric = btn.dataset.metric;
      renderPerformanceView();
    });
  });

  // Today's Plan Actions
  $('#btn-generate-plan')?.addEventListener('click', async () => {
    try {
      toast('Generating daily schedule from athlete inputs...');
      await api('/api/plans/generate', {
        method: 'POST',
        body: JSON.stringify({ force_replace: true }),
      });
      toast("Today's schedule generated successfully!");
      await Promise.all([loadPlan(), loadDashboard()]);
    } catch (err) {
      toast(err.message);
    }
  });

  $('#btn-regenerate-plan')?.addEventListener('click', async () => {
    try {
      toast('Regenerating remaining schedule...');
      await api('/api/plans/regenerate', { method: 'POST' });
      toast('Remaining schedule regenerated!');
      await Promise.all([loadPlan(), loadDashboard()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Timeline Filter Bar
  $$('#plan-filter-bar .filter-btn').forEach((btn) => {
    btn.addEventListener('click', () => {
      $$('#plan-filter-bar .filter-btn').forEach((b) => b.classList.remove('active'));
      btn.classList.add('active');
      currentPlanFilter = btn.dataset.filter;
      if (currentPlanData) {
        renderPlanTimeline(currentPlanData.events);
      }
    });
  });

  // Timeline Action Buttons Click Delegation
  $('#schedule-timeline')?.addEventListener('click', async (e) => {
    const btn = e.target.closest('button[data-action]');
    if (!btn) return;
    const action = btn.dataset.action;
    const eventId = +btn.dataset.eventId;
    const eventObj = (currentPlanData?.events || []).find((ev) => ev.id === eventId);
    if (!eventObj) return;

    if (action === 'complete') {
      openCompleteModal(eventObj);
    } else if (action === 'skip') {
      try {
        await api(`/api/plans/events/${eventId}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: 'skipped' }),
        });
        toast('Event marked as skipped.');
        await Promise.all([loadPlan(), loadDashboard()]);
      } catch (err) {
        toast(err.message);
      }
    } else if (action === 'undo-skip') {
      try {
        await api(`/api/plans/events/${eventId}`, {
          method: 'PATCH',
          body: JSON.stringify({ status: 'pending' }),
        });
        toast('Event restored to pending.');
        await Promise.all([loadPlan(), loadDashboard()]);
      } catch (err) {
        toast(err.message);
      }
    } else if (action === 'reschedule') {
      openRescheduleModal(eventObj);
    } else if (action === 'view-nutrition') {
      openNutritionModal(eventObj);
    } else if (action === 'replace-meal') {
      promptReplaceMeal(eventObj);
    }
  });

  // Modal Complete Event Submit
  $('#form-complete-event')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const eventId = +fd.get('eventId');
    const eventType = fd.get('eventType');

    const payload = {
      notes: fd.get('notes') || null,
    };

    if (eventType === 'workout') {
      if (fd.get('actualDuration')) payload.actual_duration = +fd.get('actualDuration');
      if (fd.get('actualDistance')) payload.actual_distance = +fd.get('actualDistance');
      if (fd.get('actualRpe')) payload.actual_rpe = +fd.get('actualRpe');
    } else if (eventType === 'meal') {
      if (fd.get('actualCalories')) payload.actual_calories = +fd.get('actualCalories');
      if (fd.get('actualProtein')) payload.actual_protein = +fd.get('actualProtein');
      if (fd.get('actualCarbs')) payload.actual_carbohydrates = +fd.get('actualCarbs');
      if (fd.get('actualFat')) payload.actual_fat = +fd.get('actualFat');
    } else if (eventType === 'hydration') {
      if (fd.get('actualAmountMl')) payload.actual_amount_ml = +fd.get('actualAmountMl');
    }

    try {
      await api(`/api/plans/events/${eventId}/complete`, {
        method: 'POST',
        body: JSON.stringify(payload),
      });
      $('#modal-complete').style.display = 'none';
      toast('Event marked complete and logged to MySQL.');
      await Promise.all([loadPlan(), loadDashboard(), loadHydration(), loadNutrition(), loadActivities()]);
    } catch (err) {
      toast(err.message);
    }
  });

  // Modal Reschedule Submit
  $('#form-reschedule-event')?.addEventListener('submit', async (e) => {
    e.preventDefault();
    const fd = new FormData(e.target);
    const eventId = +fd.get('eventId');
    const startTime = fd.get('startTime');
    const endTime = fd.get('endTime');
    const notes = fd.get('notes');

    try {
      await api(`/api/plans/events/${eventId}`, {
        method: 'PATCH',
        body: JSON.stringify({
          start_time: startTime,
          end_time: endTime,
          actual_notes: notes ? `Rescheduled: ${notes}` : null,
          status: 'rescheduled',
        }),
      });
      $('#modal-reschedule').style.display = 'none';
      toast('Event rescheduled successfully.');
      await loadPlan();
    } catch (err) {
      toast(err.message);
    }
  });

  // Modal Close Listeners
  $('#modal-complete-close')?.addEventListener('click', () => { $('#modal-complete').style.display = 'none'; });
  $('#modal-complete-cancel')?.addEventListener('click', () => { $('#modal-complete').style.display = 'none'; });
  $('#modal-reschedule-close')?.addEventListener('click', () => { $('#modal-reschedule').style.display = 'none'; });
  $('#modal-reschedule-cancel')?.addEventListener('click', () => { $('#modal-reschedule').style.display = 'none'; });
  $('#modal-nutrition-close')?.addEventListener('click', () => { $('#modal-nutrition').style.display = 'none'; });
  $('#modal-nutrition-dismiss')?.addEventListener('click', () => { $('#modal-nutrition').style.display = 'none'; });
}

function openCompleteModal(eventObj) {
  const modal = $('#modal-complete');
  if (!modal) return;
  $('#complete-event-id').value = eventObj.id;
  $('#complete-event-type').value = eventObj.event_type;
  $('#modal-complete-title').textContent = `Complete: ${eventObj.title}`;

  const fieldsEl = $('#modal-complete-dynamic-fields');
  if (eventObj.event_type === 'workout' && eventObj.workout) {
    const w = eventObj.workout;
    fieldsEl.innerHTML = `
      <div class="input-row">
        <label>Actual duration (minutes)
          <input type="number" name="actualDuration" value="${w.planned_duration}" min="1" max="300" required>
        </label>
        <label>Actual distance (km)
          <input type="number" name="actualDistance" value="${w.planned_distance || ''}" step="0.1" min="0" max="100">
        </label>
      </div>
      <label>Actual Effort (RPE 1-10)
        <input type="range" name="actualRpe" min="1" max="10" value="${parseInt(w.target_rpe) || 5}" oninput="this.nextElementSibling.value=this.value">
        <output style="font-weight:800;color:var(--green);font-family:'DM Mono';margin-top:4px;display:block;">${parseInt(w.target_rpe) || 5}</output>
      </label>
    `;
  } else if (eventObj.event_type === 'meal' && eventObj.meal) {
    const m = eventObj.meal;
    fieldsEl.innerHTML = `
      <p class="form-hint">Confirm or adjust consumed nutrition for this meal:</p>
      <div class="input-row">
        <label>Calories (kcal)
          <input type="number" name="actualCalories" value="${Math.round(m.planned_calories)}" step="1" required>
        </label>
        <label>Protein (g)
          <input type="number" name="actualProtein" value="${m.planned_protein}" step="0.5" required>
        </label>
      </div>
      <div class="input-row">
        <label>Carbohydrates (g)
          <input type="number" name="actualCarbs" value="${m.planned_carbohydrates}" step="0.5" required>
        </label>
        <label>Fat (g)
          <input type="number" name="actualFat" value="${m.planned_fat}" step="0.5" required>
        </label>
      </div>
    `;
  } else if (eventObj.event_type === 'hydration' && eventObj.hydration) {
    const h = eventObj.hydration;
    fieldsEl.innerHTML = `
      <label>Actual fluid consumed (ml)
        <input type="number" name="actualAmountMl" value="${h.planned_amount_ml}" step="25" min="25" max="3000" required>
      </label>
    `;
  } else {
    fieldsEl.innerHTML = `<p class="form-hint">Confirm completion of recovery protocol: ${eventObj.title}</p>`;
  }

  modal.style.display = 'flex';
}

function openRescheduleModal(eventObj) {
  const modal = $('#modal-reschedule');
  if (!modal) return;
  $('#reschedule-event-id').value = eventObj.id;
  $('#modal-reschedule-title').textContent = `Reschedule: ${eventObj.title}`;
  $('#reschedule-start-time').value = eventObj.start_time;
  $('#reschedule-end-time').value = eventObj.end_time || eventObj.start_time;
  modal.style.display = 'flex';
}

function openNutritionModal(eventObj) {
  const modal = $('#modal-nutrition');
  if (!modal || !eventObj.meal) return;
  const m = eventObj.meal;
  $('#modal-nutrition-title').textContent = `Nutritional Breakdown: ${m.meal_type}`;

  const microAgg = {
    'Calcium (mg)': 0,
    'Iron (mg)': 0,
    'Magnesium (mg)': 0,
    'Potassium (mg)': 0,
    'Sodium (mg)': 0,
    'Zinc (mg)': 0,
    'Vitamin D (mcg)': 0,
    'Vitamin C (mg)': 0,
    'Vitamin B12 (mcg)': 0,
    'Folate (mcg)': 0,
  };

  const keyMap = {
    'calcium_mg': 'Calcium (mg)',
    'iron_mg': 'Iron (mg)',
    'magnesium_mg': 'Magnesium (mg)',
    'potassium_mg': 'Potassium (mg)',
    'sodium_mg': 'Sodium (mg)',
    'zinc_mg': 'Zinc (mg)',
    'vitamin_d_mcg': 'Vitamin D (mcg)',
    'vitamin_c_mg': 'Vitamin C (mg)',
    'vitamin_b12_mcg': 'Vitamin B12 (mcg)',
    'folate_mcg': 'Folate (mcg)',
  };

  (m.items || []).forEach((it) => {
    const nuts = it.planned_nutrients || {};
    for (const [k, label] of Object.entries(keyMap)) {
      if (nuts[k] !== null && nuts[k] !== undefined) {
        microAgg[label] = +(microAgg[label] + nuts[k]).toFixed(2);
      }
    }
  });

  $('#modal-nutrition-content').innerHTML = `
    <div style="background:#f5f8f5;padding:12px;border-radius:8px;margin-bottom:14px;border:1px solid #e2ebe2;">
      <h4 style="margin:0 0 6px;color:var(--green);">Macronutrients</h4>
      <div style="display:flex;gap:15px;flex-wrap:wrap;font-family:'DM Mono';font-size:12px;">
        <span>Calories: <b>${m.planned_calories} kcal</b></span>
        <span>Protein: <b>${m.planned_protein}g</b></span>
        <span>Carbohydrates: <b>${m.planned_carbohydrates}g</b></span>
        <span>Fat: <b>${m.planned_fat}g</b></span>
        <span>Fiber: <b>${m.planned_fiber || 0}g</b></span>
      </div>
    </div>
    <h4 style="margin:12px 0 6px;">Key Micronutrients & Electrolytes (from MySQL)</h4>
    <div style="display:grid;grid-template-columns:repeat(2,1fr);gap:8px;font-size:11px;">
      ${Object.entries(microAgg).map(([lbl, val]) => `
        <div style="background:#fff;border:1px solid #edf0ec;padding:8px 10px;border-radius:6px;display:flex;justify-content:space-between;">
          <span style="color:var(--muted);">${lbl}</span>
          <b style="font-family:'DM Mono';color:var(--ink);">${val > 0 ? val : '–'}</b>
        </div>
      `).join('')}
    </div>
  `;

  modal.style.display = 'flex';
}

async function promptReplaceMeal(eventObj) {
  if (!templatesList.length) {
    await loadFoodsAndTemplates();
  }
  const templateNames = templatesList.map((t, idx) => `${idx + 1}. ${t.name} (${t.meal_type})`).join('\n');
  const pick = prompt(`Select an alternative predefined meal template for "${eventObj.title}":\n\n${templateNames}\n\nEnter number (1-${templatesList.length}):`);
  const num = parseInt(pick);
  if (!num || num < 1 || num > templatesList.length) return;

  const chosen = templatesList[num - 1];
  try {
    toast(`Replacing meal with "${chosen.name}"...`);
    // Update event title and notes
    await api(`/api/plans/events/${eventObj.id}`, {
      method: 'PATCH',
      body: JSON.stringify({
        actual_notes: `Substituted with predefined template: ${chosen.name}`,
      }),
    });
    toast(`Substituted with "${chosen.name}". Regenerating remaining balance...`);
    await api('/api/plans/regenerate', { method: 'POST' });
    await loadPlan();
  } catch (err) {
    toast(err.message);
  }
}

// ==========================================
// AUTHENTICATION & SESSION MANAGEMENT
// ==========================================

function handleLogout() {
  api('/api/auth/logout', { method: 'POST' }).catch(() => {});
  token = null;
  currentAthlete = null;
  localStorage.removeItem('athletefit_token');
  toast('Signed out successfully.');
  showPage('login');
}

// Login Form Submit
function initAuthHandlers() {
  const loginForm = $('#login-form');
  const loginErr = $('#login-error');
  if (loginForm) {
    loginForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      loginErr.style.display = 'none';
      const email = $('#login-email').value.trim();
      const password = $('#login-password').value;

      try {
        const res = await api('/api/auth/login', {
          method: 'POST',
          body: JSON.stringify({ email, password }),
        });

        token = res.token;
        localStorage.setItem('athletefit_token', token);
        currentAthlete = await api('/api/athlete/me');
        updateUserUIHeaders();

        if (!res.is_profile_completed) {
          showPage('setup');
          toast('Please complete your athlete health profile.');
        } else {
          await refreshAllData();
          showPage('dashboard');
          toast(`Logged in as ${currentAthlete.name}.`);
        }
      } catch (err) {
        loginErr.textContent = err.message || 'Login failed. Please check credentials.';
        loginErr.style.display = 'block';
      }
    });
  }

  // Quick Demo Login Button
  $('#quick-demo-login-btn')?.addEventListener('click', async () => {
    $('#login-email').value = 'demo@athletefit.local';
    $('#login-password').value = 'athletefit-demo';
    $('#login-form').dispatchEvent(new Event('submit'));
  });

  // Registration Form Submit
  const regForm = $('#register-form');
  const regErr = $('#register-error');
  if (regForm) {
    regForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      regErr.style.display = 'none';

      const name = $('#reg-name').value.trim();
      const email = $('#reg-email').value.trim();
      const password = $('#reg-password').value;
      const confirm_password = $('#reg-confirm-password').value;
      const terms = $('#reg-terms').checked;
      const privacy = $('#reg-privacy').checked;

      if (password !== confirm_password) {
        regErr.textContent = 'Passwords do not match.';
        regErr.style.display = 'block';
        return;
      }
      if (password.length < 6) {
        regErr.textContent = 'Password must be at least 6 characters.';
        regErr.style.display = 'block';
        return;
      }
      if (!terms || !privacy) {
        regErr.textContent = 'You must accept the Terms of Service and Privacy Policy to register.';
        regErr.style.display = 'block';
        return;
      }

      try {
        const res = await api('/api/auth/register', {
          method: 'POST',
          body: JSON.stringify({
            name,
            email,
            password,
            confirm_password,
            terms_accepted: terms,
            privacy_accepted: privacy,
          }),
        });

        token = res.token;
        localStorage.setItem('athletefit_token', token);
        currentAthlete = await api('/api/athlete/me');
        updateUserUIHeaders();

        toast('Account created successfully! Let\'s setup your health profile.');
        showPage('setup');
        // Pre-fill name in setup
        if ($('#setup-dob')) {
          // Reset wizard to step 1
          setWizardStep(1);
        }
      } catch (err) {
        regErr.textContent = err.message || 'Registration failed.';
        regErr.style.display = 'block';
      }
    });
  }

  // Switch between Login and Register
  $('#link-to-register')?.addEventListener('click', (e) => {
    e.preventDefault();
    showPage('register');
  });
  $('#link-to-login')?.addEventListener('click', (e) => {
    e.preventDefault();
    showPage('login');
  });

  // Logout Buttons
  $('#logout-btn')?.addEventListener('click', handleLogout);
  $('#top-logout-btn')?.addEventListener('click', handleLogout);

  // Top profile button trigger
  $('#top-profile-trigger')?.addEventListener('click', () => showPage('profile'));
}


// ==========================================
// MULTI-SECTION HEALTH SETUP WIZARD
// ==========================================

let currentWizardStep = 1;
const TOTAL_WIZARD_STEPS = 6;

function setWizardStep(stepNum) {
  currentWizardStep = Math.max(1, Math.min(TOTAL_WIZARD_STEPS, stepNum));

  // Indicators
  $$('.wizard-step-indicator').forEach((ind) => {
    const s = parseInt(ind.dataset.step);
    ind.classList.toggle('active', s === currentWizardStep);
    ind.classList.toggle('completed', s < currentWizardStep);
  });

  // Panes
  $$('.wizard-pane').forEach((p, idx) => {
    p.classList.toggle('active', idx + 1 === currentWizardStep);
  });

  // Buttons
  $('#wizard-prev-btn').style.display = currentWizardStep > 1 ? 'inline-block' : 'none';
  $('#wizard-next-btn').style.display = currentWizardStep < TOTAL_WIZARD_STEPS ? 'inline-block' : 'none';
  $('#wizard-submit-btn').style.display = currentWizardStep === TOTAL_WIZARD_STEPS ? 'inline-block' : 'none';
  $('#wizard-skip-optional-btn').style.display = (currentWizardStep === 2 || currentWizardStep === 3) ? 'inline-block' : 'none';

  window.scrollTo({ top: 120, behavior: 'smooth' });
}

function initHealthSetupWizard() {
  $$('.wizard-step-indicator').forEach((ind) => {
    ind.addEventListener('click', () => {
      const step = parseInt(ind.dataset.step);
      setWizardStep(step);
    });
  });

  $('#wizard-prev-btn')?.addEventListener('click', () => setWizardStep(currentWizardStep - 1));
  $('#wizard-next-btn')?.addEventListener('click', () => {
    // Validate current pane before proceeding
    if (currentWizardStep === 1) {
      const wt = parseFloat($('#setup-weight').value);
      const ht = parseFloat($('#setup-height').value);
      if (!wt || wt <= 0) {
        toast('Please enter your current body weight in kg.');
        return;
      }
      if (!ht || ht <= 0) {
        toast('Please enter your height in cm.');
        return;
      }
    }
    setWizardStep(currentWizardStep + 1);
  });

  $('#wizard-skip-optional-btn')?.addEventListener('click', () => {
    setWizardStep(currentWizardStep + 1);
  });

  // Goal checkboxes selection styling
  $$('.goal-checkbox-card').forEach((card) => {
    const cb = card.querySelector('input[type="checkbox"]');
    if (cb) {
      card.addEventListener('click', (e) => {
        if (e.target !== cb) cb.checked = !cb.checked;
        card.classList.toggle('selected', cb.checked);
      });
    }
  });

  // Full Setup Form Submit
  const setupForm = $('#health-setup-form');
  const setupErr = $('#setup-error');
  if (setupForm) {
    setupForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      setupErr.style.display = 'none';

      const formData = new FormData(setupForm);
      const goals = [];
      $$('input[name="fitness_goals[]"]:checked').forEach((c) => goals.push(c.value));

      const payload = {
        date_of_birth: formData.get('date_of_birth') || null,
        age: formData.get('age') ? parseInt(formData.get('age')) : null,
        gender: formData.get('gender') || null,
        height_cm: formData.get('height_cm') ? parseFloat(formData.get('height_cm')) : null,
        weight_kg: formData.get('weight_kg') ? parseFloat(formData.get('weight_kg')) : 70.0,
        sport: 'Running',
        running_event: formData.get('running_event') || '10K',
        training_experience: formData.get('training_experience') || 'intermediate',
        training_level: formData.get('training_level') || 'competitive',
        playing_position: formData.get('playing_position') || null,

        body_fat_percentage: formData.get('body_fat_percentage') ? parseFloat(formData.get('body_fat_percentage')) : null,
        lean_body_mass_kg: formData.get('lean_body_mass_kg') ? parseFloat(formData.get('lean_body_mass_kg')) : null,
        waist_circumference_cm: formData.get('waist_circumference_cm') ? parseFloat(formData.get('waist_circumference_cm')) : null,
        other_measurements: formData.get('other_measurements') || null,

        existing_injuries: formData.get('existing_injuries') || null,
        injury_affected_area: formData.get('injury_affected_area') || null,
        injury_status: formData.get('injury_status') || null,
        injury_date: formData.get('injury_date') || null,
        exercise_restrictions: formData.get('exercise_restrictions') || null,
        has_activity_restrictions: $('#setup-has-restrictions')?.checked || false,
        current_pain_limitations: formData.get('current_pain_limitations') || null,
        medical_conditions: formData.get('medical_conditions') || null,
        medications: formData.get('medications') || null,
        emergency_contact: formData.get('emergency_contact') || null,

        baseline_sleep_hours: formData.get('baseline_sleep_hours') ? parseFloat(formData.get('baseline_sleep_hours')) : 7.5,
        baseline_sleep_quality: formData.get('baseline_sleep_quality') ? parseInt(formData.get('baseline_sleep_quality')) : 8,
        baseline_recovery_level: formData.get('baseline_recovery_level') ? parseInt(formData.get('baseline_recovery_level')) : 3,
        baseline_fatigue_level: formData.get('baseline_fatigue_level') ? parseInt(formData.get('baseline_fatigue_level')) : 3,
        baseline_muscle_soreness: formData.get('baseline_muscle_soreness') ? parseInt(formData.get('baseline_muscle_soreness')) : 2,
        baseline_stress_level: formData.get('baseline_stress_level') ? parseInt(formData.get('baseline_stress_level')) : 3,

        fitness_goals: goals,
        fitness_goal_details: formData.get('fitness_goal_details') || null,

        dietary_preference: formData.get('dietary_preference') || 'vegetarian',
        food_allergies: formData.get('food_allergies') || null,
        food_intolerances: formData.get('food_intolerances') || null,
        dietary_restrictions: formData.get('dietary_restrictions') || null,

        consent_health_data: $('#consent-health')?.checked ?? true,
        consent_fitness_tracking: $('#consent-tracking')?.checked ?? true,
      };

      try {
        toast('Saving health profile and calculating metabolic baselines...');
        await api('/api/health/setup', {
          method: 'POST',
          body: JSON.stringify(payload),
        });

        toast('Health profile saved! Welcome to your dashboard.');
        await refreshAllData();
        showPage('dashboard');
      } catch (err) {
        setupErr.textContent = err.message || 'Failed to save health profile.';
        setupErr.style.display = 'block';
        window.scrollTo({ top: 100, behavior: 'smooth' });
      }
    });
  }
}


// ==========================================
// HEALTH PROFILE VIEW & SECTION EDITING
// ==========================================

let cachedHealthProfile = null;

async function loadHealthProfile() {
  try {
    const hp = await api('/api/health/profile');
    cachedHealthProfile = hp;

    $('#profile-heading-name').textContent = `${hp.name}'s Health Profile`;

    // 1. Basic Information
    $('#profile-display-basic').innerHTML = `
      <div class="profile-field-item"><label>Full Name</label><div class="val">${hp.name}</div></div>
      <div class="profile-field-item"><label>Registered Email</label><div class="val">${hp.email}</div></div>
      <div class="profile-field-item"><label>Date of Birth</label><div class="val ${hp.date_of_birth ? '' : 'empty'}">${hp.date_of_birth || 'Not specified'}</div></div>
      <div class="profile-field-item"><label>Age</label><div class="val ${hp.age ? '' : 'empty'}">${hp.age ? hp.age + ' yrs' : 'Not specified'}</div></div>
      <div class="profile-field-item"><label>Gender</label><div class="val">${hp.gender || 'Prefer not to say'}</div></div>
      <div class="profile-field-item"><label>Height</label><div class="val ${hp.height_cm ? '' : 'empty'}">${hp.height_cm ? hp.height_cm + ' cm' : 'Not recorded'}</div></div>
      <div class="profile-field-item"><label>Body Weight</label><div class="val"><b>${hp.weight_kg} kg</b></div></div>
      <div class="profile-field-item"><label>Sport & Event</label><div class="val">${hp.sport} · ${hp.running_event || 'Endurance'}</div></div>
      <div class="profile-field-item"><label>Experience Level</label><div class="val">${hp.training_experience || 'Intermediate'}</div></div>
      <div class="profile-field-item"><label>Training Level</label><div class="val">${hp.training_level || 'Competitive'}</div></div>
      <div class="profile-field-item"><label>Position / Role</label><div class="val ${hp.playing_position ? '' : 'empty'}">${hp.playing_position || 'None'}</div></div>
    `;

    // 2. Body Composition & Estimates
    $('#profile-display-body').innerHTML = `
      <div class="profile-field-item">
        <label>Calculated BMI (Estimate)</label>
        <div class="val" style="color:var(--green);font-size:15px;">
          <b>${hp.calculated_bmi !== null ? hp.calculated_bmi : '–'}</b>
          ${hp.calculated_bmi_category ? `<small style="font-size:11px;color:var(--muted);">(${hp.calculated_bmi_category})</small>` : ''}
        </div>
      </div>
      <div class="profile-field-item">
        <label>Estimated Basal Metabolic Rate (BMR)</label>
        <div class="val"><b>${hp.calculated_bmr_estimate ? Math.round(hp.calculated_bmr_estimate) + ' kcal/day' : '–'}</b></div>
      </div>
      <div class="profile-field-item">
        <label>Body Fat Percentage</label>
        <div class="val ${hp.body_fat_percentage ? '' : 'empty'}">${hp.body_fat_percentage ? hp.body_fat_percentage + '%' : 'Not measured (optional)'}</div>
      </div>
      <div class="profile-field-item">
        <label>Lean Body Mass</label>
        <div class="val ${hp.lean_body_mass_kg ? '' : 'empty'}">${hp.lean_body_mass_kg ? hp.lean_body_mass_kg + ' kg' : 'Not measured (optional)'}</div>
      </div>
      <div class="profile-field-item">
        <label>Waist Circumference</label>
        <div class="val ${hp.waist_circumference_cm ? '' : 'empty'}">${hp.waist_circumference_cm ? hp.waist_circumference_cm + ' cm' : 'Not measured (optional)'}</div>
      </div>
      <div class="profile-field-item">
        <label>Other Body Measurements</label>
        <div class="val ${hp.other_measurements ? '' : 'empty'}">${hp.other_measurements || 'None on file'}</div>
      </div>
    `;

    // 3. Medical & Safety
    $('#profile-display-medical').innerHTML = `
      <div class="profile-field-item"><label>Existing Injuries</label><div class="val ${hp.existing_injuries ? '' : 'empty'}">${hp.existing_injuries || 'No injuries reported'}</div></div>
      <div class="profile-field-item"><label>Affected Body Area</label><div class="val ${hp.injury_affected_area ? '' : 'empty'}">${hp.injury_affected_area || 'None'}</div></div>
      <div class="profile-field-item"><label>Injury Status</label><div class="val">${hp.injury_status || 'None'}</div></div>
      <div class="profile-field-item"><label>Date of Injury</label><div class="val ${hp.injury_date ? '' : 'empty'}">${hp.injury_date || 'N/A'}</div></div>
      <div class="profile-field-item"><label>Medical Exercise Restrictions</label><div class="val ${hp.exercise_restrictions ? '' : 'empty'}">${hp.exercise_restrictions || 'No restrictions reported'}</div></div>
      <div class="profile-field-item"><label>Current Pain / Limitations</label><div class="val ${hp.current_pain_limitations ? '' : 'empty'}">${hp.current_pain_limitations || 'None reported'}</div></div>
      <div class="profile-field-item"><label>Medical Conditions</label><div class="val ${hp.medical_conditions ? '' : 'empty'}">${hp.medical_conditions || 'None disclosed (optional)'}</div></div>
      <div class="profile-field-item"><label>Medications</label><div class="val ${hp.medications ? '' : 'empty'}">${hp.medications || 'None disclosed (optional)'}</div></div>
      <div class="profile-field-item"><label>Emergency Contact</label><div class="val ${hp.emergency_contact ? '' : 'empty'}">${hp.emergency_contact || 'None on file'}</div></div>
    `;

    // 4. Sleep Baseline
    $('#profile-display-sleep').innerHTML = `
      <div class="profile-field-item"><label>Baseline Sleep Duration</label><div class="val">${hp.baseline_sleep_hours ? hp.baseline_sleep_hours + ' hrs/night' : '7.5 hrs'}</div></div>
      <div class="profile-field-item"><label>Baseline Sleep Quality</label><div class="val">${hp.baseline_sleep_quality ? hp.baseline_sleep_quality + ' / 10' : '8 / 10'}</div></div>
      <div class="profile-field-item"><label>Baseline Recovery State</label><div class="val">${hp.baseline_recovery_level ? hp.baseline_recovery_level + ' / 4' : '3 / 4'}</div></div>
      <div class="profile-field-item"><label>Baseline Fatigue Level</label><div class="val">${hp.baseline_fatigue_level ? hp.baseline_fatigue_level + ' / 10' : '3 / 10'}</div></div>
      <div class="profile-field-item"><label>Baseline Soreness</label><div class="val">${hp.baseline_muscle_soreness ? hp.baseline_muscle_soreness + ' / 10' : '2 / 10'}</div></div>
      <div class="profile-field-item"><label>Baseline Stress Level</label><div class="val">${hp.baseline_stress_level ? hp.baseline_stress_level + ' / 10' : '3 / 10'}</div></div>
    `;

    // 5. Fitness Goals
    const goalsList = hp.fitness_goals && hp.fitness_goals.length
      ? hp.fitness_goals.map((g) => `<span class="chip" style="margin-right:6px;text-transform:capitalize;">${g.replace(/_/g, ' ')}</span>`).join('')
      : '<span class="val empty">No specific goals selected</span>';

    $('#profile-display-goals').innerHTML = `
      <div class="profile-field-item" style="grid-column:1 / -1;">
        <label>Selected Fitness Goals</label>
        <div style="margin-top:6px;">${goalsList}</div>
      </div>
      <div class="profile-field-item" style="grid-column:1 / -1;">
        <label>Goal Target Details & Milestones</label>
        <div class="val ${hp.fitness_goal_details ? '' : 'empty'}">${hp.fitness_goal_details || 'None provided'}</div>
      </div>
    `;

    // 6. Dietary Preferences & Allergies
    $('#profile-display-dietary').innerHTML = `
      <div class="profile-field-item"><label>Dietary Preference</label><div class="val" style="text-transform:capitalize;"><b>${hp.dietary_preference || 'Vegetarian'}</b></div></div>
      <div class="profile-field-item">
        <label style="color:#ca5a50;">Food Allergies (Strict Separation)</label>
        <div class="val" style="${hp.food_allergies && hp.food_allergies.toLowerCase() !== 'none' ? 'color:#ca5a50;font-weight:700;' : ''}">${hp.food_allergies || 'None reported'}</div>
      </div>
      <div class="profile-field-item"><label>Food Intolerances</label><div class="val ${hp.food_intolerances ? '' : 'empty'}">${hp.food_intolerances || 'None reported'}</div></div>
      <div class="profile-field-item"><label>Dietary Restrictions</label><div class="val ${hp.dietary_restrictions ? '' : 'empty'}">${hp.dietary_restrictions || 'None'}</div></div>
      <div class="profile-field-item"><label>Preferred Avoidances</label><div class="val ${hp.avoid_foods ? '' : 'empty'}">${hp.avoid_foods || 'None'}</div></div>
    `;

    // 7. Consents Table
    const consentsHtml = (hp.consents || []).length
      ? `
        <table class="food-table">
          <thead>
            <tr><th>Consent Purpose</th><th>Status</th><th>Timestamp Granted</th><th>Withdrawal Date</th></tr>
          </thead>
          <tbody>
            ${hp.consents.map((c) => `
              <tr>
                <td><b>${c.consent_purpose.replace(/_/g, ' ')}</b></td>
                <td><span class="status-chip ${c.status === 'granted' ? 'completed' : 'skipped'}">${c.status}</span></td>
                <td><small style="font-family:'DM Mono';">${c.consented_at ? c.consented_at.replace('T', ' ').slice(0, 16) : '–'}</small></td>
                <td><small style="font-family:'DM Mono';">${c.withdrawn_at ? c.withdrawn_at.replace('T', ' ').slice(0, 16) : 'Active'}</small></td>
              </tr>
            `).join('')}
          </tbody>
        </table>
      `
      : '<p style="color:var(--muted);font-size:12px;">No consent logs recorded.</p>';

    $('#profile-display-consents').innerHTML = consentsHtml;

  } catch (err) {
    toast(`Error loading health profile: ${err.message}`);
  }
}

// Section Edit Modal Handler
function initSectionEditing() {
  $$('[data-edit-section]').forEach((btn) => {
    btn.addEventListener('click', () => {
      const section = btn.dataset.editSection;
      openSectionEditModal(section);
    });
  });

  $('#modal-edit-close')?.addEventListener('click', () => {
    $('#modal-edit-section').style.display = 'none';
  });
  $('#modal-edit-cancel')?.addEventListener('click', () => {
    $('#modal-edit-section').style.display = 'none';
  });

  $('#btn-reopen-setup')?.addEventListener('click', () => {
    showPage('setup');
    setWizardStep(1);
  });

  $('#btn-withdraw-consent')?.addEventListener('click', async () => {
    if (confirm('Withdraw optional health data processing consent? You can still use basic tracking, but personal health metrics will not be processed.')) {
      try {
        await api('/api/health/consent/withdraw', { method: 'POST' });
        toast('Health data consent withdrawn.');
        await loadHealthProfile();
      } catch (err) {
        toast(err.message);
      }
    }
  });

  // Edit Section Form Submit
  const editForm = $('#form-edit-section');
  if (editForm) {
    editForm.addEventListener('submit', async (e) => {
      e.preventDefault();
      const sectionKey = $('#modal-edit-section-key').value;
      const formData = new FormData(editForm);
      let endpoint = '';
      let payload = {};

      if (sectionKey === 'basic') {
        endpoint = '/api/health/sections/basic';
        payload = {
          name: formData.get('name'),
          date_of_birth: formData.get('date_of_birth') || null,
          age: formData.get('age') ? parseInt(formData.get('age')) : null,
          gender: formData.get('gender') || null,
          height_cm: formData.get('height_cm') ? parseFloat(formData.get('height_cm')) : null,
          weight_kg: formData.get('weight_kg') ? parseFloat(formData.get('weight_kg')) : null,
          running_event: formData.get('running_event') || null,
          training_experience: formData.get('training_experience') || null,
          training_level: formData.get('training_level') || null,
          playing_position: formData.get('playing_position') || null,
        };
      } else if (sectionKey === 'body-composition') {
        endpoint = '/api/health/sections/body-composition';
        payload = {
          body_fat_percentage: formData.get('body_fat_percentage') ? parseFloat(formData.get('body_fat_percentage')) : null,
          lean_body_mass_kg: formData.get('lean_body_mass_kg') ? parseFloat(formData.get('lean_body_mass_kg')) : null,
          waist_circumference_cm: formData.get('waist_circumference_cm') ? parseFloat(formData.get('waist_circumference_cm')) : null,
          other_measurements: formData.get('other_measurements') || null,
        };
      } else if (sectionKey === 'medical') {
        endpoint = '/api/health/sections/medical';
        payload = {
          existing_injuries: formData.get('existing_injuries') || null,
          injury_affected_area: formData.get('injury_affected_area') || null,
          injury_status: formData.get('injury_status') || null,
          injury_date: formData.get('injury_date') || null,
          exercise_restrictions: formData.get('exercise_restrictions') || null,
          has_activity_restrictions: $('#edit-has-restrictions')?.checked || false,
          current_pain_limitations: formData.get('current_pain_limitations') || null,
          medical_conditions: formData.get('medical_conditions') || null,
          medications: formData.get('medications') || null,
          emergency_contact: formData.get('emergency_contact') || null,
        };
      } else if (sectionKey === 'sleep-baseline') {
        endpoint = '/api/health/sections/sleep-baseline';
        payload = {
          baseline_sleep_hours: formData.get('baseline_sleep_hours') ? parseFloat(formData.get('baseline_sleep_hours')) : null,
          baseline_sleep_quality: formData.get('baseline_sleep_quality') ? parseInt(formData.get('baseline_sleep_quality')) : null,
          baseline_recovery_level: formData.get('baseline_recovery_level') ? parseInt(formData.get('baseline_recovery_level')) : null,
          baseline_fatigue_level: formData.get('baseline_fatigue_level') ? parseInt(formData.get('baseline_fatigue_level')) : null,
          baseline_muscle_soreness: formData.get('baseline_muscle_soreness') ? parseInt(formData.get('baseline_muscle_soreness')) : null,
          baseline_stress_level: formData.get('baseline_stress_level') ? parseInt(formData.get('baseline_stress_level')) : null,
        };
      } else if (sectionKey === 'goals') {
        endpoint = '/api/health/sections/goals';
        const goals = [];
        $$('input[name="edit_goals[]"]:checked').forEach((c) => goals.push(c.value));
        payload = {
          fitness_goals: goals,
          fitness_goal_details: formData.get('fitness_goal_details') || null,
        };
      } else if (sectionKey === 'dietary') {
        endpoint = '/api/health/sections/dietary';
        payload = {
          dietary_preference: formData.get('dietary_preference') || null,
          food_allergies: formData.get('food_allergies') || null,
          food_intolerances: formData.get('food_intolerances') || null,
          dietary_restrictions: formData.get('dietary_restrictions') || null,
          avoid_foods: formData.get('avoid_foods') || null,
        };
      }

      try {
        await api(endpoint, {
          method: 'PUT',
          body: JSON.stringify(payload),
        });

        toast('Section updated successfully.');
        $('#modal-edit-section').style.display = 'none';
        currentAthlete = await api('/api/athlete/me');
        updateUserUIHeaders();
        await loadHealthProfile();
      } catch (err) {
        toast(`Save error: ${err.message}`);
      }
    });
  }
}

function openSectionEditModal(sectionKey) {
  if (!cachedHealthProfile) return;
  const hp = cachedHealthProfile;
  $('#modal-edit-section-key').value = sectionKey;
  const container = $('#modal-edit-dynamic-inputs');
  const title = $('#modal-edit-title');

  if (sectionKey === 'basic') {
    title.textContent = 'Edit Basic Athlete Information';
    container.innerHTML = `
      <label>Full Name<input name="name" type="text" value="${hp.name}" required></label>
      <div class="input-row">
        <label>Date of Birth<input name="date_of_birth" type="date" value="${hp.date_of_birth || ''}"></label>
        <label>Age<input name="age" type="number" value="${hp.age || ''}" min="12" max="100"></label>
      </div>
      <div class="input-row">
        <label>Gender
          <select name="gender">
            <option value="" ${!hp.gender ? 'selected' : ''}>Prefer not to say</option>
            <option value="male" ${hp.gender === 'male' ? 'selected' : ''}>Male</option>
            <option value="female" ${hp.gender === 'female' ? 'selected' : ''}>Female</option>
            <option value="other" ${hp.gender === 'other' ? 'selected' : ''}>Other</option>
          </select>
        </label>
        <label>Role / Position<input name="playing_position" type="text" value="${hp.playing_position || ''}"></label>
      </div>
      <div class="input-row">
        <label>Height (cm)<input name="height_cm" type="number" step="0.5" value="${hp.height_cm || ''}" required></label>
        <label>Body Weight (kg)<input name="weight_kg" type="number" step="0.1" value="${hp.weight_kg}" required></label>
      </div>
      <div class="input-row">
        <label>Running Event<input name="running_event" type="text" value="${hp.running_event || ''}"></label>
        <label>Training Level<input name="training_level" type="text" value="${hp.training_level || ''}"></label>
      </div>
    `;
  } else if (sectionKey === 'body-composition') {
    title.textContent = 'Edit Body Composition (Optional)';
    container.innerHTML = `
      <div class="input-row">
        <label>Body Fat %<input name="body_fat_percentage" type="number" step="0.1" value="${hp.body_fat_percentage || ''}"></label>
        <label>Lean Body Mass (kg)<input name="lean_body_mass_kg" type="number" step="0.1" value="${hp.lean_body_mass_kg || ''}"></label>
      </div>
      <div class="input-row">
        <label>Waist (cm)<input name="waist_circumference_cm" type="number" step="0.5" value="${hp.waist_circumference_cm || ''}"></label>
        <label>Other Measurements<input name="other_measurements" type="text" value="${hp.other_measurements || ''}"></label>
      </div>
    `;
  } else if (sectionKey === 'medical') {
    title.textContent = 'Edit Medical & Safety Information';
    container.innerHTML = `
      <label>Existing Injuries<input name="existing_injuries" type="text" value="${hp.existing_injuries || ''}"></label>
      <div class="input-row">
        <label>Affected Body Area<input name="injury_affected_area" type="text" value="${hp.injury_affected_area || ''}"></label>
        <label>Injury Status
          <select name="injury_status">
            <option value="" ${!hp.injury_status ? 'selected' : ''}>None</option>
            <option value="active" ${hp.injury_status === 'active' ? 'selected' : ''}>Active</option>
            <option value="recovering" ${hp.injury_status === 'recovering' ? 'selected' : ''}>Recovering</option>
            <option value="resolved" ${hp.injury_status === 'resolved' ? 'selected' : ''}>Resolved</option>
          </select>
        </label>
      </div>
      <label class="checkbox-label" style="margin:10px 0;">
        <input type="checkbox" id="edit-has-restrictions" ${hp.has_activity_restrictions ? 'checked' : ''}>
        <span>Has medical activity restrictions on file</span>
      </label>
      <label>Exercise Restrictions Advised by Doctor / Physio
        <textarea name="exercise_restrictions" rows="2">${hp.exercise_restrictions || ''}</textarea>
      </label>
      <label>Current Physical Limitations / Pain<input name="current_pain_limitations" type="text" value="${hp.current_pain_limitations || ''}"></label>
      <div class="input-row">
        <label>Medical Conditions<input name="medical_conditions" type="text" value="${hp.medical_conditions || ''}"></label>
        <label>Medications<input name="medications" type="text" value="${hp.medications || ''}"></label>
      </div>
      <label>Emergency Contact<input name="emergency_contact" type="text" value="${hp.emergency_contact || ''}"></label>
    `;
  } else if (sectionKey === 'sleep-baseline') {
    title.textContent = 'Edit Baseline Sleep & Recovery';
    container.innerHTML = `
      <div class="input-row">
        <label>Baseline Sleep Hours<input name="baseline_sleep_hours" type="number" step="0.5" value="${hp.baseline_sleep_hours || 7.5}"></label>
        <label>Baseline Sleep Quality (1-10)<input name="baseline_sleep_quality" type="number" min="1" max="10" value="${hp.baseline_sleep_quality || 8}"></label>
      </div>
      <div class="input-row">
        <label>Baseline Recovery State (1-4)<input name="baseline_recovery_level" type="number" min="1" max="4" value="${hp.baseline_recovery_level || 3}"></label>
        <label>Baseline Fatigue (1-10)<input name="baseline_fatigue_level" type="number" min="1" max="10" value="${hp.baseline_fatigue_level || 3}"></label>
      </div>
      <div class="input-row">
        <label>Baseline Soreness (1-10)<input name="baseline_muscle_soreness" type="number" min="1" max="10" value="${hp.baseline_muscle_soreness || 2}"></label>
        <label>Baseline Stress (1-10)<input name="baseline_stress_level" type="number" min="1" max="10" value="${hp.baseline_stress_level || 3}"></label>
      </div>
    `;
  } else if (sectionKey === 'goals') {
    title.textContent = 'Edit Fitness Goals';
    const activeGoals = hp.fitness_goals || [];
    const allGoals = [
      ['improve_endurance', 'Improve Endurance'],
      ['improve_speed', 'Improve Speed & Cadence'],
      ['increase_strength', 'Increase Running Strength'],
      ['improve_recovery', 'Improve Recovery'],
      ['maintain_weight', 'Maintain Body Weight'],
      ['gain_muscle', 'Gain Lean Muscle'],
      ['reduce_body_fat', 'Reduce Body Fat (Healthy)'],
      ['competition_performance', 'Competition Performance'],
    ];

    container.innerHTML = `
      <div style="display:grid;grid-template-columns:1fr 1fr;gap:8px;margin-bottom:12px;">
        ${allGoals.map(([val, lbl]) => `
          <label class="checkbox-label" style="background:#f9fbf9;border:1px solid #edf0ec;padding:8px 10px;border-radius:6px;">
            <input type="checkbox" name="edit_goals[]" value="${val}" ${activeGoals.includes(val) ? 'checked' : ''}>
            <span>${lbl}</span>
          </label>
        `).join('')}
      </div>
      <label>Target Details & Milestones<input name="fitness_goal_details" type="text" value="${hp.fitness_goal_details || ''}"></label>
    `;
  } else if (sectionKey === 'dietary') {
    title.textContent = 'Edit Dietary Preferences & Allergies';
    container.innerHTML = `
      <label>Dietary Preference
        <select name="dietary_preference">
          <option value="vegetarian" ${hp.dietary_preference === 'vegetarian' ? 'selected' : ''}>Vegetarian</option>
          <option value="non-vegetarian" ${hp.dietary_preference === 'non-vegetarian' ? 'selected' : ''}>Non-vegetarian</option>
          <option value="vegan" ${hp.dietary_preference === 'vegan' ? 'selected' : ''}>Vegan</option>
          <option value="eggetarian" ${hp.dietary_preference === 'eggetarian' ? 'selected' : ''}>Eggetarian</option>
          <option value="other" ${hp.dietary_preference === 'other' ? 'selected' : ''}>Other</option>
        </select>
      </label>
      <label style="color:#ca5a50;">Food Allergies (Strict Separation)<input name="food_allergies" type="text" value="${hp.food_allergies || ''}"></label>
      <label>Food Intolerances<input name="food_intolerances" type="text" value="${hp.food_intolerances || ''}"></label>
      <label>Dietary Restrictions<input name="dietary_restrictions" type="text" value="${hp.dietary_restrictions || ''}"></label>
      <label>Foods to Avoid<input name="avoid_foods" type="text" value="${hp.avoid_foods || ''}"></label>
    `;
  }

  $('#modal-edit-section').style.display = 'flex';
}


// Initialize Application
document.addEventListener('DOMContentLoaded', () => {
  setupEvents();
  initAuthHandlers();
  initHealthSetupWizard();
  initSectionEditing();
  boot();
});
