# Phân tích và thiết kế: tồn kho Coolmate

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| 1. Tra tồn | Mã SKU (chuỗi, không phân biệt hoa thường; được đổi sang chữ hoa) | `AT-BASIC-M: tồn 120` | Bẫy 1: mã tồn 0 vẫn in `QL-JOG-L: tồn 0`. Bẫy 2: `Lỗi: Không có mã AT-BASIC-S` |
| 2. Nhập kho | Dòng `SKU xSỐ` (chuỗi) | `Đã nhập 30 AT-BASIC-S. Tồn: 30` (mã mới thì tạo) | Bẫy 5: `Lỗi: Dòng hàng sai dạng: AT x5` (SKU ngắn, có dấu cách/gạch dưới, thiếu `x`, số lượng 0 hoặc > 10.000, dòng rỗng) |
| 3. Xuất kho | Dòng `SKU xSỐ` (chuỗi) | `Đã xuất 12 AK-GIO-XL. Tồn: 0` | Bẫy 1: `Lỗi: Không đủ hàng AK-GIO-XL (còn 0)`. Bẫy 2: `Lỗi: Không có mã XYZ`. Bẫy 5: `Lỗi: Dòng hàng sai dạng: <dòng>` |
| 4. Chọn giải pháp | Menu phụ: số 1 hoặc 2 (chuỗi) | `Đang dùng giải pháp 2, giữ 7 mã.` (mã và tồn giữ nguyên, Bẫy 3) | Bẫy 5: `Lựa chọn không hợp lệ.` |
| 5. Đo | Không nhập; n = 2.000, 4.000, 8.000 | Bảng `n | giải pháp 1 (ms) | giải pháp 2 (ms)` | Không có |
| 6. Thoát | Không | `Sổ tồn có 7 mã. Tạm biệt!` | Không có |
| Menu chính | Số 1 đến 6 (chuỗi) | Chạy chức năng tương ứng | `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.` |

Bẫy 4 (bảng băm lớn dần): giải pháp 2 với 100.000 mã vẫn xong dưới 3 giây, hệ số tải luôn ≤ 0,75.

## 2. Luồng chương trình

```
store = make_store(StockV1)
lặp mãi:
    in menu chính; đọc lựa chọn
    nếu là "6" (hoặc hết dữ liệu vào): thoát vòng lặp
    thử:
        "1": sku = đọc, in hoa; in "sku: tồn qty(sku)"
        "2": (sku, q) = parse(dòng); in "Đã nhập ..." với add(sku, q)
        "3": (sku, q) = parse(dòng); in "Đã xuất ..." với take(sku, q)
        "4": đọc 1 hoặc 2 -> switch(store, StockV1/StockV2); in "Đang dùng ..."; khác thì in "Lựa chọn không hợp lệ."
        "5": in bảng benchmark([2000, 4000, 8000])
        khác: in "Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6."
    bắt ValueError: in "Lỗi: " + thông báo   # không dừng chương trình
in "Sổ tồn có <size> mã. Tạm biệt!"
```

parse(dòng): cắt khoảng trắng hai đầu; khớp nguyên dòng với `SKU(3-15 ký tự chữ/số/-)` + dấu cách + `x` + số; không khớp hoặc số lượng ngoài 1..10.000 thì báo `Dòng hàng sai dạng: <dòng>`; trả (SKU in hoa, số lượng).

## 3. Số đo trên máy của bạn

Python 3.12.3, một lần chạy `workload` cho mỗi n:

| n | giải pháp 1 (ms) | giải pháp 2 (ms) |
|---|---|---|
| 2000 | 91.1 | 11.1 |
| 4000 | 364.4 | 22.1 |
| 8000 | 1470.5 | 47.5 |

Nhận xét: n tăng gấp đôi thì giải pháp 1 chậm khoảng 4 lần (tăng theo n²), giải pháp 2 chỉ khoảng 2 lần (tăng theo n). Ở n = 8000 giải pháp 2 nhanh hơn khoảng 30 lần.

## 4. Giải pháp 1

**Ý tưởng:** giữ list các cặp `[sku, số lượng]`. Mỗi thao tác (`add`, `take`, `qty`) duyệt tuần tự từ đầu list để tìm sku.

**Hình dữ liệu sau khi tạo kho mẫu:**

```
_rows = [["AT-BASIC-M", 120], ["AT-BASIC-L", 80], ["QJ-SHORT-M", 45],
         ["TAT-COTTON", 300], ["AK-GIO-XL", 12], ["QL-JOG-L", 0]]
```

**Mã giả:**

