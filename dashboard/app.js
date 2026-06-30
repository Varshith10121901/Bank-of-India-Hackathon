// Simulation state variables
let allTransactions = [];
let activeTransactions = [];
let currentIndex = 0;
let isPlaying = false;
let simulationTimer = null;
let speedMs = 500;
let selectedTxn = null;

// Stats tracking
let stats = {
    scanned: 0,
    legit: 0,
    fraud: 0,
    cumLegitHistory: [],
    cumFraudHistory: [],
    riskHistory: [],
    timeHistory: []
};

// Analyst overrides map (index -> status: "Cleared" or "Blocked")
let analystOverrides = {};

// Chart.js references
let riskChart = null;
let growthChart = null;

// DOM Elements
const btnPlayPause = document.getElementById('btn-play-pause');
const lblPlay = document.getElementById('lbl-play');
const btnRestart = document.getElementById('btn-restart');
const rangeSpeed = document.getElementById('range-speed');
const lblSpeed = document.getElementById('lbl-speed');
const lblClock = document.getElementById('simulation-clock');

const metricScanned = document.getElementById('metric-scanned');
const metricLegit = document.getElementById('metric-legit');
const metricFraud = document.getElementById('metric-fraud');
const metricFraudRate = document.getElementById('metric-fraud-rate');

const transactionRows = document.getElementById('transaction-rows');
const txtSearch = document.getElementById('txt-search');
const filterTabs = document.querySelectorAll('.tab-btn');

const drawerPlaceholder = document.getElementById('drawer-placeholder');
const drawerContent = document.getElementById('drawer-content');
const caseIdBadge = document.getElementById('case-id');
const riskPercentage = document.getElementById('risk-percentage');
const riskDial = document.getElementById('risk-dial');

const scoreXgb = document.getElementById('score-xgb');
const scoreRf = document.getElementById('score-rf');
const scoreIso = document.getElementById('score-iso');
const barXgb = document.getElementById('bar-xgb');
const barRf = document.getElementById('bar-rf');
const barIso = document.getElementById('bar-iso');

const detailName = document.getElementById('detail-name');
const detailAge = document.getElementById('detail-age');
const detailOccupation = document.getElementById('detail-occupation');
const detailCredit = document.getElementById('detail-credit');
const detailCard = document.getElementById('detail-card');
const detailBalance = document.getElementById('detail-balance');
const detailHash = document.getElementById('detail-hash');
const riskFactorsList = document.getElementById('risk-factors-list');
const coreSignalsGrid = document.getElementById('core-signals-grid');
const detailRowIdx = document.getElementById('detail-row-idx');

const btnApprove = document.getElementById('btn-approve');
const btnBlock = document.getElementById('btn-block');

const nodeAccount = document.querySelector('.account-node');
const linkTxnType = document.getElementById('link-txn-type');
const nodeDevice = document.getElementById('node-device');
const linkDeviceStatus = document.getElementById('link-device-status');

// IBM Granite Compliance Advisor DOM elements
const btnGraniteExplain = document.getElementById('btn-granite-explain');
const graniteResultsBox = document.getElementById('granite-results-box');
const graniteExplanationText = document.getElementById('granite-explanation-text');
const graniteRecommendationText = document.getElementById('granite-recommendation-text');
const graniteCitationsList = document.getElementById('granite-citations-list');

// ----------------------------------------------------
// INITIALIZATION
// ----------------------------------------------------
document.addEventListener('DOMContentLoaded', () => {
    initCharts();
    loadSimulationData();
    setupEventListeners();
});

