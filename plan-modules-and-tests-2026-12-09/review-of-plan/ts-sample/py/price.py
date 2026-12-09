def total(items):
    return sum(items)

class Cart:
    def __init__(self):
        self.items = []
    def sum(self):
        return total(self.items)
