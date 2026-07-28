# Báo cáo rà soát quy trình vận hành CTMS

## Các luồng đã được rút gọn

### Tuyển sinh

- Người phụ trách lead tự nhận tài khoản đang tạo nếu để trống.
- Thêm lịch sử liên hệ tự chuyển lead từ `Mới` sang `Đã liên hệ`.
- Thêm kết quả test tự chuyển sang `Đã test`.
- Đăng ký học thử tự chuyển sang `Đã đặt học thử`; xác nhận tham gia tự chuyển sang `Đã học thử`.
- Người liên hệ và người test được tự ghi, không cần chọn lại trong inline form.
- Chuyển đổi nhiều lần không tạo trùng học viên.

### Tiếp nhận và xếp lớp

- Học viên mới từ lead ở trạng thái `Chờ xếp lớp`, không bị tính là đang học quá sớm.
- Khi có đăng ký lớp `Đang học`, hồ sơ học viên tự chuyển sang `Đang học`.
- Người duyệt được tự ghi.
- Form dùng tìm kiếm autocomplete thay cho nhập ID.
- Chặn đăng ký trùng và chặn vượt sĩ số tối đa.
- Chặn xếp học viên đang học vào lớp nháp, đã hủy hoặc đã hoàn thành.

### Buổi học và điểm danh

- Giáo viên dự kiến mặc định theo giáo viên chính của lớp.
- Khi hoàn thành buổi học, giáo viên thực tế mặc định theo giáo viên dự kiến.
- Kiểm tra giờ kết thúc phải sau giờ bắt đầu.
- Có hành động tạo toàn bộ danh sách điểm danh từ học viên đang học.
- Điểm danh được chỉnh trực tiếp trong form buổi học.
- Chặn điểm danh học viên không thuộc lớp.

### Giáo viên

- Chặn khung giờ khả dụng bị trùng hoặc giờ kết thúc trước giờ bắt đầu.
- Thù lao tại thời điểm phân công tự lấy từ hồ sơ giáo viên.
- Phân công giáo viên chính đã xác nhận tự đồng bộ về lớp.
- Người duyệt/người xác nhận được tự ghi.

### Hóa đơn và thanh toán

- Mã, người tạo, người xác nhận và thời gian xác nhận tự sinh.
- Số phải trả, đã thu, còn nợ và trạng thái hóa đơn tự tính.
- Phân bổ thanh toán ngay trong form khoản thu.
- Chứng từ là tùy chọn và được lưu qua storage mặc định.
- Chặn phân bổ vượt số tiền hoặc sai học viên.

### Tài liệu

- Tên file, MIME type, kích thước và người tải lên tự ghi.
- Loại hồ sơ được chọn từ danh sách thay vì nhập chuỗi tự do.

## Các cải tiến nên làm ở giai đoạn tiếp theo

1. **Sinh hóa đơn hàng tháng hàng loạt:** xem trước danh sách học viên/khoản tiền trước khi xác nhận.
2. **Nút Thu tiền trên hóa đơn:** tự điền học viên, hóa đơn và số còn nợ.
3. **Sinh lịch buổi học từ lịch lớp:** thay vì thêm từng buổi thủ công.
4. **Bảng điểm danh chuyên dụng:** dạng ma trận một buổi × toàn bộ học viên, tối ưu hơn Django Admin trên điện thoại.
5. **Tự tổng hợp bảng chấm công:** lấy từ các buổi hoàn thành và giáo viên thực tế.
6. **Tự tính tỷ lệ chuyên cần:** theo kỳ đánh giá thay vì nhập tay.
7. **Chọn hồ sơ khi tải tài liệu:** thay `owner_id` bằng ô tìm kiếm đúng loại học viên/lớp/giáo viên.

Các mục trên chưa tự động hóa ngay vì cần chốt thêm chính sách kỳ học, cách tính học phí giữa tháng, quy tắc chấm công và phạm vi kỳ đánh giá.
