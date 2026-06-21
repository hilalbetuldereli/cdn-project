class FIFOCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.queue = []

    def get(self, key):
        """Returns the value associated with key, or None if not found."""
        return self.cache.get(key)

    def put(self, key, value):
        """
        Inserts/updates the key-value pair.
        Evicts the oldest key if capacity is exceeded.
        Returns the evicted key, or None if no eviction occurred.
        """
        if self.capacity <= 0:
            return key

        if key in self.cache:
            self.cache[key] = value
            return None

        evicted = None
        if len(self.cache) >= self.capacity:
            evicted = self.queue.pop(0)
            if evicted in self.cache:
                del self.cache[evicted]

        self.cache[key] = value
        self.queue.append(key)
        return evicted

    def get_status(self):
        """Returns current cache state for dashboard visualization."""
        return {
            "keys": list(self.cache.keys()),
            "queue": list(self.queue),
            "size": len(self.cache),
            "capacity": self.capacity
        }
