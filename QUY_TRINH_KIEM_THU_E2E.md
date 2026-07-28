# Quy trình kiểm thử CTMS từ đầu đến cuối

## 1. Mục tiêu

Kiểm tra một khách hàng tiềm năng đi hết quy trình:

`Lead → liên hệ → test đầu vào → học thử → học viên → xếp lớp → hóa đơn → thanh toán → hết công nợ`

Nên dùng tên và số điện thoại có chữ/số `TEST` hoặc ghi chú rõ là dữ liệu kiểm thử để dễ xóa sau khi nghiệm thu.

## 2. Chuẩn bị

Chạy ứng dụng:

```powershell
cd E:\Project\ChineseCentre
.\venv\Scripts\python.exe manage.py migrate
.\venv\Scripts\python.exe manage.py sync_role_permissions
.\venv\Scripts\python.exe manage.py runserver
```

Mở `http://127.0.0.1:8000/admin/`. Có thể test từng phần bằng:

- `tuyensinh_01`: lead, tư vấn, test, học thử và chuyển thành học viên.
- `daotao_01`: khóa/lớp, xếp lớp, buổi học và điểm danh.
- `ketoan_01`: hóa đơn, thanh toán và phân bổ thanh toán.
- `admin`: kiểm tra toàn bộ quy trình bằng một tài khoản.

Trước khi kiểm thử cần có:

- Một cấp độ HSK.
- Một khóa học.
- Một giáo viên.
- Một lớp ở trạng thái `Đang tuyển`, `Đã mở` hoặc `Đang học`.

Có thể dùng dữ liệu demo hiện tại hoặc tạo mới. Mã của các bản ghi mới sẽ tự sinh sau khi bấm lưu.

## 3. Tạo lead tuyển sinh

1. Vào **Tuyển sinh (CRM) → Lead tuyển sinh → Thêm lead tuyển sinh**.
2. Xác nhận form không có ô cho phép nhập mã thủ công.
3. Nhập:
   - Họ tên: `E2E Nguyễn Văn An`.
   - Điện thoại: dùng một số chưa tồn tại.
   - Nguồn: `Website` hoặc `Facebook`.
   - Trình độ hiện tại và mục tiêu.
   - Người phụ trách.
   - Trạng thái: `Mới`.
4. Bấm **Lưu và tiếp tục chỉnh sửa**.
5. Kỳ vọng:
   - Hệ thống tạo mã dạng `LD-YYYYMM-0001`.
   - Lead xuất hiện trong dashboard và danh sách tuyển sinh.

## 4. Ghi nhận tư vấn và test đầu vào

1. Trong form lead, thêm một **Lịch sử liên hệ**:
   - Loại: gọi điện.
   - Nội dung và kết quả tư vấn.
   - Hành động tiếp theo.
2. Chuyển trạng thái lead lần lượt sang `Đã liên hệ` rồi `Đã hẹn test`.
3. Thêm **Bài test đầu vào**:
   - Ngày test.
   - Người test.
   - Điểm và trình độ đề xuất.
4. Kỳ vọng trạng thái tự chuyển sang `Đã test` sau khi lưu bài test.
5. Kỳ vọng: lịch sử liên hệ và bài test vẫn còn đầy đủ sau khi tải lại trang.

## 5. Đăng ký và hoàn thành học thử

1. Thêm **Đăng ký học thử** ngay trong lead.
2. Chọn lớp, ngày học thử và trạng thái `Đã tham gia`.
3. Ghi phản hồi của giáo viên, học viên và mức độ phù hợp.
4. Kỳ vọng lead tự chuyển sang `Đã học thử` khi trạng thái buổi thử là `Đã tham gia`.
5. Kỳ vọng: thông tin lớp và phản hồi hiển thị đúng.

## 6. Chuyển lead thành học viên

1. Quay lại danh sách **Lead tuyển sinh**.
2. Chọn lead vừa kiểm thử.
3. Trong danh sách hành động, chọn **Chuyển lead đã chọn thành học viên**.
4. Bấm thực hiện.
5. Kỳ vọng:
   - Lead chuyển sang trạng thái `Đã chuyển đổi`.
   - Trường `Học viên đã chuyển đổi` được gắn đúng.
   - Một học viên mới được tạo với mã `HV-YYYYMM-0001`.
   - Họ tên, điện thoại và email được chuyển sang hồ sơ học viên.
   - Nếu lead chỉ có năm sinh, hệ thống lưu năm đó trong ghi chú; không tự bịa ngày/tháng sinh.
   - Thực hiện hành động lần thứ hai không tạo học viên trùng.