// Initialize Chart.js Configurations
function initCharts() {
    // 1. Risk Profile Scrolling Line Chart
    const ctxRisk = document.getElementById('chart-risk-profile').getContext('2d');
    riskChart = new Chart(ctxRisk, {
        type: 'line',
        data: {
            labels: [],
            datasets: [{
                label: 'Combined Risk Score',
                data: [],
                borderColor: '#ff7300',
                backgroundColor: 'rgba(255, 115, 0, 0.15)',
                borderWidth: 2,
                pointRadius: 3,
                pointBackgroundColor: context => {
                    const index = context.dataIndex;
                    const value = context.dataset.data[index];
                    return value >= 0.35 ? '#ff3b3b' : '#00e676';
                },
                fill: true,
                tension: 0.3
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            plugins: {
                legend: { display: false },
                title: {
                    display: true,
                    text: 'Real-time Risk Timeline (Last 50 Scans)',
                    color: '#94a3b8',
                    font: { size: 10, weight: 'bold' }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#64748b', font: { size: 8 } }
                },
                y: {
                    min: 0,
                    max: 1,
                    grid: { color: 'rgba(255, 255, 255, 0.05)' },
                    ticks: { color: '#64748b', font: { size: 8 } }
                }
            }
        }
    });

    // 2. Cumulative Operational Growth Dual-Y Axis Chart
    const ctxGrowth = document.getElementById('chart-operational-growth').getContext('2d');
    growthChart = new Chart(ctxGrowth, {
        type: 'line',
        data: {
            labels: [],
            datasets: [
                {
                    label: 'Legit Count',
                    data: [],
                    borderColor: '#00e676',
                    backgroundColor: 'rgba(0, 230, 118, 0.05)',
                    borderWidth: 2,
                    pointRadius: 0,
                    yAxisID: 'y-legit',
                    fill: true,
                    tension: 0.1
                },
                {
                    label: 'Fraud Alerts',
                    data: [],
                    borderColor: '#ff3b3b',
                    backgroundColor: 'rgba(255, 59, 59, 0.05)',
                    borderWidth: 2,
                    pointRadius: 0,
                    yAxisID: 'y-fraud',
                    fill: true,
                    tension: 0.1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            animation: false,
            plugins: {
                legend: {
                    labels: { color: '#94a3b8', font: { size: 8 } },
                    position: 'top'
                },
                title: {
                    display: true,
                    text: 'Operational Growth Tracking',
                    color: '#94a3b8',
                    font: { size: 10, weight: 'bold' }
                }
            },
            scales: {
                x: {
                    grid: { display: false },
                    ticks: { color: '#64748b', font: { size: 8 } }
                },
                'y-legit': {
                    type: 'linear',
                    position: 'left',
                    grid: { color: 'rgba(255, 255, 255, 0.03)' },
                    ticks: { color: '#00e676', font: { size: 8 } }
                },
                'y-fraud': {
                    type: 'linear',
                    position: 'right',
                    grid: { display: false },
                    ticks: { color: '#ff3b3b', font: { size: 8 } }
                }
            }
        }
    });
}

// Fetch Precomputed JSON Data
function loadSimulationData() {
    fetch('data.json')
        .then(response => {
            if (!response.ok) {
                throw new Error("Unable to fetch simulation database. Ensure python data generation completed.");
            }
            return response.json();
        })
        .then(data => {
            allTransactions = data;
            log(`Loaded ${allTransactions.length} transactions from JSON database.`);
            
            // Show first clock value
            if (allTransactions.length > 0) {
                lblClock.textContent = allTransactions[0].timestamp.split(' ')[1];
            }
        })
        .catch(err => {
            console.error(err);
            alert("Error loading simulation database. Did you run the 'generate_simulation_data.py' script first?");
        });
}

// Setup Dashboard Interactions
function setupEventListeners() {
    // Play / Pause
    btnPlayPause.addEventListener('click', togglePlayState);

    // Restart/Reset
    btnRestart.addEventListener('click', resetSimulation);

    // Speed Control
    rangeSpeed.addEventListener('input', (e) => {
        speedMs = parseInt(e.target.value);
        lblSpeed.textContent = `${speedMs}ms`;
        if (isPlaying) {
            // Restart timer with new interval
            pauseSimulation();
            playSimulation();
        }
    });

    // Search Filtering
    txtSearch.addEventListener('input', () => {
        renderFilteredRows();
    });

    // Filter Category Tabs
    filterTabs.forEach(tab => {
        tab.addEventListener('click', () => {
            filterTabs.forEach(t => t.classList.remove('active'));
            tab.classList.add('active');
            renderFilteredRows();
        });
    });

    // Analyst Override Actions
    btnApprove.addEventListener('click', clearTransactionOverride);
    btnBlock.addEventListener('click', blockTransactionOverride);

    // IBM Granite AI compliance advice
    if (btnGraniteExplain) {
        btnGraniteExplain.addEventListener('click', generateGraniteComplianceAdvice);
    }
}

// ----------------------------------------------------
// SIMULATION ENGINE FUNCTIONS
// ----------------------------------------------------
function togglePlayState() {
    if (isPlaying) {
        pauseSimulation();
    } else {
        playSimulation();
    }
}

function playSimulation() {
    if (currentIndex >= allTransactions.length) {
        resetSimulation();
    }
    isPlaying = true;
    lblPlay.textContent = "PAUSE";
    btnPlayPause.classList.remove('btn-primary');
    btnPlayPause.classList.add('btn-secondary');
    btnPlayPause.querySelector('i').className = "fa-solid fa-pause";
    
    simulationTimer = setInterval(tickSimulation, speedMs);
    showToast(currentIndex === 0 ? "Real-time ML scan started. Analyzing payment rails..." : "Real-time ML scan resumed.", "info");
}

function pauseSimulation(silent = false) {
    const wasPlaying = isPlaying;
    isPlaying = false;
    lblPlay.textContent = "PLAY";
    btnPlayPause.classList.remove('btn-secondary');
    btnPlayPause.classList.add('btn-primary');
    btnPlayPause.querySelector('i').className = "fa-solid fa-play";
    
    if (simulationTimer) {
        clearInterval(simulationTimer);
        simulationTimer = null;
    }
    if (wasPlaying && !silent) {
        showToast("Simulation stream paused. Compliance auditor mode active.", "info");
    }
}

function tickSimulation() {
    if (currentIndex >= allTransactions.length) {
        pauseSimulation(true);
        log("Simulation Complete.");
        showToast(`Pipeline scan complete. Processed ${allTransactions.length.toLocaleString()} accounts.`, "success");
        return;
    }

    const currentTxn = allTransactions[currentIndex];
    
    // Inject transaction into active tracking list
    activeTransactions.unshift(currentTxn); // add to top
    if (activeTransactions.length > 500) {
        activeTransactions.pop(); // keep array bounds reasonable
    }

    // Process stats
    stats.scanned++;
    
    // Check if there is an analyst override
    const status = analystOverrides[currentTxn.index] || currentTxn.status;
    const isAlert = analystOverrides[currentTxn.index] !== undefined 
        ? analystOverrides[currentTxn.index] === "Blocked"
        : currentTxn.risk_score >= 0.35;

    if (isAlert) {
        stats.fraud++;
    } else {
        stats.legit++;
    }

    // Capture history metrics
    stats.cumLegitHistory.push(stats.legit);
    stats.cumFraudHistory.push(stats.fraud);
    stats.riskHistory.push(currentTxn.risk_score);
    stats.timeHistory.push(currentTxn.timestamp.split(' ')[1]);

    // Update DOM Metrics elements
    metricScanned.textContent = stats.scanned;
    metricLegit.textContent = stats.legit;
    metricFraud.textContent = stats.fraud;
    
    const fraudRate = (stats.fraud / stats.scanned) * 100;
    metricFraudRate.textContent = `${fraudRate.toFixed(2)}%`;

    // Clock
    lblClock.textContent = currentTxn.timestamp.split(' ')[1];

    // Append to Transaction Stream DOM table
    appendTransactionRow(currentTxn);

    // Update Visualizations
    updateCharts();

    currentIndex++;
}

function resetSimulation() {
    pauseSimulation(true);
    
    // Reset lists & metrics
    activeTransactions = [];
    currentIndex = 0;
    analystOverrides = {};
    selectedTxn = null;
    
    stats = {
        scanned: 0,
        legit: 0,
        fraud: 0,
        cumLegitHistory: [],
        cumFraudHistory: [],
        riskHistory: [],
        timeHistory: []
    };

    metricScanned.textContent = '0';
    metricLegit.textContent = '0';
    metricFraud.textContent = '0';
    metricFraudRate.textContent = '0.00%';
    lblClock.textContent = allTransactions.length > 0 ? allTransactions[0].timestamp.split(' ')[1] : '--:--:--';
    
    // Reset Table Feed
    transactionRows.innerHTML = '';
    
    // Reset Drawer
    drawerContent.classList.add('hidden');
    drawerPlaceholder.classList.remove('hidden');

    // Reset charts
    riskChart.data.labels = [];
    riskChart.data.datasets[0].data = [];
    riskChart.update();

    growthChart.data.labels = [];
    growthChart.data.datasets[0].data = [];
    growthChart.data.datasets[1].data = [];
    growthChart.update();
    showToast("Simulation stats and charts successfully reset.", "info");
}

// Update UI Charts on tick
function updateCharts() {
    const timeLabels = stats.timeHistory;
    
    // 1. Update Scrolling Risk Timeline (keep last 50 entries)
    const windowSize = 50;
    const startIdx = Math.max(0, stats.riskHistory.length - windowSize);
    
    riskChart.data.labels = timeLabels.slice(startIdx);
    riskChart.data.datasets[0].data = stats.riskHistory.slice(startIdx);
    riskChart.update('none');

    // 2. Update Operational Cumulative Growth
    // Draw every 5 frames to save GPU cycles, or redraw on end
    if (stats.scanned % 5 === 0 || currentIndex === allTransactions.length - 1) {
        growthChart.data.labels = timeLabels;
        growthChart.data.datasets[0].data = stats.cumLegitHistory;
        growthChart.data.datasets[1].data = stats.cumFraudHistory;
        growthChart.update('none');
    }
}

// ----------------------------------------------------
// TRANSACTION LOG STREAM RENDERING
// ----------------------------------------------------
function appendTransactionRow(txn) {
    const row = document.createElement('tr');
    row.id = `row-${txn.index}`;
    row.dataset.index = txn.index;
    
    // Evaluate display properties
    const riskScore = txn.risk_score;
    let riskClass = 'risk-low';
    let riskBadge = 'badge-safe';
    let badgeText = 'Legit';

    if (riskScore >= 0.70) {
        riskClass = 'risk-high';
        riskBadge = 'badge-critical';
        badgeText = 'Critical';
    } else if (riskScore >= 0.35) {
        riskClass = 'risk-mid';
        riskBadge = 'badge-warning';
        badgeText = 'Warning';
    }

    const currentStatus = analystOverrides[txn.index] || txn.status;
    let statusBadge = 'badge-pending';
    if (currentStatus === "Cleared") statusBadge = 'badge-safe';
    if (currentStatus === "Blocked") statusBadge = 'badge-critical';

    // Mask account number
    const displayCard = txn.card_number;

    row.innerHTML = `
        <td class="time">${txn.timestamp.split(' ')[1]}</td>
        <td class="idx text-muted">${txn.index}</td>
        <td class="name">${txn.customer_name}</td>
        <td class="account">
            <div>${txn.account_number}</div>
            <div style="font-size:0.65rem; color:#64748b">${displayCard}</div>
        </td>
        <td class="text-muted">${txn.location.split(',')[0]}</td>
        <td class="amount">₹ ${txn.amount.toLocaleString('en-IN', {minimumFractionDigits: 2})}</td>
        <td class="risk-score ${riskClass}">${(riskScore * 100).toFixed(0)}%</td>
        <td><span class="badge ${statusBadge}" id="status-badge-${txn.index}">${currentStatus}</span></td>
        <td>
            <button class="btn btn-secondary btn-inspect" style="padding: 0.25rem 0.5rem; font-size: 0.65rem;">
                <i class="fa-solid fa-user-shield"></i> AUDIT
            </button>
        </td>
    `;

    // Click row handler to audit
    row.addEventListener('click', () => selectTransaction(txn));
    
    // Prepend row to table body
    if (transactionRows.firstChild) {
        transactionRows.insertBefore(row, transactionRows.firstChild);
    } else {
        transactionRows.appendChild(row);
    }

    // If table size gets extremely large in DOM, remove oldest child in DOM
    // Disabled row pruning to allow full transaction auditing post-scan
    /*
    if (transactionRows.children.length > 100) {
        transactionRows.removeChild(transactionRows.lastChild);
    }
    */

    // Run active filters to check if it should display
    applyFiltersToRow(row, txn);
}

// Handle filters and searches
function applyFiltersToRow(rowElement, txn) {
    const searchText = txtSearch.value.toLowerCase();
    const activeTab = document.querySelector('.tab-btn.active').dataset.filter;
    
    const nameMatch = txn.customer_name.toLowerCase().includes(searchText);
    const acctMatch = txn.account_number.toLowerCase().includes(searchText);
    const textMatch = nameMatch || acctMatch;

    const riskScore = txn.risk_score;
    let categoryMatch = false;

    if (activeTab === 'all') {
        categoryMatch = true;
    } else if (activeTab === 'critical') {
        categoryMatch = (riskScore >= 0.70);
    } else if (activeTab === 'warning') {
        categoryMatch = (riskScore >= 0.35 && riskScore < 0.70);
    } else if (activeTab === 'cleared') {
        categoryMatch = (riskScore < 0.35);
    }

    if (textMatch && categoryMatch) {
        rowElement.style.display = '';
    } else {
        rowElement.style.display = 'none';
    }
}

// Redraw rows on search/tab filter change
function renderFilteredRows() {
    const rows = transactionRows.querySelectorAll('tr');
    rows.forEach(row => {
        const index = parseInt(row.dataset.index);
        const txn = allTransactions.find(t => t.index === index);
        if (txn) {
            applyFiltersToRow(row, txn);
        }
    });
}

const FEATURE_METADATA = {
    'F115': { domain: 'Volumetrics', label: 'Credits 30D', desc: 'Credit velocity' },
    'F321': { domain: 'Volumetrics', label: 'UPI Freq', desc: 'UPI velocity' },
    'F527': { domain: 'Volumetrics', label: 'Max Trans', desc: 'Max transaction amount Z-score' },
    'F531': { domain: 'Velocity', label: 'Night Freq', desc: 'Nighttime transactions count' },
    'F670': { domain: 'Velocity', label: 'Hourly Spike', desc: 'Spikes in hourly activity' },
    'F1692': { domain: 'Velocity', label: 'Reactivation', desc: 'Reactivation velocity count' },
    'F2082': { domain: 'Device', label: 'Emulator Flag', desc: 'Emulator detection ratio' },
    'F2122': { domain: 'Device', label: 'Proxy Detected', desc: 'VPN/Proxy usage' },
    'F2582': { domain: 'Device', label: 'Device Share', desc: 'Shared hardware count' },
    'F2678': { domain: 'Network', label: 'In-Degree', desc: 'Incoming counterparty degree' },
    'F2737': { domain: 'Network', label: 'Out-Degree', desc: 'Outgoing counterparty degree' },
    'F2956': { domain: 'Network', label: 'PageRank', desc: 'Graph PageRank score' },
    'F3043': { domain: 'Behavioral', label: 'Avg Hold Time', desc: 'Session hold duration Z-score' },
    'F3836': { domain: 'Behavioral', label: 'Avg Spend', desc: 'Historical average spend' },
    'F3887': { domain: 'Behavioral', label: 'Internal Score', desc: 'Internal bank risk rating' },
    'F3889': { domain: 'Demographic', label: 'Account Recency', desc: 'Days since opening' },
    'F3891': { domain: 'Demographic', label: 'Occupation', desc: 'Registered profession type' },
    'F3894': { domain: 'Demographic', label: 'Age', desc: 'Account holder age' }
};

function getSignalClass(feature, val) {
    if (val === "N/A" || val === "NaN") return "";
    const num = parseFloat(val);
    if (isNaN(num)) return "";
    
    switch (feature) {
        case 'F2082':
        case 'F2122':
            return num > 0 ? "anomaly" : "";
        case 'F2582':
            return num > 2 ? "anomaly" : (num > 0.5 ? "elevated" : "");
        case 'F1692':
            return num > 2 ? "anomaly" : (num > 0 ? "elevated" : "");
        case 'F527':
        case 'F531':
            return num > 5 ? "anomaly" : (num > 2.5 ? "elevated" : "");
        case 'F670':
            return num >= 1 ? "anomaly" : "";
        case 'F115':
        case 'F321':
            return num > 0.8 ? "elevated" : "";
        case 'F2678':
        case 'F2737':
            return num > 1000 ? "anomaly" : (num > 100 ? "elevated" : "");
        default:
            return "";
    }
}

// ----------------------------------------------------
// AUDIT INVESTIGATION DRAWER (Ontology Details View)
// ----------------------------------------------------
function selectTransaction(txn) {
    // Highlight selected row
    const rows = transactionRows.querySelectorAll('tr');
    rows.forEach(r => r.classList.remove('selected'));
    
    const selectedRow = document.getElementById(`row-${txn.index}`);
    if (selectedRow) selectedRow.classList.add('selected');

    // Pause simulation during audit
    pauseSimulation();

    selectedTxn = txn;

    // Show drawer content, hide placeholder
    drawerPlaceholder.classList.add('hidden');
    drawerContent.classList.remove('hidden');

    // Reset IBM Granite AI Advisor state
    if (graniteResultsBox) {
        graniteResultsBox.classList.add('hidden');
    }
    if (btnGraniteExplain) {
        btnGraniteExplain.className = "action-btn btn-granite";
        btnGraniteExplain.innerHTML = '<i class="fa-solid fa-magnifying-glass-chart"></i> GENERATE COMPLIANCE ADVICE';
    }

    // Update Drawer Elements
    caseIdBadge.textContent = `#CASE-${txn.index}`;
    caseIdBadge.className = 'badge';
    if (txn.risk_score >= 0.70) {
        caseIdBadge.classList.add('badge-critical');
    } else if (txn.risk_score >= 0.35) {
        caseIdBadge.classList.add('badge-warning');
    } else {
        caseIdBadge.classList.add('badge-safe');
    }

    // Risk Dial Gauge
    riskPercentage.textContent = `${(txn.risk_score * 100).toFixed(0)}%`;
    const rotationDeg = (txn.risk_score * 180) - 90; // Rotate from -90 to +90
    riskDial.style.transform = `rotate(${rotationDeg}deg)`;
    riskDial.style.borderTopColor = txn.risk_score >= 0.70 ? '#ff3b3b' : (txn.risk_score >= 0.35 ? '#ffb300' : '#00e676');

    // Model Scorecard
    scoreXgb.textContent = `${(txn.xgb_score * 100).toFixed(0)}%`;
    barXgb.style.width = `${txn.xgb_score * 100}%`;
    scoreRf.textContent = `${(txn.rf_score * 100).toFixed(0)}%`;
    barRf.style.width = `${txn.rf_score * 100}%`;
    scoreIso.textContent = `${(txn.iso_score * 100).toFixed(0)}%`;
    barIso.style.width = `${txn.iso_score * 100}%`;

    // Customer Profile
    detailName.textContent = txn.customer_name;
    detailAge.textContent = `${txn.age} Yrs`;
    detailOccupation.textContent = txn.occupation.toUpperCase();
    detailCredit.textContent = txn.credit_score;
    detailCard.textContent = txn.card_number;
    detailBalance.textContent = `₹ ${txn.balance.toLocaleString('en-IN', {minimumFractionDigits: 2})}`;
    if (detailRowIdx) {
        detailRowIdx.textContent = `Row #${txn.row_idx + 1}`;
    }
    
    // Hash
    detailHash.textContent = txn.blockchain_hash;

    // Semantic Graph Ontology Updates
    updateOntologyGraph(txn);

    // Explainability factors list
    riskFactorsList.innerHTML = '';
    if (txn.risk_factors && txn.risk_factors.length > 0) {
        txn.risk_factors.forEach(f => {
            const factorDiv = document.createElement('div');
            factorDiv.className = `factor-item severity-${f.severity}`;
            factorDiv.innerHTML = `
                <div class="factor-header">
                    <span class="factor-name">${f.factor}</span>
                    <span class="badge badge-${f.severity === 'Critical' || f.severity === 'High' ? 'critical' : (f.severity === 'Medium' ? 'warning' : 'safe')}">${f.severity}</span>
                </div>
                <div class="factor-desc">${f.desc}</div>
            `;
            riskFactorsList.appendChild(factorDiv);
        });
    } else {
        riskFactorsList.innerHTML = `<div class="text-muted text-center" style="font-size:0.75rem; padding:10px;">No suspicious risk factors detected. Legit operational pattern.</div>`;
    }

    // Render Core Regulatory Signals Grid
    if (coreSignalsGrid) {
        coreSignalsGrid.innerHTML = '';
        const signals = txn.core_signals || {};
        
        Object.entries(FEATURE_METADATA).forEach(([feature, meta]) => {
            const val = signals[feature] !== undefined ? signals[feature] : "N/A";
            const cssClass = getSignalClass(feature, val);
            
            // Format value nicely for display
            let displayVal = val;
            if (typeof val === 'number') {
                if (Math.abs(val) > 1000000) {
                    displayVal = val.toExponential(2);
                } else {
                    displayVal = val.toLocaleString('en-IN', { maximumFractionDigits: 4 });
                }
            }
            
            const card = document.createElement('div');
            card.className = 'signal-card';
            card.innerHTML = `
                <div class="signal-header">
                    <span>${meta.label}</span>
                    <span class="domain-tag">${meta.domain}</span>
                </div>
                <div class="signal-value-row">
                    <span class="signal-name">${feature}</span>
                    <span class="signal-val ${cssClass}">${displayVal}</span>
                </div>
            `;
            card.title = `${meta.desc} (${feature})`;
            coreSignalsGrid.appendChild(card);
        });
    }

    // Toggle button active states based on overrides
    const currentStatus = analystOverrides[txn.index] || txn.status;
    btnApprove.className = "action-btn btn-approve";
    btnBlock.className = "action-btn btn-block";
    
    if (currentStatus === "Cleared") {
        btnApprove.classList.add('disabled');
    } else if (currentStatus === "Blocked") {
        btnBlock.classList.add('disabled');
    }
}

// Interactive Ontology Graph Digital Twin State Manager
function updateOntologyGraph(txn) {
    const isSuspicious = txn.risk_score >= 0.35;
    
    // Account Node status
    nodeAccount.className = "ontology-node account-node";
    if (isSuspicious) {
        nodeAccount.classList.add('suspicious');
        nodeAccount.querySelector('i').style.color = 'var(--risk-critical)';
    } else {
        nodeAccount.classList.add('legit');
        nodeAccount.querySelector('i').style.color = 'var(--risk-safe)';
    }

    // Links status
    const links = document.querySelectorAll('.ontology-link');
    links.forEach(lnk => {
        lnk.className = 'ontology-link';
        if (isSuspicious) {
            lnk.classList.add('alert-link');
        } else {
            lnk.classList.add('active-link');
        }
    });

    // Check device emulator flag F2082 or device risk factors
    const hasEmu = txn.risk_factors.some(f => f.factor === "Android Emulator Detected");
    const hasDevShare = txn.risk_factors.some(f => f.factor === "Coordinated Device Sharing");
    
    if (hasEmu || hasDevShare) {
        nodeDevice.style.borderColor = 'var(--risk-critical)';
        nodeDevice.querySelector('i').style.color = 'var(--risk-critical)';
        linkDeviceStatus.className = 'ontology-link alert-link';
    } else {
        nodeDevice.style.borderColor = 'var(--border-color)';
        nodeDevice.querySelector('i').style.color = 'var(--color-text-muted)';
        linkDeviceStatus.className = 'ontology-link';
    }

    // Transaction Type label
    linkTxnType.textContent = isSuspicious ? "← Flagged UPI" : "← Valid Transfer";
    linkTxnType.style.color = isSuspicious ? 'var(--risk-critical)' : 'var(--color-text-muted)';
}

// Clear account (Analyst approval override)
function clearTransactionOverride() {
    if (!selectedTxn) return;
    const index = selectedTxn.index;

    // Record override
    analystOverrides[index] = "Cleared";
    
    // Update badge in log stream table
    const badge = document.getElementById(`status-badge-${index}`);
    if (badge) {
        badge.className = "badge badge-safe";
        badge.textContent = "Cleared";
    }

    // Recalculate stats dynamically
    recalculateStats();

    // Reload drawer view to update disabled buttons
    selectTransaction(selectedTxn);
    log(`[ANALYST ACTION] Case #${index} manual override: CLEAR ACCOUNT.`);
    showToast(`Case #${index} manually CLEARED. Risk profile recalculated.`, "success");
}

// Freeze Mule (Analyst block override)
function blockTransactionOverride() {
    if (!selectedTxn) return;
    const index = selectedTxn.index;

    // Record override
    analystOverrides[index] = "Blocked";

    // Update badge in log stream table
    const badge = document.getElementById(`status-badge-${index}`);
    if (badge) {
        badge.className = "badge badge-critical";
        badge.textContent = "Blocked";
    }

    // Recalculate stats dynamically
    recalculateStats();

    // Reload drawer view
    selectTransaction(selectedTxn);
    log(`[ANALYST ACTION] Case #${index} manual override: FREEZE MULE ACCOUNT.`);
    showToast(`Case #${index} manual override: MULE ACCOUNT FROZEN. Ledger hash logged.`, "alert");
}

// Recalculate general metrics when analyst overrides choices
function recalculateStats() {
    stats.legit = 0;
    stats.fraud = 0;
    stats.cumLegitHistory = [];
    stats.cumFraudHistory = [];

    // Traverse all processed active transactions (order is reversed in activeTransactions)
    // To maintain cumulative history in original tick order, we traverse chronologically
    for (let i = 0; i < stats.scanned; i++) {
        const txn = allTransactions[i];
        const status = analystOverrides[txn.index] || txn.status;
        const isAlert = analystOverrides[txn.index] !== undefined 
            ? analystOverrides[txn.index] === "Blocked"
            : txn.risk_score >= 0.35;

        if (isAlert) {
            stats.fraud++;
        } else {
            stats.legit++;
        }

        stats.cumLegitHistory[i] = stats.legit;
        stats.cumFraudHistory[i] = stats.fraud;
    }

    // Update Metrics Dashboard
    metricLegit.textContent = stats.legit;
    metricFraud.textContent = stats.fraud;
    
    const fraudRate = (stats.fraud / stats.scanned) * 100;
    metricFraudRate.textContent = `${fraudRate.toFixed(2)}%`;

    // Redraw growth chart to reflect correction
    growthChart.data.datasets[0].data = stats.cumLegitHistory;
    growthChart.data.datasets[1].data = stats.cumFraudHistory;
    growthChart.update('none');
}

// Debug logging
function log(msg) {
    const timestamp = timeString();
    console.log(`[${timestamp}] ${msg}`);
}

function timeString() {
    const d = new Date();
    return d.toTimeString().split(' ')[0];
}

// Toast Notification Engine
function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    if (!container) return;

    // Create toast card element
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;

    let iconClass = 'fa-solid fa-circle-info';
    if (type === 'success') iconClass = 'fa-solid fa-circle-check';
    if (type === 'alert') iconClass = 'fa-solid fa-triangle-exclamation';

    toast.innerHTML = `
        <i class="${iconClass}"></i>
        <div class="toast-message">${message}</div>
    `;

    // Append to container
    container.appendChild(toast);

    // Auto-remove toast from DOM after animations complete (4 seconds total duration)
    setTimeout(() => {
        toast.remove();
    }, 4000);
}

// IBM Granite AI Compliance RAG Advisor Trigger
function generateGraniteComplianceAdvice() {
    if (!selectedTxn) return;
    
    if (!btnGraniteExplain || !graniteResultsBox || !graniteExplanationText || !graniteRecommendationText || !graniteCitationsList) return;
    
    // Set loading state
    btnGraniteExplain.classList.add('loading');
    btnGraniteExplain.innerHTML = '<i class="fa-solid fa-circle-notch fa-spin"></i> CONSULTING IBM GRANITE COMPLIANCE RAG...';
    
    // Fetch compliance response
    fetch(`/api/explain?index=${selectedTxn.index}`)
        .then(response => {
            if (!response.ok) {
                throw new Error("Server explain API error.");
            }
            return response.json();
        })
        .then(data => {
            // Restore button
            btnGraniteExplain.classList.remove('loading');
            btnGraniteExplain.innerHTML = '<i class="fa-solid fa-magnifying-glass-chart"></i> GENERATE COMPLIANCE ADVICE';
            
            // Populate results
            graniteExplanationText.textContent = data.explanation;
            graniteRecommendationText.textContent = data.recommendation;
            
            // Render citations
            graniteCitationsList.innerHTML = '';
            if (data.citations && data.citations.length > 0) {
                data.citations.forEach(cit => {
                    const item = document.createElement('div');
                    item.className = 'citation-item';
                    item.innerHTML = `
                        <div class="citation-source">
                            <i class="fa-solid fa-file-pdf" style="color: #ff5252;"></i>
                            <span>${cit.source_title} (${cit.source_file})</span>
                        </div>
                        <div class="citation-text">"${cit.text}"</div>
                    `;
                    graniteCitationsList.appendChild(item);
                });
            } else {
                graniteCitationsList.innerHTML = '<div class="text-muted text-center" style="font-size: 0.65rem; padding: 5px;">No direct regulatory citations retrieved. General guidance applied.</div>';
            }
            
            // Show results container
            graniteResultsBox.classList.remove('hidden');
            showToast("IBM Granite compliance report successfully generated.", "success");
        })
        .catch(err => {
            console.error(err);
            btnGraniteExplain.classList.remove('loading');
            btnGraniteExplain.innerHTML = '<i class="fa-solid fa-magnifying-glass-chart"></i> GENERATE COMPLIANCE ADVICE';
            showToast("Failed to fetch advice from local RAG backend.", "alert");
        });
}
