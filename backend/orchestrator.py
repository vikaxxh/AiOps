import time
from typing import Dict, Any, List
from backend.simulator import ClusterSimulator

class DecisionOrchestrator:
    def __init__(self, simulator: ClusterSimulator):
        self.simulator = simulator
        # Cooldown to prevent double triggering (service_name -> expiration timestamp)
        self.cooldowns: Dict[str, float] = {}
        self.action_logs: List[Dict[str, Any]] = []

    def evaluate_policies(self, prediction_data: Dict[str, Any]):
        now = time.time()
        predictions = prediction_data.get("predictions", {})
        active_fault = self.simulator.active_fault
        
        # We only evaluate policies if a fault is active and not already recovering
        for svc, risk in predictions.items():
            # Check if risk crosses threshold (e.g. 70%) and service is not already in cooldown/recovery
            if risk >= 70.0 and svc not in self.simulator.recovering_services:
                # Check cooldown
                if svc in self.cooldowns and now < self.cooldowns[svc]:
                    continue
                    
                # Set 15 seconds cooldown for this service
                self.cooldowns[svc] = now + 15.0
                
                # Trigger specific policy action
                self._execute_policy(svc, active_fault)

    def get_action_logs(self) -> List[Dict[str, Any]]:
        return self.action_logs

    def _execute_policy(self, service: str, fault_type: str):
        timestamp = time.strftime("%H:%M:%S")
        self.simulator.add_log("ACTION", f"Decision Engine: High risk detected on [{service}] ({self.simulator.metrics[service]['status']} state). Triggering closed-loop policy.")
        
        cli_logs = []
        
        if service == "auth-service" and fault_type == "cpu_overload_auth":
            cli_logs = [
                f"[{timestamp}] $ kubectl scale deployment auth-service --replicas=5",
                f"[{timestamp}] deployment.apps/auth-service scaled to 5 replicas",
                f"[{timestamp}] [INFO] Scaling event triggered. Monitoring horizontal pod autoscaler baseline..."
            ]
            self.simulator.trigger_recovery("auth-service")
            
        elif service == "payment-service" and fault_type == "memory_leak_payment":
            cli_logs = [
                f"[{timestamp}] $ kubectl rollout restart deployment payment-service",
                f"[{timestamp}] deployment.apps/payment-service restarted",
                f"[{timestamp}] [INFO] Isolating leaky container. Spinning up new Pod replicas..."
            ]
            self.simulator.trigger_recovery("payment-service")
            
        elif service == "database" and fault_type == "db_latency_spike":
            cli_logs = [
                f"[{timestamp}] $ kubectl rollout undo deployment database --to-revision=2",
                f"[{timestamp}] deployment.apps/database rolled back to revision 2 (stable cache scheme)",
                f"[{timestamp}] [INFO] Cache index rebuilt. Purging storage read bottleneck..."
            ]
            self.simulator.trigger_recovery("database")
            
        elif service == "notification-service" and fault_type == "pod_crash_notif":
            cli_logs = [
                f"[{timestamp}] $ kubectl rollout restart deployment notification-service",
                f"[{timestamp}] deployment.apps/notification-service rolling restart initiated",
                f"[{timestamp}] [INFO] Purging crashed containers. Reconciliation loop active..."
            ]
            self.simulator.trigger_recovery("notification-service")
            
        else:
            # Fallback policy: Generic restart
            cli_logs = [
                f"[{timestamp}] $ kubectl rollout restart deployment {service}",
                f"[{timestamp}] deployment.apps/{service} restarted successfully",
                f"[{timestamp}] [INFO] Reconciled service target state in default namespace."
            ]
            self.simulator.trigger_recovery(service)

        for line in cli_logs:
            self.action_logs.append({
                "time": timestamp,
                "text": line
            })
            
        # Cap actions at 30 entries
        if len(self.action_logs) > 30:
            self.action_logs = self.action_logs[-30:]
