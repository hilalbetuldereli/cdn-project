class PopularityCache:
    def __init__(self, capacity):
        self.capacity = capacity
        self.cache = {}
        self.frequencies = {}
        self.insertion_order = []

    def get(self, key):
        """
        Returns value associated with key, or None.
        Increments the frequency counter of the requested key (even if it is a miss).
        """
        self.frequencies[key] = self.frequencies.get(key, 0) + 1
        return self.cache.get(key)

    def put(self, key, value):
        """
        Inserts/updates key-value pair.
        If cache is full, checks if the requested key's frequency is higher than
        the least popular item in cache. If so, evicts the least popular item.
        If not, rejects the entry (admission filter).
        Returns the evicted key (or key itself if rejected), or None.
        """
        if self.capacity <= 0:
            return key

        if key not in self.frequencies:
            self.frequencies[key] = 1

        if key in self.cache:
            self.cache[key] = value
            return None

        # Admission control & eviction
        if len(self.cache) >= self.capacity:
            # Find item currently in cache with lowest frequency
            min_key = None
            min_freq = float('inf')

            for k in self.cache:
                freq = self.frequencies.get(k, 0)
                if freq < min_freq:
                    min_freq = freq
                    min_key = k
                elif freq == min_freq:
                    # Tie-breaker: oldest inserted
                    if min_key is not None and self.insertion_order.index(k) < self.insertion_order.index(min_key):
                        min_key = k

            new_freq = self.frequencies.get(key, 0)
            if new_freq <= min_freq:
                # The incoming item is not popular enough to replace the least popular item.
                # Reject cache insertion.
                return key

            # Evict the least popular item
            evicted = min_key
            del self.cache[min_key]
            if min_key in self.insertion_order:
                self.insertion_order.remove(min_key)
        else:
            evicted = None

        self.cache[key] = value
        self.insertion_order.append(key)
        return evicted

    def get_status(self):
        """Returns current cache state for dashboard visualization."""
        return {
            "keys": list(self.cache.keys()),
            "frequencies": {k: self.frequencies.get(k, 0) for k in self.cache},
            "size": len(self.cache),
            "capacity": self.capacity
        }
