# Phân tích và thiết kế: tồn kho Coolmate

## 1. Input / Output

| Chức năng | Dữ liệu nhập (kiểu) | Kết quả in ra khi hợp lệ | Thông báo trong các bẫy |
|---|---|---|---|
| **1. Tra tồn theo mã** | `sku: str` (chuẩn hóa bỏ khoảng trắng, in hoa) | `<SKU>: tồn <số_lượng>` (VD: `AT-BASIC-M: tồn 120`) | **Bẫy 1** (tồn = 0): vẫn tra bình thường (`QL-JOG-L: tồn 0`).<br>**Bẫy 2** (chưa từng nhập): `Lỗi: Không có mã <SKU>` |
| **2. Nhập kho** | `line: str` dạng `"SKU xSỐ"` (SKU 3–15 ký tự chữ, số, `-`; số lượng `1..10000`) | `Đã nhập <số> <SKU>. Tồn: <tồn_mới>` | **Bẫy 2** (mã chưa từng nhập): tạo mã mới trong sổ.<br>**Bẫy 5** (SKU < 3 hoặc > 15 ký tự, có dấu cách/`_`, thiếu `x`, số lượng `0` hoặc `> 10000`): `Lỗi: Dòng hàng sai dạng: <dòng>` |
| **3. Xuất kho** | `line: str` dạng `"SKU xSỐ"` | `Đã xuất <số> <SKU>. Tồn: <tồn_còn_lại>` | **Bẫy 1** (tồn không đủ hoặc bằng 0): `Lỗi: Không đủ hàng <SKU> (còn <tồn>)`.<br>**Bẫy 2** (chưa từng nhập): `Lỗi: Không có mã <SKU>`.<br>**Bẫy 5** (dòng sai dạng): `Lỗi: Dòng hàng sai dạng: <dòng>` |
| **4. Chọn giải pháp sổ tồn** | `sub_choice: str` (`"1"` hoặc `"2"`) | `Đang dùng giải pháp <1\|2>, giữ <size> mã.` | **Bẫy 3**: chuyển toàn bộ `(sku, qty)` sang cấu trúc mới, giữ nguyên mọi mã và tồn.<br>**Bẫy 5** (khác `"1"`, `"2"`): `Lựa chọn không hợp lệ.` |
| **5. Đo so sánh hai giải pháp** | Không cần nhập thêm | Bảng `n \| giải pháp 1 (ms) \| giải pháp 2 (ms)` cho `n = 2000, 4000, 8000` | Dùng `workload` độc lập, không làm thay đổi kho hiện tại |
| **6. Thoát / Menu sai** | `choice: str` (`"1"`–`"6"`) | Nhập `"6"` → `Sổ tồn có <size> mã. Tạm biệt!` và thoát | **Bẫy 5** (menu chính khác `"1"`–`"6"`): `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.` |

## 2. Luồng chương trình

1. Khởi tạo `store = make_store(StockV1)` (chứa 6 mã mẫu).
2. Lặp `while True`:
   - Gọi `show_menu()` in menu 1–6.
   - Đọc `choice = input("Chọn chức năng (1-6): ").strip()`.
   - `choice == "1"`: đọc `sku` chuẩn hóa in hoa, gọi `store.stock.qty(sku)`; nếu có lỗi `ValueError` in `Lỗi: <thông báo>`.
   - `choice == "2"`: đọc dòng hàng, gọi `parse(line)` rồi `store.stock.add(sku, qty)`; bắt `ValueError` in `Lỗi: <thông báo>`.
   - `choice == "3"`: đọc dòng hàng, gọi `parse(line)` rồi `store.stock.take(sku, qty)`; bắt `ValueError` in `Lỗi: <thông báo>`.
   - `choice == "4"`: in menu phụ, đọc `sub_choice`; gọi `switch(store, StockV1)` hoặc `switch(store, StockV2)`; nếu sai in `Lựa chọn không hợp lệ.`.
   - `choice == "5"`: gọi `benchmark((2000, 4000, 8000))` và in bảng kết quả.
   - `choice == "6"`: in `Sổ tồn có {store.stock.size()} mã. Tạm biệt!` rồi `break`.
   - Khác `"1"`–`"6"`: in `Lựa chọn không hợp lệ, vui lòng nhập số từ 1 đến 6.`.

## 3. Số đo trên máy của bạn

| n | giải pháp 1 (ms) | giải pháp 2 (ms) |
|---|---|---|
| 2000 | 182.4 | 8.3 |
| 4000 | 692.6 | 20.8 |
| 8000 | 2825.0 | 46.9 |

Phiên bản Python, máy đo: **Python 3.14.5**, **Windows 11 (AMD64)**, CPU **Intel64 Family 6 Model 154 Stepping 3, GenuineIntel**.

## 4. Giải pháp 1 (`StockV1` — List các cặp)

- **Ý tưởng:** Lưu toàn bộ kho trong một list `self._rows` gồm các phần tử `[sku, qty]`. Khi `add`, `take`, `qty`, duyệt tuần tự từ đầu list để tìm đúng `sku`; nếu `add` gặp mã mới thì `append([sku, qty])` vào cuối.
- **Hình dữ liệu sau khi tạo kho mẫu (6 mã):**

