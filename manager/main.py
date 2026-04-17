from fastapi import FastAPI, HTTPException
import requests
from collections import deque, defaultdict
from datetime import datetime
from consistent_hash import ConsistentHashRing

app = FastAPI()

# --- Quorum Configuration ---
# N: Total Replicas, W: Write Quorum, R: Read Quorum
# Rule: W + R > N
N = 3
W = 2
R = 2

# Initialize the ring and add our 4 Docker nodes
ring = ConsistentHashRing(v_nodes=10)
ring.add_node("http://127.0.0.1:8001")
ring.add_node("http://127.0.0.1:8002")
ring.add_node("http://127.0.0.1:8003")
ring.add_node("http://127.0.0.1:8004")

# --- AI / Telemetry State ---
request_log = deque(maxlen=100)
node_stats = defaultdict(lambda: {
    "ok": 0,
    "error": 0,
    "offline": 0,
    "missing": 0,
    "repairs": 0
})

def log_request(event_type: str, key: str, targets: list, success_count: int):
    request_log.append({
        "timestamp": datetime.utcnow().isoformat(),
        "event_type": event_type,
        "key": key,
        "targets": targets,
        "success_count": success_count
    })

def update_node_stat(node: str, stat_type: str):
    node_stats[node][stat_type] += 1

def analyze_cluster_state():
    total_requests = len(request_log)
    if total_requests == 0:
        return {
            "anomaly_level": "NORMAL",
            "risk_score": 0,
            "reason": "No traffic observed yet.",
            "recommended_action": "Continue monitoring."
        }

    total_offline = sum(stats["offline"] for stats in node_stats.values())
    total_errors = sum(stats["error"] for stats in node_stats.values())
    total_missing = sum(stats["missing"] for stats in node_stats.values())
    total_repairs = sum(stats["repairs"] for stats in node_stats.values())

    risk_score = (
        total_offline * 3 +
        total_errors * 2 +
        total_missing * 2 +
        total_repairs * 1
    )

    if total_requests >= 20:
        recent_requests = total_requests
    else:
        recent_requests = total_requests

    if risk_score >= 12:
        anomaly_level = "HIGH"
        recommended_action = "Cluster instability detected. Consider scaling out, checking failing nodes, or redistributing replicas."
    elif risk_score >= 5:
        anomaly_level = "MEDIUM"
        recommended_action = "Minor anomalies detected. Monitor node health and prepare preventive maintenance."
    else:
        anomaly_level = "NORMAL"
        recommended_action = "Cluster is stable. No immediate action required."

    unstable_nodes = []
    for node, stats in node_stats.items():
        node_risk = stats["offline"] * 3 + stats["error"] * 2 + stats["missing"]
        if node_risk >= 3:
            unstable_nodes.append(node)

    return {
        "anomaly_level": anomaly_level,
        "risk_score": risk_score,
        "recent_request_count": recent_requests,
        "offline_events": total_offline,
        "error_events": total_errors,
        "missing_replica_events": total_missing,
        "read_repairs": total_repairs,
        "unstable_nodes": unstable_nodes,
        "recommended_action": recommended_action
    }

@app.post("/set/{key}")
def set_val(key: str, value: str):
    targets = ring.get_nodes(key, n=N)
    acks = 0
    node_responses = []

    for node in targets:
        try:
            response = requests.post(f"{node}/storage/{key}", json={"value": value}, timeout=1)
            if response.status_code == 200:
                acks += 1
                node_responses.append(f"{node}: OK")
                update_node_stat(node, "ok")
            else:
                node_responses.append(f"{node}: ERROR")
                update_node_stat(node, "error")
        except Exception:
            node_responses.append(f"{node}: OFFLINE")
            update_node_stat(node, "offline")

    log_request("WRITE", key, targets, acks)
    ai_status = analyze_cluster_state()

    if acks >= W:
        return {
            "status": "Success",
            "write_quorum": f"{acks}/{W}",
            "details": node_responses,
            "ai_anomaly_detection": ai_status
        }
    else:
        raise HTTPException(
            status_code=503,
            detail={
                "message": f"Write Quorum not met. Only {acks}/{W} nodes responded.",
                "ai_anomaly_detection": ai_status
            }
        )

@app.get("/get/{key}")
def get_val(key: str):
    targets = ring.get_nodes(key, n=N)
    successful_reads = []
    missing_nodes = []

    for node in targets:
        try:
            response = requests.get(f"{node}/storage/{key}", timeout=1)
            if response.status_code == 200:
                successful_reads.append((node, response.json()))
                update_node_stat(node, "ok")
            elif response.status_code == 404:
                missing_nodes.append(node)
                update_node_stat(node, "missing")
        except Exception:
            update_node_stat(node, "offline")
            continue

    log_request("READ", key, targets, len(successful_reads))

    if len(successful_reads) >= R:
        latest_data = successful_reads[0][1]

        for node in missing_nodes:
            try:
                requests.post(f"{node}/storage/{key}", json={"value": latest_data["value"]}, timeout=1)
                update_node_stat(node, "repairs")
                print(f"Self-Healing: Repaired data on {node}")
            except Exception:
                update_node_stat(node, "offline")
                pass

        ai_status = analyze_cluster_state()

        return {
            "status": "Success",
            "read_quorum": f"{len(successful_reads)}/{R}",
            "data": latest_data,
            "self_healing_applied": missing_nodes,
            "ai_anomaly_detection": ai_status
        }
    else:
        ai_status = analyze_cluster_state()
        raise HTTPException(
            status_code=503,
            detail={
                "message": "Read Quorum not met.",
                "ai_anomaly_detection": ai_status
            }
        )

@app.get("/ai/status")
def ai_status():
    return {
        "message": "AI-based anomaly detection status",
        "analysis": analyze_cluster_state(),
        "node_statistics": node_stats
    }

@app.post("/reset/stats")
def reset_node_stats():
    global node_stats
    node_stats.clear()
    return {"message": "All node statistics have been reset to 0."}

    