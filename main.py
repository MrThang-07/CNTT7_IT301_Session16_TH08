"""Chương trình menu dòng lệnh tồn kho Coolmate. Chạy: python main.py"""
from ton_kho import StockV1, StockV2, make_store, parse, switch, benchmark

SIZES = (2000, 4000, 8000)


def show_menu():
    """Có sẵn. In menu chính."""
    print()
    print("===== COOLMATE - TỒN KHO =====")
    print("1. Tra tồn theo mã")
    print("2. Nhập kho")
    print("3. Xuất kho")
    print("4. Chọn giải pháp sổ tồn")
    print("5. Đo so sánh hai giải pháp")
    print("6. Thoát")


def ask(prompt):
    """Đọc một dòng; hết dữ liệu vào (EOF) thì trả None để thoát êm."""
    try:
        return input(prompt)
    except EOFError:
        return None


def lookup(store):
    """Chức năng 1: tra tồn theo mã."""
    sku = (ask("Mã SKU: ") or "").strip().upper()
    print("%s: tồn %d" % (sku, store.stock.qty(sku)))


def stock_in(store):
    """Chức năng 2: nhập kho."""
    sku, qty = parse(ask("Hàng nhập: ") or "")
    print("Đã nhập %d %s. Tồn: %d" % (qty, sku, store.stock.add(sku, qty)))


def stock_out(store):
    """Chức năng 3: xuất kho."""
    sku, qty = parse(ask("Hàng xuất: ") or "")
    print("Đã xuất %d %s. Tồn: %d" % (qty, sku, store.stock.take(sku, qty)))


def choose_solution(store):
    """Chức năng 4: menu phụ chọn giải pháp, giữ nguyên mã và tồn."""
    print("1. Giải pháp 1 (list các cặp)")
    print("2. Giải pháp 2 (bảng băm chaining)")
    choice = (ask("Chọn giải pháp (1-2): ") or "").strip()
    if choice == "1":
        switch(store, StockV1)
    elif choice == "2":
        switch(store, StockV2)
    else:
        print("Lựa chọn không hợp lệ.")
        return
    name = 1 if choice == "1" else 2
    print("Đang dùng giải pháp %d, giữ %d mã." % (name, store.stock.size()))


def run_benchmark():
    """Chức năng 5: đo hai giải pháp với các cỡ n trong SIZES."""
    print("n | giải pháp 1 (ms) | giải pháp 2 (ms)")
    for n, ms1, ms2 in benchmark(SIZES):
        print("%d | %.1f | %.1f" % (n, ms1, ms2))


def main():
    """Vòng lặp menu: đọc lựa chọn 1-6; lỗi dữ liệu in "Lỗi: <thông báo>"."""
    store = make_store(StockV1)
    actions = {"1": lookup, "2": stock_in, "3": stock_out, "4": choose_solution}
    while True:
        show_menu()
        choice = ask("Chọn chức năng (1-6): ")
        if choice is None or choice.strip() == "6":
            break
        choice = choice.strip()
        try:
            if choice in actions:
                actions[choice](store)
            elif choice == "5":
                run_benchmark()
            else:
                print("Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.")
        except ValueError as error:            # lỗi dữ liệu: báo rồi quay lại menu
            print("Lỗi: " + str(error))
    print("Sổ tồn có %d mã. Tạm biệt!" % store.stock.size())


if __name__ == "__main__":
    main()