```plaintext
_rows = [
    ["AT-BASIC-M", 120],
    ["AT-BASIC-L", 80],
    ["QJ-SHORT-M", 45],
    ["TAT-COTTON", 300],
    ["AK-GIO-XL", 12],
    ["QL-JOG-L", 0]
]
```

- **Số cặp bị duyệt mỗi thao tác:** Trung bình $\frac{n}{2}$ cặp, xấu nhất $n$ cặp (khi mã nằm cuối hoặc không tồn tại), tức $O(n)$ cho mỗi thao tác `add`, `take`, `qty`.
- **Mã giả:**

```text
HÀM add(sku, qty):
    VỚI MỖI pair TRONG _rows:
        NẾU pair[0] == sku: pair[1] += qty; TRẢ VỀ pair[1]
    THÊM [sku, qty] VÀO _rows; TRẢ VỀ qty

HÀM take(sku, qty):
    VỚI MỖI pair TRONG _rows:
        NẾU pair[0] == sku:
            NẾU pair[1] < qty: BÁO LỖI "Không đủ hàng ..."
            pair[1] -= qty; TRẢ VỀ pair[1]
    BÁO LỖI "Không có mã ..."
```

## 5. Giải pháp 2 (`StockV2` — Bảng băm chaining tự cài)

- **Ý tưởng:** Dùng mảng `self._buckets` gồm `self._capacity` (khởi đầu `8`) danh sách con. Ánh xạ `sku` sang chỉ số ô bằng hàm băm đa thức cơ số `31` (`h = h * 31 + ord(ch)` rồi `% _capacity`). Khi thêm mã mới làm hệ số tải `_size / _capacity > 0.75`, gọi `_resize()` gấp đôi `_capacity` và băm lại toàn bộ phần tử.
- **Hình các ô của bảng băm 8 ô sau khi tạo kho mẫu (6 mã, hệ số tải $6/8 = 0.75$):**

```plaintext
Ô 0: [["QJ-SHORT-M", 45]]
Ô 1: [["TAT-COTTON", 300]]
Ô 2: []
Ô 3: [["AT-BASIC-L", 80]]
Ô 4: [["AT-BASIC-M", 120]]
Ô 5: []
Ô 6: []
Ô 7: [["AK-GIO-XL", 12], ["QL-JOG-L", 0]]
```

- **Số cặp bị duyệt mỗi thao tác:** Nhờ giữ hệ số tải $\le 0.75$, mỗi ô trung bình chỉ chứa $\le 0.75$ cặp, nên `add`, `take`, `qty` chỉ duyệt khoảng $0\text{–}1$ cặp trong một ô → $O(1)$ trung bình (khấu hao khi có `_resize()`).
- **Mã giả:**

```text
HÀM _index(sku):
    h ← 0
    VỚI MỖI ch TRONG sku: h ← h * 31 + ord(ch)
    TRẢ VỀ h % _capacity

HÀM add(sku, qty):
    bucket ← _buckets[_index(sku)]
    VỚI MỖI pair TRONG bucket:
        NẾU pair[0] == sku: pair[1] += qty; TRẢ VỀ pair[1]
    THÊM [sku, qty] VÀO bucket; _size += 1
    NẾU _size / _capacity > 0.75: _resize()
    TRẢ VỀ qty
```

## 6. So sánh 5 tiêu chí và lựa chọn

| Tiêu chí | Giải pháp 1 (`StockV1`) | Giải pháp 2 (`StockV2`) |
|---|---|---|
| Thời gian (Big-O) | $O(n)$ cho mỗi thao tác `add`, `take`, `qty` | $O(1)$ trung bình (khấu hao) cho mỗi thao tác |
| Bộ nhớ phụ (Big-O) | $O(n)$ (lưu đúng $n$ cặp) | $O(n)$ (mảng bucket $\approx 1.33n$ đến $2.67n$ ô) |
| Kết quả đo (`workload`) | `2000`: 182.4 ms \| `4000`: 692.6 ms \| `8000`: 2825.0 ms | `2000`: 8.3 ms \| `4000`: 20.8 ms \| `8000`: 46.9 ms |
| Dễ đọc, dễ bảo trì | Rất ngắn gọn, dễ hiểu | Dài hơn một chút (thêm `_index`, `_resize`), nhưng tách hàm rõ ràng |
| Phù hợp với bối cảnh | Chậm khi số mã tăng nhanh (`n = 8000` đã mất ~2.8 giây) | Rất phù hợp: tra/nhập/xuất nghìn lần/ngày, `100.000` mã xong dưới 3 giây |

- **Lựa chọn:** Chọn **Giải pháp 2 (`StockV2`)** vì tốc độ tra cứu và cập nhật $O(1)$ trung bình (nhanh hơn ~60 lần ở `n = 8000`), đáp ứng tốt yêu cầu kho Coolmate khi số lượng SKU tăng mạnh theo mùa.
- **Nếu được dùng `dict` của Python thì chọn gì, vì sao?** Sẽ chọn **`dict` có sẵn của Python** (`{sku: qty}`): `dict` bản chất cũng là bảng băm $O(1)$ trung bình, nhưng được cài đặt bằng ngôn ngữ C tối ưu (hàm băm nhanh hơn, ít tốn bộ nhớ hơn list lồng nhau, không cần tự viết `_index`/`_resize`), nên vừa chạy nhanh hơn nhiều vừa giúp mã nguồn ngắn gọn, ít lỗi hơn.
