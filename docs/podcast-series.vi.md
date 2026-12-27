# Dựng một tập podcast theo cách làm của Vế Sau

Dùng khi muốn biên tập một cuộc phỏng vấn thành video dọc. Mục tiêu là chọn đúng
một câu chuyện, giữ giọng thật và giúp khán giả rút ra một điều có ích.

## Câu lệnh giao việc cho tập sau

> Làm tập tiếp theo của Vế Sau bằng MV Maker. Đọc hồ sơ kênh, danh sách tập và phản hồi có thật.
> Tiếp tục bản đang dở nếu có. Tìm bản phỏng vấn gốc, kiểm tra ai nói câu nào.
> Giữ đối đáp, giọng Anh và phụ đề Việt. Đề xuất một điều người xem có thể tự nhận ra.
> Chỉ dùng minh họa khi hình giúp giải thích lời nói. Kết bằng nhạc và chữ trong 8–15 giây.
> Cho tôi xem phân cảnh, bản nháp và nguồn cần dùng để duyệt. Sau duyệt, kiểm tra từng điểm
> nối, xuất gói Full HD có phiên bản, cập nhật mục lục kênh và để tôi tự đăng.

## Viết từ phần kết

1. Chọn một người xem cụ thể. Họ đang lo gì, sắp phải quyết định điều gì?
2. Đọc cả câu hỏi lẫn câu trả lời. Tách chuyện đã xảy ra, ví dụ giả định và dự báo.
3. Viết một câu rút ra từ chính mạch đối thoại. Có thể thử bỏ tên khách mời để kiểm tra
   xem ý này còn đáng gửi cho người khác không.
4. Đặt một câu hỏi mà khán giả có thể trả lời bằng một trải nghiệm thật. Nếu ví dụ mới
   cần giải thích dài hơn chính bài học, chuyển nó sang bài đăng hoặc tập khác.
5. Lập bảng cảnh, mỗi dòng có mốc phim, mốc nguồn, tên người nói, phụ đề, hình và lý do đổi cảnh.
   Xin duyệt phân cảnh kèm bản dựng thử. Trình riêng nguồn và quyền sử dụng trước khi tải.
   Được duyệt dựng chưa đồng nghĩa với được phép đăng lại.

## Bài học từ các tập trước

| Tình huống | Quyết định biên tập |
|---|---|
| Tập 01 bị cụt lời cuối | Giữ hết âm cuối và phản ứng rồi mới chuyển sang câu hỏi. |
| Tập 02 dễ biến thành bài giảng lập trình | Giữ mạch đối đáp. Đưa minh họa vào đúng lúc người nói giải thích. |
| Tập 03 chuyển từ giả định sang chuyện tài khoản | Đặt nhãn thời gian và ngữ cảnh khi đổi chủ đề. |
| Tập 04 có hai giọng cùng nói | Chọn một câu trọn ý khác để mở. Nghe lại cả chỗ đoạn đó xuất hiện lần hai. |
| Tập 04 có hai mốc dự báo | Giữ biểu đồ gốc để đối chiếu. Đánh dấu rõ ví dụ giả định khi dùng mười ô để giải thích trung vị. |
| Tập 05 đổi giọng đột ngột | Để nhạc chạy qua câu cuối. Hiện chữ theo ba nhịp, giữ yên câu hỏi đủ lâu để đọc. |

## Ví dụ đoạn kết 0 → 20

Điền khối sau vào **editorial.yaml**, giữ các mục khác từ mẫu. Dòng đầu nêu tình huống,
dòng thứ hai rút ra bài học. Câu hỏi cuối thuộc về ban biên tập.

```yaml
lang: vi
reflection:
  - |-
    Có thể bạn phải đổi mục tiêu.
    Nhưng bạn đâu phải bắt đầu từ số 0.
  - Nếu ngày mai đổi nghề, bạn sẽ mang theo gì từ 20 năm ấy?
seconds: 11.36
kinetic:
  label: VẾ SAU
  at: [2.88, 5.76]
  pivot: ["0", "20"]
```

Hai mốc tính từ đầu đoạn kết, có thể chỉnh theo nhạc. Đặt số trong dấu nháy.
Bỏ pivot nếu chữ tự nó đã đủ mạnh. Không thêm con số chỉ để tạo hiệu ứng.
Với câu dài, xuống dòng thủ công trong câu hỏi hoặc viết gọn để đọc được trên điện thoại.
Thời lượng theo từng tập, không ép theo tỷ lệ.

## Dùng CLI trên Windows

Chạy từ thư mục gốc repo. Thay đường dẫn bằng thư mục thực có dossier.yaml.
Nếu đã có editorial.yaml, bỏ qua lệnh khởi tạo. Các tệp riêng của tập cũ được giữ nguyên.

```powershell
$mv = "$PWD/skills/mv-maker/mv.cmd"
& $mv workspace show
& $mv episode list ve-sau
$p = "D:/VideoStudio/channels/ve-sau/episodes/06-example"
& $mv editorial $p --init --kinetic
# Điền nội dung và danh sách cắt trước khi kiểm tra.
& $mv status $p --dossier
& $mv editorial $p
& $mv dossier $p --check
& $mv dossier $p --sheet
& $mv dossier $p --listen
# Chỉ xuất sau duyệt. Chuẩn bị post.txt trong thư mục tập.
& $mv dossier $p --mode final --bundle v01 --cover-at 2.2 --post post.txt --listen
```

- Nghe tệp **.joins.wav** và đối chiếu **.joins.tsv** với bản phim. Công cụ gom điểm nối
  và cảnh báo đoạn nguồn lặp. Người dựng vẫn cần nghe để phát hiện hai người nói cùng lúc,
  lỗi cắt âm hoặc dịch lệch. Xem thêm một lượt khi tắt tiếng.
- Mở **out/releases/**. Kiểm tra ảnh bìa trích từ khung hình, phụ đề cuối, tên nhân vật,
  dấu tiếng Việt và nguồn. Ảnh bìa là khung phim, có thể thiết kế riêng khi cần.
- Chọn phiên bản mới cho lần sửa sau. Ghi đường dẫn vào index.md, trạng thái duyệt, quyền
  và tình trạng đăng. Kiểm tra liên kết sau khi chép sang thư mục đăng.
- Sau 24 giờ và 7 ngày, ghi tỷ lệ xem đến phần kết, lượt lưu và chia sẻ trên 1.000 lượt xem,
  bình luận có tình huống thật. Chỉ so cùng nền tảng, tuổi bài và độ dài tương tự.
  Ghi một điều giữ, một điều bỏ và một biến muốn thử cho tập tới.

[Xem cấu hình đầy đủ](../skills/mv-maker/reference/podcast-series.md) ·
[Thử bằng tư liệu giả lập](../skills/mv-maker/examples/dossier/demo.py) ·
[Mẫu minh họa 10 ô](../skills/mv-maker/examples/dossier/distribution.yaml)

