from price import total, Cart

def cart_with(*n):
    c = Cart()
    c.items = list(n)
    return c

def test_adds():
    assert total([1, 2]) == 3

class TestCart:
    def test_sum(self):
        assert cart_with(1, 2).sum() == 3
