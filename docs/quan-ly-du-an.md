# Quản lý kênh, chủ đề và video trên máy

**Cài MV Maker một lần. Mỗi video có một thư mục riêng.** Nếu chỉ làm một video, dùng
`workspace path ten-video` để lấy đường dẫn trong thư viện cá nhân. Khi làm nhiều tập, chọn một nơi lưu ổn định rồi tổ chức như dưới đây.
Bạn có thể giữ nguyên các video cũ.

## Cấu hình lần đầu và mở lại ở phiên sau

Khi bạn yêu cầu tạo dự án mới, agent kiểm tra nơi lưu bằng `workspace show`.
Nếu chưa có lựa chọn, bạn có thể dùng mặc định hoặc chọn thư mục khác. Việc mở một cửa sổ chat
không tự chạy lệnh. Có thể tự lưu lựa chọn một lần bằng PowerShell từ thư mục gốc của repo.

```powershell
$mv = '.\skills\mv-maker\mv.cmd'
& $mv workspace show
& $mv workspace set (Join-Path $HOME 'Video Studio')
& $mv workspace path video-dau-tien
```

`workspace set` kiểm tra quyền ghi rồi lưu đường dẫn tuyệt đối trong `~/.mv-maker/workspace.json`
(hoặc thư mục do `MV_MAKER_HOME` chỉ định). Đổi nơi lưu không di chuyển dữ liệu cũ.
`workspace path` chỉ trả về đường dẫn video lẻ. Truyền đường dẫn này cho `new` hoặc `explain`.
Video dựng nằm ở `out/` của từng dự án. Bản xem thử template và thư viện mẫu nằm trong
`previews/` của nơi lưu đã chọn, trừ khi có `--out`.

## Chọn nơi lưu

- **Kênh và chủ đề** mặc định nằm trong `~/Video Studio/`. Dấu `~` là thư mục cá nhân
  của người đang dùng máy. CLI tạo thư mục khi bạn tạo kênh, chủ đề hoặc tập đầu tiên.
  Dùng cùng một nơi lưu dù chạy lệnh ở thư mục nào hay cập nhật bản cài.
- **Video lẻ và demo** có thể dùng `projects/` trong bản clone. Git bỏ qua thư mục này,
  nhưng xóa bản clone cũng có thể làm mất video trong đó.
- **Dữ liệu cũ** vẫn ở nguyên chỗ. Nếu đã dùng `projects/channels/`, chạy
  `channel list --root projects` từ thư mục gốc của repo và dùng cùng tùy chọn cho các lệnh sau.
  Để giữ dữ liệu riêng tư, chọn nơi lưu ngoài các repo Git và sao lưu riêng.

```text
Video Studio/
├── shared/                             # Tài nguyên được phép dùng cho nhiều kênh
└── channels/
    ├── cho-thue-phong/
    │   ├── CHANNEL.md                  # Phong cách, khán giả, quy tắc của kênh
    │   ├── assets/                     # Logo, nhạc hiệu, mẫu của riêng kênh
    │   ├── index.md                    # Danh sách tập và trạng thái
    │   └── topics/
    │       ├── khu-vuc-a/
    │       │   ├── TOPIC.md            # Cách trình bày riêng cho khu vực này
    │       │   └── episodes/
    │       │       ├── 001-phong-ban-cong/
    │       │       └── 002-studio/
    │       └── binh-thanh/
    └── bac-si-tech/
        └── topics/
            ├── ai/
            └── java/
```

**Khi nào tách kênh?** Nếu vẫn dùng cùng tên thương hiệu, khán giả và giọng kể, thêm chủ đề.
Nếu chỉ đổi căn phòng, thêm tập. Bản dọc và ngang của cùng một tập dùng chung tư liệu.
Có thể bỏ cấp chủ đề nếu kênh chỉ có một loạt video. Dùng tên ngắn, chữ thường, nối bằng dấu
gạch ngang. Giữ mã tập ổn định kể cả khi đổi tiêu đề đăng bài.

## Tạo kênh đầu tiên