## 7. Xếp học viên vào lớp

1. Mở hồ sơ học viên vừa được tạo.
2. Trong **Đăng ký lớp**, chọn lớp kiểm thử.
3. Chọn trạng thái `Đang học` và người duyệt.
4. Lưu.
5. Kỳ vọng:
   - Học viên xuất hiện trong lớp.
   - Sĩ số lớp tăng thêm một.
   - Không thể đăng ký trùng cùng một học viên vào cùng một lớp.
   - Không thể vượt sĩ số tối đa của lớp.

## 8. Tạo hóa đơn

1. Vào **Tài chính → Hóa đơn → Thêm hóa đơn**.
2. Chọn học viên, đăng ký lớp, lớp học và kỳ thanh toán.
3. Nhập số tiền gốc, giảm giá/điều chỉnh nếu có và hạn thanh toán.
4. Lưu. Không cần chọn người tạo, trạng thái hoặc tự tính công nợ.
5. Kỳ vọng:
   - Mã hóa đơn tự sinh dạng `HD-YYYYMM-0001`.
   - `Số phải trả = Số tiền gốc - Giảm giá + Điều chỉnh`.
   - `Còn nợ = Số phải trả - Đã thanh toán`.
   - Trạng thái tự chuyển theo hạn thanh toán.

## 9. Ghi nhận và phân bổ thanh toán

1. Vào **Tài chính → Thanh toán → Thêm thanh toán**.
2. Chọn đúng học viên, nhập số tiền, ngày thanh toán và hình thức.
3. Đặt trạng thái `Đã xác nhận`. Người tạo, người xác nhận và thời gian xác nhận được tự ghi.
4. Kỳ vọng mã thanh toán dạng `TT-YYYYMM-0001`.
5. Ngay dưới cùng form thanh toán, chọn hóa đơn và nhập số tiền phân bổ.
6. Lưu thanh toán. Không cần mở màn hình phân bổ riêng.
7. Kỳ vọng:
   - Không thể phân bổ sang hóa đơn của học viên khác.
   - Tổng phân bổ không thể vượt số tiền thanh toán.
   - Thanh toán một phần làm hóa đơn chuyển sang `Thanh toán một phần`.
   - Thanh toán đủ làm hóa đơn chuyển sang `Đã thanh toán`.
   - Khi thanh toán đủ: `Còn nợ = 0`.

## 10. Kiểm tra dashboard

Quay lại `http://127.0.0.1:8000/` và xác nhận:

- Lead và tỷ lệ chuyển đổi đã cập nhật.
- Học viên đang học đã tăng.
- Thanh toán mới xuất hiện trong danh sách gần đây.
- Doanh thu đã xác nhận tăng đúng số tiền.
- Công nợ không còn tính hóa đơn đã thanh toán đủ.

## 10.1. Kiểm tra điểm danh nhanh

1. Vào **Đào tạo → Buổi học**.
2. Chọn một hoặc nhiều buổi học.
3. Chọn hành động **Tạo danh sách điểm danh cho buổi đã chọn**.
4. Mở buổi học và cập nhật trạng thái ngay trong bảng học viên.
5. Kỳ vọng:
   - Chỉ học viên đang học trong lớp được tạo dòng điểm danh.
   - Không tạo trùng khi chạy hành động lần thứ hai.
   - Người cập nhật được tự ghi.

## 11. Chạy kiểm thử tự động

```powershell
cd E:\Project\ChineseCentre
.\venv\Scripts\python.exe manage.py test
```

Kết quả đúng phải là:

```text
Ran 16 tests
OK
```

Test tự động có kiểm tra:

- Sinh mã cho toàn bộ 9 loại chứng từ/hồ sơ.
- Không thay đổi mã cũ.
- Không tạo trùng học viên khi chuyển lead nhiều lần.
- Luồng lead đến thanh toán đã xác nhận.
- Đối soát số đã thanh toán, số còn nợ và trạng thái hóa đơn.
- Phân quyền dashboard, đăng nhập, đăng xuất và các trang Admin chính.