```
find(sku): với mỗi cặp trong rows: nếu cặp[0] == sku trả cặp; hết list trả None
add:  cặp = find; nếu None thì thêm [sku, qty] vào cuối; ngược lại cặp[1] += qty; trả tồn mới
take: cặp = find; None -> lỗi "Không có mã"; cặp[1] < qty -> lỗi "Không đủ hàng"; cặp[1] -= qty
qty:  cặp = find; None -> lỗi "Không có mã"; trả cặp[1]
```

**Số cặp bị duyệt mỗi thao tác** (kho có k mã): mã có sẵn thì trung bình khoảng k/2, xấu nhất k; mã không có thì đúng k (duyệt hết). Nhập mã mới cũng duyệt k cặp rồi mới thêm. Vậy mỗi thao tác O(k).

## 5. Giải pháp 2 (các ô của bảng băm)

**Ý tưởng:** bảng băm chaining tự cài. Hàm băm đa thức cơ số 31 trên mã ký tự, chỉ số ô = băm % số ô. Mỗi ô là một list ngắn các cặp `[sku, số lượng]`, nên chỉ duyệt đúng một ô. Trước khi thêm mã mới, nếu số mã sau khi thêm vượt 0,75 × số ô thì gấp đôi số ô và chia lại mọi cặp, nhờ đó hệ số tải luôn ≤ 0,75.

**Hình các ô sau khi tạo kho mẫu (8 ô, 6 mã, hệ số tải 6/8 = 0,75, chưa phải gấp đôi):**

| Ô | Nội dung |
|---|---|
| 0 | [QJ-SHORT-M, 45] |
| 1 | [TAT-COTTON, 300] |
| 2 | (trống) |
| 3 | [AT-BASIC-L, 80] |
| 4 | [AT-BASIC-M, 120] |
| 5 | (trống) |
| 6 | (trống) |
| 7 | [AK-GIO-XL, 12] -> [QL-JOG-L, 0] (va chạm, nối chuỗi) |

**Mã giả:**

```
find(sku): duyệt chuỗi ở ô băm(sku) % số_ô; trả cặp hoặc None
add:  cặp = find; có thì cộng dồn;
      không có: nếu (size + 1) > 0,75 * số_ô thì grow(); thêm vào cuối chuỗi ô; size += 1
grow: số_ô *= 2; chia lại mọi cặp vào ô mới theo băm % số_ô mới
take, qty: như giải pháp 1 nhưng dùng find của bảng băm
```

**Số cặp bị duyệt mỗi thao tác:** chỉ các cặp trong một ô. Với hệ số tải ≤ 0,75, trung bình khoảng 1 đến 1,4 cặp, độc lập với k. Việc gấp đôi tốn O(k) nhưng hiếm (mỗi lần số ô tăng gấp đôi), chia đều ra vẫn là O(1) trung bình cho mỗi lần nhập.

## 6. So sánh 5 tiêu chí và lựa chọn

| Tiêu chí | Giải pháp 1 (list các cặp) | Giải pháp 2 (bảng băm chaining) |
|---|---|---|
| Tốc độ tra, nhập, xuất | O(k) mỗi thao tác; n = 8000 mất 1470,5 ms | O(1) trung bình; n = 8000 mất 47,5 ms |
| Khi số mã tăng (mùa mới) | Chậm theo bình phương (n gấp đôi thì thời gian gấp khoảng 4) | Tăng gần tuyến tính (n gấp đôi thì gấp khoảng 2) |
| Bộ nhớ | Gọn: chỉ các cặp | Tốn thêm các ô trống (số ô ≥ k/0,75) và list rỗng |
| Độ phức tạp của code | Rất đơn giản, khó sai | Phức tạp hơn: hàm băm, chia lại khi gấp đôi, giữ hệ số tải |
| Độ ổn định thời gian | Dễ hiểu, thời gian dự đoán được theo k | Thỉnh thoảng một lần nhập chậm vì phải gấp đôi; nếu băm dồn vào một ô thì xấu nhất O(k) |

**Lựa chọn:** chọn **giải pháp 2** cho kho thật vì số mã tăng nhanh và có hàng nghìn thao tác mỗi ngày; giải pháp 1 chỉ hợp khi kho rất nhỏ (vài chục mã) hoặc cần code đơn giản nhất.

**Nếu được dùng `dict`:** mình chọn `dict` của Python. Nó cũng là bảng băm nhưng cài bằng C, nhanh hơn bản tự cài, đã được kiểm chứng kỹ (xử lý va chạm, tự tăng kích thước), code ngắn hơn nhiều (`d[sku] = d.get(sku, 0) + qty`), nên ít lỗi hơn. Bảng băm tự cài ở đây chỉ để hiểu cách hoạt động bên trong.
