import time
import random
import threading
from typing import Dict, List, Any

class ClusterSimulator:
    def __init__(self):
        # Normal baseline profiles
        self.baselines = {
            "auth-service": {"cpu": 35.0, "memory": 45.0, "latency": 12.0, "rps": 120, "error_rate": 0.0, "replicas": 3, "restarts": 0},
            "payment-service": {"cpu": 40.0, "memory": 50.0, "latency": 45.0, "rps": 80, "error_rate": 0.0, "replicas": 3, "restarts": 0},
            "user-service": {"cpu": 25.0, "memory": 40.0, "latency": 8.0, "rps": 150, "error_rate": 0.0, "replicas": 4, "restarts": 0},
            "notification-service": {"cpu": 15.0, "memory": 30.0, "latency": 15.0, "rps": 50, "error_rate": 0.0, "replicas": 2, "restarts": 0},
            "database": {"cpu": 30.0, "memory": 55.0, "latency": 5.0, "rps": 350, "error_rate": 0.0, "replicas": 1, "restarts": 0}
        }
        
        # Log buffer
        self.logs: List[Dict[str, Any]] = []
        self.log_lock = threading.Lock()

        # Real-time state
        self.metrics: Dict[str, Dict[str, Any]] = {}
        self.active_fault = "none" # none, cpu_overload_auth, memory_leak_payment, db_latency_spike, pod_crash_notif
        self.recovering_services: Dict[str, float] = {} # service_name -> timestamp of recovery start
        
        self.reset_metrics()
        
        # Start logging loop & simulation thread
        self.running = True
        self.sim_thread = threading.Thread(target=self._run_simulation, daemon=True)
        self.sim_thread.start()
        
    def reset_metrics(self):
        for svc, base in self.baselines.items():
            self.metrics[svc] = {
                "name": svc,
                "cpu": base["cpu"],
                "memory": base["memory"],
                "latency": base["latency"],
                "rps": base["rps"],
                "error_rate": base["error_rate"],
                "replicas": base["replicas"],
                "restarts": base["restarts"],
                "status": "Healthy"
            }
        self.active_fault = "none"
        self.recovering_services = {}
        self.add_log("INFO", "Telemetry Engine: Standard profile baselines initialized.")
        self.add_log("INFO", "Kubernetes Orchestrator: Dynamic feedback loops connected.")

    def inject_fault(self, fault_type: str):
        if fault_type not in ["cpu_overload_auth", "memory_leak_payment", "db_latency_spike", "pod_crash_notif"]:
            return False
        
        self.active_fault = fault_type
        
        if fault_type == "cpu_overload_auth":
            self.add_log("WARN", "Simulator: High concurrency traffic injected into [auth-service].")
        elif fault_type == "memory_leak_payment":
            self.add_log("WARN", "Simulator: Dynamic memory leak scenario injected into [payment-service].")
        elif fault_type == "db_latency_spike":
            self.add_log("WARN", "Simulator: High IO saturation fault injected into [database] backend.")
        elif fault_type == "pod_crash_notif":
            self.add_log("WARN", "Simulator: Simulated crash event sequence injected into [notification-service].")
            
        return True

    def trigger_recovery(self, service_name: str):
        if service_name in self.metrics:
            self.recovering_services[service_name] = time.time()
            self.metrics[service_name]["status"] = "Recovering"
            self.add_log("INFO", f"Decision Engine: Healing pipeline initiated for [{service_name}].")

    def add_log(self, level: str, message: str):
        timestamp = time.strftime("%H:%M:%S")
        with self.log_lock:
            self.logs.append({
                "time": timestamp,
                "level": level,
                "msg": message
            })
            if len(self.logs) > 60:
                self.logs.pop(0)

    def get_logs(self) -> List[Dict[str, Any]]:
        with self.log_lock:
            return list(self.logs)

    def _run_simulation(self):
        while self.running:
            time.sleep(1.0)
            
            # 1. Update recovering services
            now = time.time()
            recovered_list = []
            for svc, start_time in list(self.recovering_services.items()):
                elapsed = now - start_time
                if elapsed >= 5.0: # 5 seconds recovery period
                    # Finished recovering
                    base = self.baselines[svc]
                    self.metrics[svc]["cpu"] = base["cpu"]
                    self.metrics[svc]["memory"] = base["memory"]
                    self.metrics[svc]["latency"] = base["latency"]
                    self.metrics[svc]["error_rate"] = base["error_rate"]
                    self.metrics[svc]["replicas"] = base["replicas"]
                    self.metrics[svc]["status"] = "Healthy"
                    
                    # If this was the active fault, reset active fault
                    if self.active_fault == "cpu_overload_auth" and svc == "auth-service":
                        self.active_fault = "none"
                    elif self.active_fault == "memory_leak_payment" and svc == "payment-service":
                        self.active_fault = "none"
                    elif self.active_fault == "db_latency_spike" and svc == "database":
                        self.active_fault = "none"
                    elif self.active_fault == "pod_crash_notif" and svc == "notification-service":
                        self.active_fault = "none"
                        
                    recovered_list.append(svc)
                    self.add_log("SUCCESS", f"Kubernetes Engine: [{svc}] successfully reconciled to baseline.")
                else:
                    # Linearly interpolate back to normal
                    base = self.baselines[svc]
                    pct = elapsed / 5.0
                    self.metrics[svc]["cpu"] += (base["cpu"] - self.metrics[svc]["cpu"]) * 0.4
                    self.metrics[svc]["memory"] += (base["memory"] - self.metrics[svc]["memory"]) * 0.4
                    self.metrics[svc]["latency"] += (base["latency"] - self.metrics[svc]["latency"]) * 0.4
                    self.metrics[svc]["error_rate"] += (base["error_rate"] - self.metrics[svc]["error_rate"]) * 0.4
                    if self.metrics[svc]["replicas"] < base["replicas"]:
                        self.metrics[svc]["replicas"] = base["replicas"]

            for svc in recovered_list:
                del self.recovering_services[svc]

            # 2. Apply background noise or fault increments
            for svc, m in self.metrics.items():
                if svc in self.recovering_services:
                    continue
                
                base = self.baselines[svc]
                
                # Standard random walks
                noise_cpu = random.uniform(-1.5, 1.5)
                noise_mem = random.uniform(-0.5, 0.5)
                noise_lat = random.uniform(-1.0, 1.0)
                noise_rps = random.randint(-5, 5)
                
                # Normal update
                m["cpu"] = max(5.0, min(100.0, m["cpu"] + noise_cpu))
                m["memory"] = max(5.0, min(100.0, m["memory"] + noise_mem))
                m["latency"] = max(1.0, min(1000.0, m["latency"] + noise_lat))
                m["rps"] = max(10, min(1000, m["rps"] + noise_rps))
                m["status"] = "Healthy"
                
                # 3. Apply active anomalies
                if self.active_fault == "cpu_overload_auth" and svc == "auth-service":
                    m["cpu"] = min(98.5, m["cpu"] + random.uniform(4.0, 6.0))
                    m["latency"] = min(300.0, m["latency"] + random.uniform(5.0, 15.0))
                    m["error_rate"] = min(22.0, m["error_rate"] + random.uniform(0.5, 2.0))
                    if m["cpu"] > 75.0:
                        m["status"] = "Degraded"
                    if m["cpu"] > 90.0:
                        m["status"] = "Critical"
                        
                elif self.active_fault == "memory_leak_payment" and svc == "payment-service":
                    m["memory"] = min(99.0, m["memory"] + random.uniform(2.5, 4.0))
                    m["cpu"] = min(95.0, m["cpu"] + random.uniform(1.0, 3.0))
                    m["latency"] = min(800.0, m["latency"] + random.uniform(10.0, 30.0))
                    if m["memory"] > 75.0:
                        m["status"] = "Degraded"
                    if m["memory"] > 90.0:
                        m["status"] = "Critical"
                        
                elif self.active_fault == "db_latency_spike":
                    if svc == "database":
                        m["latency"] = min(4000.0, m["latency"] + random.uniform(150.0, 250.0))
                        m["cpu"] = min(96.0, m["cpu"] + random.uniform(2.0, 4.0))
                        m["error_rate"] = min(45.0, m["error_rate"] + random.uniform(1.0, 3.0))
                        if m["latency"] > 500.0:
                            m["status"] = "Degraded"
                        if m["latency"] > 1500.0:
                            m["status"] = "Critical"
                    # Secondary propagation to dependent services calling the DB
                    elif svc in ["payment-service", "user-service"]:
                        m["latency"] = min(1500.0, m["latency"] + random.uniform(30.0, 60.0))
                        m["error_rate"] = min(15.0, m["error_rate"] + random.uniform(0.2, 1.0))
                        m["status"] = "Degraded" if m["latency"] > 150.0 else "Healthy"
                        
                elif self.active_fault == "pod_crash_notif" and svc == "notification-service":
                    if m["replicas"] > 0:
                        m["replicas"] = 0
                        m["restarts"] += 1
                        m["cpu"] = 0.0
                        m["memory"] = 0.0
                        m["latency"] = 0.0
                        m["error_rate"] = 100.0
                        m["status"] = "Critical"
            
            # 4. Generate structured background or anomaly logs
            self._generate_logs()

    def _generate_logs(self):
        log_templates = [
            ("auth-service", "INFO", "API Request handled: route /api/v1/auth/validate - status 200"),
            ("user-service", "INFO", "DB Query completed: fetch profile details for user_id="),
            ("payment-service", "INFO", "Transaction initialized: processing credit card stripe"),
            ("notification-service", "INFO", "Notification dispatched: channel EMAIL queue resolved"),
            ("database", "INFO", "Connection pools verified: 48 active threads, 2 idle")
        ]
        
        # Add a normal log randomly
        if random.random() < 0.7:
            svc, lvl, msg = random.choice(log_templates)
            suffix = str(random.randint(1000, 9999)) if svc == "user-service" else ""
            self.add_log(lvl, f"{svc}: {msg}{suffix}")
            
        # Add warning/error logs if anomaly is active
        if self.active_fault == "cpu_overload_auth":
            auth_cpu = self.metrics["auth-service"]["cpu"]
            if auth_cpu > 85.0:
                self.add_log("ERROR", f"auth-service: [CRITICAL] CPU capacity saturated ({auth_cpu:.1f}%) - incoming request dropped")
            elif auth_cpu > 65.0:
                self.add_log("WARN", f"auth-service: Thread scheduler starvation detected - active requests piling up")
                
        elif self.active_fault == "memory_leak_payment":
            pay_mem = self.metrics["payment-service"]["memory"]
            if pay_mem > 88.0:
                self.add_log("ERROR", f"payment-service: OutOfMemoryError imminent - JVM heap depleted ({pay_mem:.1f}%)")
            elif pay_mem > 68.0:
                self.add_log("WARN", f"payment-service: GC overhead limit exceeded - memory reclamation rate degraded")
                
        elif self.active_fault == "db_latency_spike":
            db_lat = self.metrics["database"]["latency"]
            if db_lat > 2000.0:
                self.add_log("ERROR", f"database: Disk IO queue depth saturated - transaction timeout (latency {db_lat:.0f}ms)")
                self.add_log("WARN", f"payment-service: Database response timed out - re-establishing socket pools")
            elif db_lat > 500.0:
                self.add_log("WARN", f"database: Slow query execution detected: SELECT * FROM transactions WHERE user_id=? ({db_lat:.0f}ms)")
                
        elif self.active_fault == "pod_crash_notif":
            self.add_log("ERROR", "notification-service: CrashLoopBackOff - container process terminated with code 137 (OOMKilled)")
            self.add_log("WARN", "Kubernetes Engine: ReplicaSet under-provisioned - desired 2, actual 0")

    def stop(self):
        self.running = False
        if self.sim_thread.is_alive():
            self.sim_thread.join()
