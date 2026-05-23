// AIOps Self-Healing Dashboard Logic

// Chart.js instance
let telemetryChart = null;
const maxChartPoints = 15;
const chartLabels = [];
const datasetsData = {
    authCpu: [],
    payMem: [],
    dbLat: [],
    notifRep: []
};

// Elements cache
const clusterStatusBadge = document.getElementById("cluster-status-badge");
const clusterStatusText = document.getElementById("cluster-status-text");
const activeFaultBadge = document.getElementById("active-fault-badge");
const systemLogTerminal = document.getElementById("system-log-terminal");
const orchestratorTerminal = document.getElementById("orchestrator-terminal");

const gaugeCircle = document.getElementById("gauge-circle");
const gaugeText = document.getElementById("gauge-text");
const remediationBadge = document.getElementById("remediation-badge");
const targetAutomationEngine = document.getElementById("target-automation-engine");
const targetServiceRef = document.getElementById("target-service-ref");

const xaiExplanationText = document.getElementById("xai-explanation-text");
const xaiShapBars = document.getElementById("xai-shap-bars");

// Button controls
const btnCpu = document.getElementById("btn-cpu");
const btnMem = document.getElementById("btn-mem");
const btnIo = document.getElementById("btn-io");
const btnCrash = document.getElementById("btn-crash");
const btnReset = document.getElementById("btn-reset");
const faultButtons = [btnCpu, btnMem, btnIo, btnCrash];

// Initialize application
document.addEventListener("DOMContentLoaded", () => {
    initChart();
    setupEventListeners();
    
    // Initial fetch and start telemetry polling loop
    fetchTelemetry();
    setInterval(fetchTelemetry, 1000);
});

// Setup socket/poll fetching
async function fetchTelemetry() {
    try {
        const response = await fetch("/api/telemetry");
        if (!response.ok) throw new Error("Telemetry connection failure.");
        const data = await response.json();
        
        updateUI(data);
    } catch (error) {
        console.error("Dashboard connection error:", error);
    }
}

// Set up UI updates
function updateUI(data) {
    const { metrics, active_fault, prediction, system_logs, healing_logs } = data;
    
    // 1. Update Global Header indicators
    updateHeaderStatus(active_fault, prediction.cluster_risk);
    
    // 2. Update SVG Network Topology Node stats & indicators
    updateTopologyMap(metrics, prediction.predictions, active_fault);
    
    // 3. Update Real-time charts
    updateMetricsChart(metrics);
    
    // 4. Update circular risk matrix gauge
    updateRiskMatrix(prediction);
    
    // 5. Update RCA (SHAP & Diagnostics text)
    updateRCAPanel(prediction);
    
    // 6. Update Log Terminal & Orchestrator CLI
    updateTerminals(system_logs, healing_logs);
    
    // 7. Update active button styles
    updateButtonStates(active_fault);
}

// 1. Header indicators
function updateHeaderStatus(activeFault, risk) {
    // Active fault badge
    if (activeFault === "none") {
        activeFaultBadge.textContent = "NONE ACTIVE";
        activeFaultBadge.className = "badge-active-fault";
    } else {
        const faultLabel = activeFault.replace(/_/g, " ").toUpperCase();
        activeFaultBadge.textContent = faultLabel;
        activeFaultBadge.className = "badge-active-fault active";
    }
    
    // Global health badge
    if (risk < 35.0) {
        clusterStatusText.textContent = "SYSTEM HEALTHY";
        clusterStatusBadge.className = "badge-status";
    } else if (risk < 70.0) {
        clusterStatusText.textContent = "SYSTEM DEGRADED";
        clusterStatusBadge.className = "badge-status degraded";
    } else {
        clusterStatusText.textContent = "CRITICAL RISK";
        clusterStatusBadge.className = "badge-status critical";
    }
}