Có thể gửi nguyên yêu cầu sau cho agent và thay tên theo ý bạn.

> Dùng nơi lưu mặc định. Tạo kênh cho-thue-phong, chủ đề khu-vuc-a.
> Kiểm tra thư mục đã có trước. Tạo hồ sơ kênh, thư mục tài nguyên và danh sách tập nếu còn thiếu.
> Để trống thông tin chưa biết. Chưa tạo video hoặc di chuyển dữ liệu cũ.

Mẫu `CHANNEL.md` để dùng lại cho các tập sau

```md
# Cho thuê phòng
- Khán giả: người đi làm tìm phòng gần nơi làm việc.
- Định dạng: video dọc 9:16, 30–45 giây, lời Việt.
- Thứ tự: điểm nổi bật → vị trí → ảnh thật → tổng chi phí → liên hệ.
- Tài nguyên: assets/logo-v2.png. Ghi nguồn và quyền sử dụng trong assets/credits.md.
- Kiểm tra trước khi đăng: xác minh giá, ẩn địa chỉ riêng, ghi rõ cảnh 3D minh họa.
```

Chỉ ghi phần khác biệt vào `TOPIC.md`. Ví dụ, một khu vực ưu tiên mốc gần trường học.
Giá từng phòng, ảnh và kịch bản nằm trong tập. Trong `index.md`, mỗi tập có thể là một dòng
như `[KV-001](topics/khu-vuc-a/episodes/001-phong-ban-cong/) | Đang dựng | v02`.

## Tạo và tìm lại dự án bằng CLI

Chạy các ví dụ dưới đây từ thư mục gốc của repo. CLI ưu tiên `--root` của lệnh hiện tại,
sau đó đến biến môi trường `MV_WORKSPACE`, lựa chọn đã lưu, cuối cùng là `~/Video Studio/`.
Nếu muốn dùng ổ khác, đặt `MV_WORKSPACE` thành đường dẫn tuyệt đối trên máy của bạn.
Đường dẫn tương đối được tính từ thư mục đang chạy lệnh.
Tên thư mục dùng chữ thường a–z, số và dấu gạch ngang. Viết tên hiển thị có dấu trong hồ sơ.

**Windows PowerShell**

```powershell
$mv = '.\skills\mv-maker\mv.cmd'
& $mv channel new cho-thue-phong
& $mv topic new cho-thue-phong khu-vuc-a
& $mv episode new cho-thue-phong khu-vuc-a 001-phong-ban-cong

& $mv channel list
& $mv topic list cho-thue-phong
& $mv episode list cho-thue-phong khu-vuc-a
$episode = & $mv episode path cho-thue-phong khu-vuc-a 001-phong-ban-cong
if ($LASTEXITCODE -eq 0) { & $mv status "$episode" }
```

**macOS / Linux**

```sh
./skills/mv-maker/mv episode new cho-thue-phong khu-vuc-a 001-phong-ban-cong
episode=$(./skills/mv-maker/mv episode path cho-thue-phong khu-vuc-a 001-phong-ban-cong) &&
  ./skills/mv-maker/mv status "$episode"
```

- `channel new` tạo `shared/`, thư mục kênh, `CHANNEL.md`, `assets/`, `topics/` và `index.md`.
- `topic new` thêm `TOPIC.md` và `episodes/`. Các lệnh tạo tự bổ sung cấp cha còn thiếu.
- `episode new` tạo bộ tệp chuẩn của `mv new` cùng `exports/` và ghi liên kết vào `index.md`.
  Kênh chỉ có một loạt video có thể bỏ tên chủ đề, ví dụ `episode new bac-si-tech 001-mo-dau`.
  Tập khi đó nằm ngay tại `channels/bac-si-tech/episodes/001-mo-dau/`.
- `episode list cho-thue-phong` liệt kê mọi tập trong kênh. Thêm tên chủ đề để lọc.
  `episode path` trả về đường dẫn đầy đủ cho `status`, `review` và các lệnh dựng.
