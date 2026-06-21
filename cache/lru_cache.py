class LRUCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.access_order = []

    def get(self, key):
        """
        Returns the value associated with key, or None if not found.
        Updates access order (moves key to the end).
        """
        if key in self.cache:
            self.access_order.remove(key)
            self.access_order.append(key)
            return self.cache[key]
        return None

    def put(self, key, value):
        """
        Inserts/updates key-value pair.
        Evicts least recently used key if capacity is exceeded.
        Returns the evicted key, or None.
        """
        if self.capacity <= 0:
            return key

        if key in self.cache:
            self.cache[key] = value
            self.access_order.remove(key)
            self.access_order.append(key)
            return None

        evicted = None
        if len(self.cache) >= self.capacity:
            evicted = self.access_order.pop(0)
            if evicted in self.cache:
                del self.cache[evicted]

        self.cache[key] = value
        self.access_order.append(key)
        return evicted

    def get_status(self):
        """Returns current cache state for dashboard visualization."""
        return {
            "keys": list(self.cache.keys()),
            "access_order": list(self.access_order),
            "size": len(self.cache),
            "capacity": self.capacity
        }