// 2. Network Topology SVG Engine
function updateTopologyMap(metrics, predictions, activeFault) {
    // Map of nodes
    const services = ["auth-service", "payment-service", "user-service", "notification-service", "database"];
    
    services.forEach(svc => {
        const gNode = document.getElementById(`node-${svc}`);
        if (!gNode) return;
        
        const m = metrics[svc];
        const risk = predictions[svc] || 0;
        
        // Update metric values in node boxes
        if (svc === "auth-service") {
            document.getElementById("topo-auth-cpu").textContent = Math.round(m.cpu);
        } else if (svc === "payment-service") {
            document.getElementById("topo-pay-mem").textContent = Math.round(m.memory);
        } else if (svc === "user-service") {
            document.getElementById("topo-user-cpu").textContent = Math.round(m.cpu);
        } else if (svc === "notification-service") {
            document.getElementById("topo-notif-rep").textContent = `${m.replicas}/2`;
        } else if (svc === "database") {
            document.getElementById("topo-db-lat").textContent = Math.round(m.latency);
        }
        
        // Update risk value
        const riskVal = document.getElementById(`topo-${svc.split("-")[0]}-risk`);
        if (riskVal) {
            riskVal.textContent = Math.round(risk);
        }
        
        // Determine status classes
        let statusClass = "node-group";
        if (m.status === "Recovering") {
            statusClass += " recovering";
        } else if (risk >= 70.0) {
            statusClass += " critical";
        } else if (risk >= 35.0) {
            statusClass += " degraded";
        }
        gNode.setAttribute("class", statusClass);
    });

    // Control dynamic speed of particle paths based on anomalies
    const pAuth = document.getElementById("particle-ingress-auth");
    const pPay = document.getElementById("particle-ingress-pay");
    const pDb = document.getElementById("particle-pay-db");
    
    if (activeFault === "cpu_overload_auth") {
        pAuth.style.animationDuration = "0.8s";
    } else {
        pAuth.style.animationDuration = "2.5s";
    }
    
    if (activeFault === "memory_leak_payment") {
        pPay.style.animationDuration = "0.8s";
    } else {
        pPay.style.animationDuration = "2.5s";
    }
    
    if (activeFault === "db_latency_spike") {
        pDb.style.animationDuration = "0.6s";
    } else {
        pDb.style.animationDuration = "1.8s";
    }
}

// 3. Telemetry Chart Rendering
function initChart() {
    const ctx = document.getElementById("metricsChart").getContext("2d");
    
    // Create zero datasets baseline
    for (let i = 0; i < maxChartPoints; i++) {
        chartLabels.push("");
        datasetsData.authCpu.push(0);
        datasetsData.payMem.push(0);
        datasetsData.dbLat.push(0);
        datasetsData.notifRep.push(0);
    }
    
    telemetryChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: chartLabels,
            datasets: [
                {
                    label: 'auth-service CPU (%)',
                    data: datasetsData.authCpu,
                    borderColor: '#06B6D4',
                    borderWidth: 2,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.3
                },
                {
                    label: 'payment-service Memory (%)',
                    data: datasetsData.payMem,
                    borderColor: '#8B5CF6',
                    borderWidth: 2,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.3
                },
                {
                    label: 'database Latency (x0.1 ms)',
                    data: datasetsData.dbLat,
                    borderColor: '#EF4444',
                    borderWidth: 2,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.3
                },
                {
                    label: 'notification Replicas (x35)',
                    data: datasetsData.notifRep,
                    borderColor: '#F59E0B',
                    borderWidth: 2,
                    pointRadius: 0,
                    fill: false,
                    tension: 0.1
                }
            ]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: {
                legend: {
                    position: 'top',
                    labels: {
                        boxWidth: 10,
                        font: { size: 10, family: 'Space Grotesk' },
                        color: '#9CA3AF'
                    }
                }
            },
            scales: {
                x: {
                    grid: { color: 'rgba(255, 255, 255, 0.02)' },
                    ticks: { display: false }
                },
                y: {
                    grid: { color: 'rgba(255, 255, 255, 0.04)' },
                    min: 0,
                    max: 100,
                    ticks: {
                        color: '#9CA3AF',
                        font: { size: 9, family: 'Space Grotesk' }
                    }
                }
            },
            animation: { duration: 0 }
        }
    });
}

