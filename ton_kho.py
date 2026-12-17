"""Sổ tồn kho theo mã SKU của Coolmate, hai giải pháp cùng giao diện."""
import re
import timeit

# Dòng hàng hợp lệ: SKU 3-15 ký tự (chữ, số, gạch ngang), dấu cách, "x", số lượng
_LINE = re.compile(r"([A-Za-z0-9-]{3,15})\s+[xX]([0-9]{1,5})")


def _no_sku(sku):
    """Tạo lỗi mã chưa từng nhập."""
    return ValueError("Không có mã %s" % sku)


def _not_enough(sku, left):
    """Tạo lỗi không đủ hàng."""
    return ValueError("Không đủ hàng %s (còn %d)" % (sku, left))


class StockV1:
    """Giải pháp 1. Lỗi: "Không có mã <SKU>", "Không đủ hàng <SKU> (còn <k>)"."""

    def __init__(self):
        self._rows = []                        # list các cặp [sku, số lượng]

    def _find(self, sku):
        """Duyệt tuần tự tìm cặp của sku; không thấy trả None."""
        for row in self._rows:
            if row[0] == sku:
                return row
        return None

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        row = self._find(sku)
        if row is None:                        # mã mới thì tạo
            self._rows.append([sku, qty])
            return qty
        row[1] += qty
        return row[1]

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        row = self._find(sku)
        if row is None:
            raise _no_sku(sku)
        if row[1] < qty:
            raise _not_enough(sku, row[1])
        row[1] -= qty
        return row[1]

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        row = self._find(sku)
        if row is None:
            raise _no_sku(sku)
        return row[1]

    def size(self):
        """Số mã SKU khác nhau."""
        return len(self._rows)

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        return [(row[0], row[1]) for row in self._rows]


def hash_sku(sku):
    """Hàm băm đa thức (cơ số 31) tự viết, kết quả không âm và cố định giữa các lần chạy."""
    h = 0
    for ch in sku:
        h = (h * 31 + ord(ch)) & 0xFFFFFFFF
    return h


class StockV2:
    """Giải pháp 2: bảng băm chaining tự cài (không dùng dict, set), giữ hệ số tải không quá 0,75."""

    def __init__(self):
        self._capacity = 8
        self._buckets = [[] for _ in range(8)]
        self._size = 0

    def _find(self, sku):
        """Chỉ duyệt đúng một ô (chuỗi); trả cặp [sku, số lượng] hoặc None."""
        for row in self._buckets[hash_sku(sku) % self._capacity]:
            if row[0] == sku:
                return row
        return None

    def _grow(self):
        """Gấp đôi số ô rồi chia lại mọi cặp vào ô mới."""
        new_capacity = self._capacity * 2
        new_buckets = [[] for _ in range(new_capacity)]
        for bucket in self._buckets:
            for row in bucket:
                new_buckets[hash_sku(row[0]) % new_capacity].append(row)
        self._capacity = new_capacity
        self._buckets = new_buckets

    def add(self, sku, qty):
        """Nhập kho qty cái; trả tồn mới."""
        row = self._find(sku)
        if row is not None:
            row[1] += qty
            return row[1]
        if self._size + 1 > 0.75 * self._capacity:   # thêm nữa sẽ vượt 0,75 thì gấp đôi trước
            self._grow()
        self._buckets[hash_sku(sku) % self._capacity].append([sku, qty])
        self._size += 1
        return qty

    def take(self, sku, qty):
        """Xuất kho qty cái; trả tồn còn lại."""
        row = self._find(sku)
        if row is None:
            raise _no_sku(sku)
        if row[1] < qty:
            raise _not_enough(sku, row[1])
        row[1] -= qty
        return row[1]

    def qty(self, sku):
        """Tồn của mã; mã chưa từng nhập thì báo lỗi."""
        row = self._find(sku)
        if row is None:
            raise _no_sku(sku)
        return row[1]

    def size(self):
        """Số mã SKU khác nhau."""
        return self._size

    def pairs(self):
        """List (sku, tồn) theo thứ tự bất kỳ."""
        result = []
        for bucket in self._buckets:
            for row in bucket:
                result.append((row[0], row[1]))
        return result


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
    line = text.strip()
    match = _LINE.fullmatch(line)
    if match is None or not 1 <= int(match.group(2)) <= 10000:
        raise ValueError("Dòng hàng sai dạng: " + line)
    return match.group(1).upper(), int(match.group(2))


def switch(store, cls):
    """Đổi giải pháp, giữ nguyên mọi mã và tồn."""
    new_stock = cls()
    for sku, qty in store.stock.pairs():       # chép từng cặp sang sổ mới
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
    results = []
    for n in sizes:
        ms1 = timeit.timeit(lambda: workload(StockV1, n), number=1) * 1000
        ms2 = timeit.timeit(lambda: workload(StockV2, n), number=1) * 1000
        results.append((n, ms1, ms2))
    return results
