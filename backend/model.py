from typing import Dict, Any, List
import numpy as np

class GraphTransformerEngine:
    def __init__(self):
        # Microservice nodes and structural connections (edges)
        # auth-service -> user-service
        # user-service -> database
        # payment-service -> database
        # payment-service -> notification-service
        self.nodes = ["auth-service", "payment-service", "user-service", "notification-service", "database"]
        self.node_idx = {name: i for i, name in enumerate(self.nodes)}
        
        # Static dependency links for structural attention mapping
        self.adj_matrix = np.array([
            [0, 0, 1, 0, 0], # auth -> user
            [0, 0, 0, 1, 1], # payment -> notif, DB
            [0, 0, 0, 0, 1], # user -> DB
            [0, 0, 0, 0, 0], # notif
            [0, 0, 0, 0, 0]  # DB
        ], dtype=float)

    def evaluate_telemetry(self, metrics: Dict[str, Dict[str, Any]], active_fault: str) -> Dict[str, Any]:
        predictions = {}
        max_risk = 5.0
        primary_threat = "none"
        primary_reason = "Cluster operating within normal structural parameters."
        
        # 1. Compute individual failure risks based on anomaly thresholds
        for svc, m in metrics.items():
            risk = 5.0 # baseline risk
            
            # Simple soft threshold bounds for anomaly detection
            if svc == "auth-service":
                if m["cpu"] > 45.0:
                    risk = min(99.0, 5.0 + (m["cpu"] - 45.0) * 1.7)
                if m["error_rate"] > 0:
                    risk = max(risk, min(99.0, risk + m["error_rate"] * 2.0))
            elif svc == "payment-service":
                if m["memory"] > 55.0:
                    risk = min(99.0, 5.0 + (m["memory"] - 55.0) * 2.0)
                if m["latency"] > 70.0:
                    risk = max(risk, min(99.0, risk + (m["latency"] - 70.0) * 0.15))
            elif svc == "database":
                if m["latency"] > 15.0:
                    risk = min(99.0, 5.0 + (m["latency"] - 15.0) * 1.5)
                if m["error_rate"] > 0:
                    risk = max(risk, min(99.0, risk + m["error_rate"] * 1.2))
            elif svc == "notification-service":
                if m["replicas"] == 0:
                    risk = 98.0
                elif m["error_rate"] > 0:
                    risk = min(99.0, 5.0 + m["error_rate"] * 0.8)
            elif svc == "user-service":
                # User service is stable, but can be degraded if DB is slow
                db_lat = metrics["database"]["latency"]
                if db_lat > 200.0:
                    risk = min(80.0, 5.0 + (db_lat - 200.0) * 0.1)
                if m["cpu"] > 40.0:
                    risk = max(risk, min(90.0, 5.0 + (m["cpu"] - 40.0) * 1.2))
                    
            predictions[svc] = round(risk, 1)
            if risk > max_risk:
                max_risk = risk
                primary_threat = svc
                
        # Round overall cluster risk
        cluster_risk = round(max_risk, 1)
        
        # 2. Dynamic Attention Weight Matrix generation
        # Represents self-attention + structural edge attention in the Graph Transformer
        attention = np.zeros((5, 5))
        # Default self-attention baseline
        np.fill_diagonal(attention, 0.4)
        
        # Dynamic edge coupling based on network flows
        # auth -> user (0 -> 2)
        attention[0, 2] = 0.2
        # payment -> DB (1 -> 4)
        attention[1, 4] = 0.15
        # payment -> notif (1 -> 3)
        attention[1, 3] = 0.1
        # user -> DB (2 -> 4)
        attention[2, 4] = 0.15
        
        # Normalize baseline rows
        for i in range(5):
            attention[i] /= np.sum(attention[i])
            
        # Distort attention maps under anomalies to simulate structural target focus
        shap_values = []
        if active_fault == "cpu_overload_auth":
            # Auth-service (0) self-attention shoots up
            attention[0, 0] = 0.85
            attention[0, 2] = 0.15
            primary_reason = "CPU core capacity saturation in [auth-service] due to high concurrent request traffic."
            shap_values = [
                {"metric": "CPU Utilization", "value": 0.88},
                {"metric": "Request Rate (RPS)", "value": 0.08},
                {"metric": "API Latency", "value": 0.04}
            ]
        elif active_fault == "memory_leak_payment":
            # Payment-service (1) self-attention shoots up
            attention[1, 1] = 0.80
            attention[1, 4] = 0.10
            attention[1, 3] = 0.10
            primary_reason = "Rapid memory leakage (JVM heap pool exhaustion) detected in [payment-service] container process."
            shap_values = [
                {"metric": "Memory Utilization", "value": 0.85},
                {"metric": "Socket Latency", "value": 0.10},
                {"metric": "Request Volumetrics", "value": 0.05}
            ]
        elif active_fault == "db_latency_spike":
            # Database (4) self-attention shoots up
            # Dependent services (1, 2) shift attention heavily to DB (4)
            attention[4, 4] = 0.75
            attention[1, 4] = 0.65  # Payment -> DB attention spikes!
            attention[1, 1] = 0.25
            attention[2, 4] = 0.55  # User -> DB attention spikes!
            attention[2, 2] = 0.35
            
            primary_reason = "Severe slow queries & storage disk IO write bottleneck on backend [database] cluster."
            shap_values = [
                {"metric": "Disk Read/Write Latency", "value": 0.82},
                {"metric": "Query Execution Delay", "value": 0.12},
                {"metric": "Database Thread Count", "value": 0.06}
            ]
        elif active_fault == "pod_crash_notif":
            # Notification service (3) self-attention spikes
            attention[3, 3] = 0.90
            primary_reason = "Persistent pod crash sequence (CrashLoopBackOff / OutOfMemory Killed) in [notification-service]."
            shap_values = [
                {"metric": "Replica Availability", "value": 0.90},
                {"metric": "Pod Restart Frequency", "value": 0.07},
                {"metric": "Error Log Rate", "value": 0.03}
            ]
        else:
            # Normal baseline SHAP values
            shap_values = [
                {"metric": "Standard Telemetry", "value": 0.33},
                {"metric": "Structural Stability", "value": 0.33},
                {"metric": "Network Latency Base", "value": 0.34}
            ]

        # Convert attention matrix to human-readable format for visual edge highlights
        attn_links = []
        for i in range(5):
            for j in range(5):
                if attention[i, j] > 0.05:
                    attn_links.append({
                        "source": self.nodes[i],
                        "target": self.nodes[j],
                        "weight": round(float(attention[i, j]), 3)
                    })

        return {
            "cluster_risk": cluster_risk,
            "predictions": predictions,
            "primary_threat": primary_threat,
            "primary_reason": primary_reason,
            "shap_values": shap_values,
            "attention_links": attn_links,
            "attention_matrix": attention.tolist()
        }