function updateMetricsChart(metrics) {
    if (!telemetryChart) return;
    
    // Add current metrics point
    datasetsData.authCpu.push(metrics["auth-service"].cpu);
    datasetsData.payMem.push(metrics["payment-service"].memory);
    
    // Scale down database latency dynamically for visual grid alignment
    const scaledLat = Math.min(100.0, metrics["database"].latency * 0.1);
    datasetsData.dbLat.push(scaledLat);
    
    // Scale up replicas for visual baseline (0 replica = 0%, 2 replicas = 70%)
    const scaledRep = metrics["notification-service"].replicas * 35;
    datasetsData.notifRep.push(scaledRep);
    
    // Maintain maximum window length
    datasetsData.authCpu.shift();
    datasetsData.payMem.shift();
    datasetsData.dbLat.shift();
    datasetsData.notifRep.shift();
    
    // Refresh chart layers
    telemetryChart.update();
}

// 4. Circular Risk Matrix gauge
function updateRiskMatrix(prediction) {
    const risk = prediction.cluster_risk;
    gaugeText.textContent = `${Math.round(risk)}%`;
    
    // Radial gauge calculation: stroke-dashoffset = circumference - (circumference * percent / 100)
    // Circumference = 2 * PI * r = 2 * 3.14159 * 42 = 263.89
    const offset = 264 - (264 * risk) / 100;
    gaugeCircle.setAttribute("stroke-dashoffset", offset);
    
    // Gauge colors
    if (risk < 35.0) {
        gaugeCircle.setAttribute("stroke", "#10B981");
        remediationBadge.textContent = "STANDBY MONITORING";
        remediationBadge.className = "prescriptive-action-badge";
        targetServiceRef.textContent = "All nodes operating normal";
    } else if (risk < 70.0) {
        gaugeCircle.setAttribute("stroke", "#F59E0B");
        remediationBadge.textContent = "EVALUATING ANOMALIES";
        remediationBadge.className = "prescriptive-action-badge scale";
        targetServiceRef.textContent = `Analyzing ${prediction.primary_threat}`;
    } else {
        gaugeCircle.setAttribute("stroke", "#EF4444");
        
        // Match dynamic action triggers based on target
        if (prediction.primary_threat === "auth-service") {
            remediationBadge.textContent = "SCALE REPLICAS (HPA)";
            remediationBadge.className = "prescriptive-action-badge scale";
        } else if (prediction.primary_threat === "payment-service") {
            remediationBadge.textContent = "ROLLOUT RESTART";
            remediationBadge.className = "prescriptive-action-badge restart";
        } else if (prediction.primary_threat === "database") {
            remediationBadge.textContent = "ROLLBACK CONFIG";
            remediationBadge.className = "prescriptive-action-badge rollback";
        } else if (prediction.primary_threat === "notification-service") {
            remediationBadge.textContent = "RECONCILE POD RESTART";
            remediationBadge.className = "prescriptive-action-badge restart";
        } else {
            remediationBadge.textContent = "GENERIC RESTART";
            remediationBadge.className = "prescriptive-action-badge restart";
        }
        
        targetServiceRef.textContent = prediction.primary_threat;
    }
}

