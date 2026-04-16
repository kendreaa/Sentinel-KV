from fastapi import FastAPI, HTTPException
import requests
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

@app.post("/set/{key}")
def set_val(key: str, value: str):
    # 1. Get the N unique target nodes for this key 
    targets = ring.get_nodes(key, n=N)
    acks = 0
    node_responses = []

    # 2. Replicate to all N nodes 
    for node in targets:
        try:
            response = requests.post(f"{node}/storage/{key}", json={"value": value}, timeout=1)
            if response.status_code == 200:
                acks += 1
                node_responses.append(f"{node}: OK")
            else:
                node_responses.append(f"{node}: ERROR")
        except Exception:
            node_responses.append(f"{node}: OFFLINE")

    # 3. Check if we met the Write Quorum (W) 
    if acks >= W:
        return {
            "status": "Success",
            "write_quorum": f"{acks}/{W}",
            "details": node_responses
        }
    else:
        raise HTTPException(status_code=503, detail=f"Write Quorum not met. Only {acks}/{W} nodes responded.")

@app.get("/get/{key}")
def get_val(key: str):
    targets = ring.get_nodes(key, n=N)
    successful_reads = []
    missing_nodes = []

    # 1. Query replicas
    for node in targets:
        try:
            response = requests.get(f"{node}/storage/{key}", timeout=1)
            if response.status_code == 200:
                successful_reads.append((node, response.json()))
            elif response.status_code == 404:
                missing_nodes.append(node) # Node is up but missing this specific data
        except Exception:
            continue # Node is likely offline

    # 2. Check Read Quorum
    if len(successful_reads) >= R:
        latest_data = successful_reads[0][1]
        
        # --- READ REPAIR LOGIC ---
        # If we found data, but some nodes were missing it, fix them here
        for node in missing_nodes:
            try:
                requests.post(f"{node}/storage/{key}", json={"value": latest_data['value']})
                print(f"Self-Healing: Repaired data on {node}")
            except:
                pass 

        return {
            "status": "Success",
            "read_quorum": f"{len(successful_reads)}/{R}",
            "data": latest_data,
            "self_healing_applied": [node for node in missing_nodes] # This adds it to the browser
        }
    else:
        raise HTTPException(status_code=503, detail="Read Quorum not met.")