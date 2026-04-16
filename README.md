# Sentinel-KV: A Fault-Tolerant Distributed Key-Value Store

## Project Overview
Sentinel-KV is a decentralized storage system built using **FastAPI** and **Docker**. It implements **Consistent Hashing** for data distribution and **Quorum Consensus** for fault tolerance.

## Key Features
* **Consistent Hashing**: Minimizes data movement when scaling nodes.
* **N-Way Replication**: Data is mirrored across $N=3$ nodes.
* **Quorum Logic**: Configurable $W=2, R=2$ to ensure high availability and consistency.
* **Self-Healing**: Implements **Read Repair** to fix desynchronized nodes during read operations.

## How to Run
1. **Build Node Image**: `cd node && docker build -t sentinel-node .`
2. **Start Cluster**: Run the `docker run` commands for nodes 1-4.
3. **Start Manager**: `cd manager && uvicorn main:app --port 5000`