// 5. Root Cause Analysis (XAI)
function updateRCAPanel(prediction) {
    xaiExplanationText.textContent = prediction.primary_reason;
    
    // Clear and build dynamic SHAP bar rows
    xaiShapBars.innerHTML = "";
    
    prediction.shap_values.forEach(shap => {
        const row = document.createElement("div");
        row.className = "shap-bar-row";
        
        const label = document.createElement("span");
        label.className = "lbl";
        label.textContent = shap.metric;
        
        const outer = document.createElement("div");
        outer.className = "bar-outer";
        
        const inner = document.createElement("div");
        inner.className = "bar-inner";
        inner.style.width = `${Math.round(shap.value * 100)}%`;
        
        // Dynamically assign bar colors based on value contributions
        if (prediction.cluster_risk >= 70.0) {
            inner.style.background = "linear-gradient(90deg, #EF4444, #F59E0B)";
        } else if (prediction.cluster_risk >= 35.0) {
            inner.style.background = "linear-gradient(90deg, #F59E0B, #8B5CF6)";
        } else {
            inner.style.background = "linear-gradient(90deg, #06B6D4, #3B82F6)";
        }
        
        outer.appendChild(inner);
        
        const valueText = document.createElement("span");
        valueText.className = "val";
        valueText.textContent = `${Math.round(shap.value * 100)}%`;
        
        row.appendChild(label);
        row.appendChild(outer);
        row.appendChild(valueText);
        
        xaiShapBars.appendChild(row);
    });
}

// 6. Logs & Terminals populating
let previousLogCount = 0;
let previousHealingCount = 0;

function updateTerminals(systemLogs, healingLogs) {
    // System logs terminal
    if (systemLogs.length !== previousLogCount) {
        systemLogTerminal.innerHTML = "";
        systemLogs.forEach(log => {
            const line = document.createElement("div");
            line.className = `log-line ${log.level.toLowerCase()}`;
            line.textContent = `[${log.time}] -- [${log.level}] -- ${log.msg}`;
            systemLogTerminal.appendChild(line);
        });
        // Auto scroll to bottom
        systemLogTerminal.scrollTop = systemLogTerminal.scrollHeight;
        previousLogCount = systemLogs.length;
    }
    
    // Remediation policies CLI terminal
    if (healingLogs.length !== previousHealingCount) {
        orchestratorTerminal.innerHTML = "";
        healingLogs.forEach(act => {
            const line = document.createElement("div");
            line.className = "term-line";
            
            // Format styling inside terminal logs
            if (act.text.includes("$")) {
                line.style.color = "#E5E7EB"; // CLI input
            } else if (act.text.includes("rollout restart") || act.text.includes("scaled")) {
                line.style.color = "#10B981"; // Success outcomes
            } else {
                line.style.color = "#A7F3D0"; // Standard outputs
            }
            line.textContent = act.text;
            orchestratorTerminal.appendChild(line);
        });
        orchestratorTerminal.scrollTop = orchestratorTerminal.scrollHeight;
        previousHealingCount = healingLogs.length;
    }
}

// 7. Injector Button active styling
function updateButtonStates(activeFault) {
    faultButtons.forEach(btn => {
        const faultType = btn.getAttribute("data-fault");
        if (faultType === activeFault) {
            btn.classList.add("active");
        } else {
            btn.classList.remove("active");
        }
    });
}

// Setup event clicks for API calls
function setupEventListeners() {
    faultButtons.forEach(btn => {
        btn.addEventListener("click", async () => {
            const faultType = btn.getAttribute("data-fault");
            
            // If already active, ignoring double clicks
            if (btn.classList.contains("active")) return;
            
            try {
                const res = await fetch("/api/fault/inject", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ fault: faultType })
                });
                if (res.ok) {
                    // Update layout immediately
                    btn.classList.add("active");
                    fetchTelemetry();
                }
            } catch (err) {
                console.error("Fault injection api error:", err);
            }
        });
    });
    
    btnReset.addEventListener("click", async () => {
        try {
            const res = await fetch("/api/fault/reset", { method: "POST" });
            if (res.ok) {
                // Clear terminal lines visually immediately
                previousLogCount = 0;
                previousHealingCount = 0;
                fetchTelemetry();
            }
        } catch (err) {
            console.error("Reset api error:", err);
        }
    });
}
