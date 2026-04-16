import hashlib

class ConsistentHashRing:
    def __init__(self, v_nodes=100):
        self.v_nodes = v_nodes  # More virtual nodes = better load balance
        self.ring = {}          # Maps hash -> node_address (e.g., "http://localhost:8081")
        self.sorted_keys = []   # Sorted list of hashes for binary search

    def _hash(self, key):
        """Returns a deterministic 32-bit integer hash of the key."""
        return int(hashlib.md5(key.encode()).hexdigest(), 16)

    def add_node(self, node_address):
        """Adds a node and its virtual labels to the ring."""
        for i in range(self.v_nodes):
            h = self._hash(f"{node_address}-{i}")
            self.ring[h] = node_address
            self.sorted_keys.append(h)
        self.sorted_keys.sort()
        print(f"Node {node_address} added with {self.v_nodes} virtual nodes.")

    def remove_node(self, node_address):
        """Removes a node and its virtual labels from the ring."""
        for i in range(self.v_nodes):
            h = self._hash(f"{node_address}-{i}")
            if h in self.ring:
                del self.ring[h]
                self.sorted_keys.remove(h)
        print(f"Node {node_address} removed from ring.")

    def get_nodes(self, key, n=3):
        """Returns the next N unique physical nodes for a given key."""
        if not self.ring:
            return []
        
        h = self._hash(key)
        responsible_nodes = []
        
        # Start looking from the first node hash >= key hash
        start_index = 0
        for i, node_hash in enumerate(self.sorted_keys):
            if h <= node_hash:
                start_index = i
                break
        
        # Collect unique physical nodes moving clockwise
        current_index = start_index
        while len(responsible_nodes) < n and len(responsible_nodes) < len(set(self.ring.values())):
            node_address = self.ring[self.sorted_keys[current_index]]
            if node_address not in responsible_nodes:
                responsible_nodes.append(node_address)
            
            current_index = (current_index + 1) % len(self.sorted_keys) # Wrap around the ring
            
        return responsible_nodes