"""Sổ tồn kho theo mã SKU của Coolmate, hai giải pháp cùng giao diện."""
import timeit


class StockV1:
    """Giải pháp 1. Lỗi: "Không có mã <SKU>", "Không đủ hàng <SKU> (còn <k>)"."""

    def __init__(self):
        self._rows = []                        # list các cặp [sku, số lượng]

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        for pair in self._rows:
            if pair[0] == sku:
                pair[1] += qty
                return pair[1]
        self._rows.append([sku, qty])
        return qty

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        for pair in self._rows:
            if pair[0] == sku:
                if pair[1] < qty:
                    raise ValueError(f"Không đủ hàng {sku} (còn {pair[1]})")
                pair[1] -= qty
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        for pair in self._rows:
            if pair[0] == sku:
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def size(self):
        """Số mã SKU khác nhau."""
        return len(self._rows)

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        return [(pair[0], pair[1]) for pair in self._rows]


class StockV2:
    """Giải pháp 2: bảng băm chaining tự cài (không dùng dict, set), giữ hệ số tải không quá 0,75."""

    def __init__(self):
        self._capacity = 8
        self._buckets = [[] for _ in range(8)]
        self._size = 0

    def _index(self, sku):
        """Tính chỉ số bucket bằng hàm băm đa thức cơ số 31."""
        h = 0
        for ch in sku:
            h = h * 31 + ord(ch)
        return h % self._capacity

    def _resize(self):
        """Gấp đôi số ô khi hệ số tải vượt 0,75."""
        old_buckets = self._buckets
        self._capacity *= 2
        self._buckets = [[] for _ in range(self._capacity)]
        for bucket in old_buckets:
            for pair in bucket:
                self._buckets[self._index(pair[0])].append(pair)

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        bucket = self._buckets[self._index(sku)]
        for pair in bucket:
            if pair[0] == sku:
                pair[1] += qty
                return pair[1]
        bucket.append([sku, qty])
        self._size += 1
        if self._size / self._capacity > 0.75:
            self._resize()
        return qty

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        for pair in self._buckets[self._index(sku)]:
            if pair[0] == sku:
                if pair[1] < qty:
                    raise ValueError(f"Không đủ hàng {sku} (còn {pair[1]})")
                pair[1] -= qty
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        for pair in self._buckets[self._index(sku)]:
            if pair[0] == sku:
                return pair[1]
        raise ValueError(f"Không có mã {sku}")

    def size(self):
        """Số mã SKU khác nhau."""
        return self._size

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        return [(pair[0], pair[1]) for bucket in self._buckets for pair in bucket]


class Store:
    """Có sẵn. Kho: sổ tồn đang dùng."""

    def __init__(self, stock):
        self.stock = stock


def make_store(cls=StockV1):
    """Có sẵn. Kho mẫu: 6 mã."""
    stock = cls()
    for sku, qty in (("AT-BASIC-M", 120), ("AT-BASIC-L", 80), ("QJ-SHORT-M", 45), ("TAT-COTTON", 300), ("AK-GIO-XL", 12), ("QL-JOG-L", 0)):
        stock.add(sku, qty)
    return Store(stock)


def parse(text):
    """(SKU in hoa, số lượng) từ "SKU xSỐ"; SKU 3 đến 15 ký tự chữ, số, gạch ngang; số lượng 1 đến 10000."""
    raw = text.strip()
    parts = raw.split()
    if len(parts) != 2:
        raise ValueError(f"Dòng hàng sai dạng: {raw}")

    sku = parts[0].upper()
    qty_part = parts[1]
    if not (3 <= len(sku) <= 15):
        raise ValueError(f"Dòng hàng sai dạng: {raw}")
    for ch in sku:
        if not (('A' <= ch <= 'Z') or ('0' <= ch <= '9') or ch == '-'):
            raise ValueError(f"Dòng hàng sai dạng: {raw}")

    if len(qty_part) < 2 or qty_part[0] not in ('x', 'X') or not qty_part[1:].isdigit():
        raise ValueError(f"Dòng hàng sai dạng: {raw}")
    qty = int(qty_part[1:])
    if not (1 <= qty <= 10000):
        raise ValueError(f"Dòng hàng sai dạng: {raw}")

    return (sku, qty)


def switch(store, cls):
    """Đổi giải pháp, giữ nguyên mọi mã và tồn."""
    new_stock = cls()
    for sku, qty in store.stock.pairs():
        new_stock.add(sku, qty)
    store.stock = new_stock


def workload(cls, n):
    """Có sẵn. Nhập n mã, rồi n lần xuất kho và n lần tra."""
    s = cls()
    for i in range(n):
        s.add("SKU%06d" % i, 5)
    for i in range(n):
        s.take("SKU%06d" % ((i * 7919) % n), 1)
        s.qty("SKU%06d" % ((i * 104729) % n))


def benchmark(sizes):
    """Mỗi n: (n, ms giải pháp 1, ms giải pháp 2) của workload."""
    rows = []
    for n in sizes:
        ms_v1 = timeit.timeit(lambda: workload(StockV1, n), number=1) * 1000
        ms_v2 = timeit.timeit(lambda: workload(StockV2, n), number=1) * 1000
        rows.append((n, round(ms_v1, 1), round(ms_v2, 1)))
    return rows
