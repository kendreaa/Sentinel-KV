from consistent_hash import ConsistentHashRing

# 1. Initialize the ring
ring = ConsistentHashRing(v_nodes=10)

# 2. Add three simulated nodes
ring.add_node("http://node-1:8000")
ring.add_node("http://node-2:8000")
ring.add_node("http://node-3:8000")

# 3. See where different keys land
test_keys = ["user_123", "image_456", "session_abc", "order_99"]

for key in test_keys:
    target = ring.get_node(key)
    print(f"Key '{key}' maps to --> {target}")