- Chạy lại lệnh tạo giữ nguyên hồ sơ, storyboard và trạng thái đã sửa. Nếu thư mục tập
  đã tồn tại nhưng thiếu `storyboard.yaml`, lệnh dừng để bạn kiểm tra. Trạng thái và phiên
  bản sau khi tạo do bạn hoặc agent cập nhật trong `index.md`. Agent đọc hồ sơ kênh và
  chủ đề để áp dụng vào brief và storyboard.

### Tập giải thích 2D hoặc 3D

Dùng trực tiếp lệnh dưới đây cho tập mới. Bỏ qua `episode new` vì lệnh đó tạo sẵn storyboard nhạc.

```powershell
$scriptFile = 'skills/mv-maker/examples/explain/transformer.yaml'
& $mv episode explain bac-si-tech ai 001-mo-hinh $scriptFile --format 9:16 --check
```

Kiểm tra danh sách cảnh, mã mẫu, chế độ và khoảng thời gian rồi bỏ `--check` để tạo tập.
Ghi đầy đủ `explainer:<id>` nếu muốn mẫu gốc. Chế độ `original` giữ nhãn gốc, `adapt`
dùng chữ tùy chỉnh. Lệnh kiểm tra chưa chạy giọng đọc hoặc dựng hình. Cần xem bản nháp
trước khi duyệt. Mở lại bằng `episode path` và `status`.

## Clip cho thuê phòng

Chạy `mv rental` để kiểm tra bộ mẫu. Nếu chỉ chép thư mục skill, bạn vẫn có thể
lên kịch bản. Để dựng, dùng bản cài liên kết với repo đầy đủ hoặc đặt `MV_RENTAL_DIR`
trỏ đến đường dẫn tuyệt đối của thư mục `rental-video` trong repo đó.

Với tin mới, dùng `mv topic new cho-thue-phong khu-vuc-a` rồi nối `episodes/001` vào đường
dẫn chủ đề trả về. Từ gốc repo chạy `python rental-video/make.py new "<đường dẫn tuyệt đối của tập>"`.
Điền `listing.json`, chép ảnh vào `img/` và ghi liên kết vào `index.md` của kênh.
Mở lại bằng `mv episode path cho-thue-phong khu-vuc-a 001`. Giữ tin cũ ở vị trí ban đầu.
Không chạy `mv new` trong thư mục tin đăng.

Mẫu mặc định có cảnh `area3d`, ảnh và bảng giá. Để mở bằng góc quay quanh nhà,
đặt cảnh `area3d` đầu tiên và thêm `"area3d": {"openingOrbit": true, "floors": 5}`
ở cấp ngoài cùng của tin nếu nhà có 5 tầng. Mô hình chỉ minh họa. Xác minh vị trí
và tiện ích trước khi dựng. Xem [hướng dẫn chi tiết](../rental-video/SKILL.md).

## Khi hoàn thành hoặc đổi máy

1. Giữ bản gốc dùng chung ở một nơi. Chép đúng phiên bản logo, nhạc hoặc mẫu đã dùng vào tập
   khi cần dựng lại độc lập. Ghi nguồn, giấy phép và phiên bản MV Maker vào brief.
2. Giữ bản xuất đã duyệt trong `exports/` của tập, ví dụ `gv-001_9x16_v02.mp4`. Cập nhật
   trạng thái và liên kết trong danh sách tập. Lưu trữ tập cũ tại chỗ để giữ đường dẫn.
3. Sao lưu hồ sơ, tư liệu gốc, tệp dựng, lời, giấy phép và bản xuất sang ổ khác.
   Kiểm tra bản sao và các liên kết tới ổ ngoài trước khi dọn cache. Git bỏ qua tệp không có nghĩa
   là đã sao lưu hay mã hóa. Tách thông tin khách hàng và khóa API khỏi thư mục chia sẻ.
4. Khi cập nhật MV Maker, chỉ cập nhật bản cài chung. Nếu đổi máy, khôi phục thư mục dữ liệu,
   sửa đường dẫn tuyệt đối nếu có và thử mở một tập bằng `mv status` rồi kiểm tra tư liệu.
