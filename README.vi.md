# MV Maker

**Dựng podcast ngắn** — [Quy trình từ tập phỏng vấn đến gói đăng](docs/podcast-series.vi.md)
gồm tiếng gốc, phụ đề Việt, trích dẫn, minh họa động và đoạn kết bằng nhạc và chữ.

**Biến một bài hát thành MV ca nhạc hoặc video lyric bằng AI agent** - skill cho **Claude Code** và **OpenAI Codex**
(dùng được với mọi agent đọc được `SKILL.md` và chạy được lệnh shell), dựng bằng FFmpeg. [English](README.md)

Bạn mô tả ý tưởng ("mở đầu camera bay thẳng tới cửa, cửa mở đúng câu hát đầu, rồi cảnh xưa ngồi đàn, điệp khúc
trên là ca sĩ hát dưới là fan vẫy lightstick…"). Agent sẽ phân tích bài hát (nhịp, đoạn, thời điểm từng chữ trong lời),
**đề xuất kỹ thuật edit hợp với ý nghĩa lời bài hát**, viết storyboard và render bản nháp (animatic) để bạn duyệt,
tìm và tải clip nguồn, rồi render video cho TikTok, Reels, Shorts hoặc YouTube.

![mv](docs/images/mv-story.jpg)
![blend](docs/images/blend-split.jpg)
![lyrics](docs/images/lyric-styles.jpg)
![kinetic](docs/images/kinetic-lyrics.jpg)
![genre](docs/images/genre-mv.jpg)
![templates](docs/images/lyric-templates.jpg)
![poster](docs/images/poster-9x16.jpg) ![poster](docs/images/poster-16x9.jpg)

*(Các ảnh trên chụp từ footage giả lập của lệnh `mv demo`.)*

## Giải thích một điều hoạt động ra sao: mô tả một câu, ra một video có lời đọc

> Làm video cho kênh của tôi: vì sao trang web sập khi đông người? Bản ngang, có nhạc.

![Một sơ đồ lớn dần theo lời đọc: đông người đổ vào, máy chủ quá tải rồi sập, thêm máy và bộ chia tải thì chạy lại](docs/images/tech-board.webp)

Agent viết kịch bản ngắn, một lệnh lo phần còn lại. Mọi ảnh ở mục này là khung hình cắt từ video đã xuất, dựng từ
[kịch bản này](skills/mv-maker/examples/explain/tech-board.yaml), không chỉnh tay:

| Ngày thường → quá tải → sập → sửa xong, cùng một sơ đồ | Cùng kịch bản, bản dọc 9:16 |
|---|---|
| ![các bước](docs/images/tech-board-steps.jpg) | ![bản dọc](docs/images/tech-board-9x16.jpg) |

| Hai nhân vật trò chuyện, [kịch bản khác](skills/mv-maker/examples/explain/dialogue.yaml), cùng một lệnh |
|---|
| ![nhân vật](docs/images/story-cast.jpg) |

**Công cụ tự lo**: giọng đọc tiếng Việt thu ngay trên máy bạn, tín hiệu và điểm sáng rơi đúng chữ đang đọc, phụ đề, nhạc đổi
theo mạch chuyện, tiếng động cho từng chuyển động và kiểm tra file sau khi xuất.

**Mất bao lâu**, đo trên ví dụ dài 27 giây đó, máy bàn Windows có card NVIDIA:

| Bước | Lệnh | Thời gian |
|---|---|---|
| kiểm tra kịch bản: chữ làm mốc, chữ bị tràn, đoạn đứng hình lâu | `mv make <project> <kịch bản> --check` | 3 giây |
| bản xem thử đầu tiên: giọng, hình, phụ đề, bảng ảnh, đo âm thanh | `mv make <project> <kịch bản>` | 34 giây |
| sửa một câu rồi xem lại (dùng lại 4 trên 5 đoạn giọng) | `mv make <project>` | 26 giây |
| xuất Full HD sau khi bạn duyệt | `mv make <project> --final` | 24 giây |

Âm lượng của bốn bản xuất thử: từ -14,1 đến -14,4 LUFS, đỉnh cao nhất -0,9 dBFS. Một kịch bản cài sẵn bốn lỗi bị chặn trước khi
thu giọng, báo đủ cả bốn kèm tên cảnh. Video dài hơn thì lâu hơn. Nhạc do máy tổng hợp nên còn đơn giản, có thể thay
bằng nhạc của bạn: `music: track.mp3`. Chưa đo được phản ứng của người xem.

**Mỗi kênh nhớ thói quen riêng.** Ghi giọng, khổ hình, nhạc và thư mục nhân vật một lần vào
`channels/<kênh>/channel.yaml`. Sau đó mỗi tập chỉ cần kịch bản: `mv episode make <kênh> <tập> <kịch bản>`.
[Hướng dẫn đầy đủ](skills/mv-maker/reference/tech-night.md). Giọng đọc cần
[VieNeu cài trên máy](skills/mv-maker/reference/vieneu.md), phần hình cần Node 20 trở lên và Chrome hoặc Edge.

## Hướng dẫn nhanh
Tóm lại: **đưa agent đường dẫn audio (và clip của bạn nếu có), nói ý tưởng, duyệt 2 lần.** Agent tự phân tích bài hát,
dựng storyboard, chọn cảnh, thêm hiệu ứng và render.

**Chuẩn bị một lần cho mỗi máy**
1. Cài **FFmpeg** và **Python 3.10+** (hai thứ duy nhất phải tự cài - thư viện Python và font tự cài).
2. Cài skill - Claude Code: `claude plugin marketplace add ngoctri3110/mv-maker` rồi
   `claude plugin install mv-maker@mv-maker`; Codex: clone repo rồi chạy `install.sh` / `install.ps1`.
3. Lần đầu dùng, agent chạy `mv doctor` và **hỏi** trước khi cài thêm phần tùy chọn (vd. `match` - chọn cảnh theo mô
   tả, khoảng 1-4 GB).

**Nơi lưu dự án.** Trong ví dụ dưới đây, `mv` là cách viết tắt của `skills\mv-maker\mv.cmd` trên Windows hoặc `./skills/mv-maker/mv` trên macOS/Linux. Chọn thư mục cá nhân bằng `mv workspace set "<thư mục>"`.
`mv workspace show` cho biết nơi lưu đang dùng. Lựa chọn này dùng lại được ở các phiên sau.

**Làm nhiều kênh hoặc nhiều tập?** Dùng chung một bản cài MV Maker. Xem [Cách lưu tệp theo kênh, chủ đề và video](docs/quan-ly-du-an.md)
để chọn nơi lưu, tạo hồ sơ kênh và mở lại đúng tập đang dựng.

**Làm clip cho thuê phòng?** Chạy `mv rental` để tìm bộ mẫu trong bản cài. Agent đề xuất
`area3d` cho tòa nhà và tiện ích, `city3d` khi so sánh quãng đường tại TP.HCM hoặc chỉ
ảnh khi giới thiệu nội thất. Xem [hướng dẫn tin cho thuê](docs/quan-ly-du-an.md#clip-cho-thuê-phòng).

**Bạn đưa** - đường dẫn audio, cộng với những gì bạn có:
| Bạn đưa | Agent làm |
|---|---|
| Chỉ audio | Lyric video từ mẫu (nền tự sinh), hoặc tự tìm footage trên mạng theo mô tả |
| Audio + 1 ảnh poster | Video lyric kiểu máy phát nhạc |
| Audio + thư mục clip của bạn | Tự chọn đúng đoạn trong từng clip cho từng shot, cắt theo nhịp thể loại, thêm hiệu ứng |
| Audio + clip ca sĩ hát theo bài | Như trên + tự khớp khẩu hình |
| Link YouTube / TikTok / Facebook | Xếp hạng, chỉ tải đúng đoạn khớp sau khi bạn duyệt |

**Agent sẽ hỏi** (chỉ cái còn thiếu): lời bài hát (hoặc tự lấy lời có sẵn thời gian nếu bài đã phát hành), cảm xúc và ý
tưởng cảnh, **nền tảng đăng** (xem bên dưới), cả bài hay bản ngắn, MV có footage / lyric video / video poster.

**Hai lần duyệt**: (1) storyboard + video nháp (khung trống có nhạc và lyric) trước khi tìm hay tải footage;
(2) danh sách clip (kèm lưu ý bản quyền) trước khi tải.

**Ví dụ câu lệnh**
> Làm MV TikTok 9:16 cho `nhac/bai.mp3`, clip của tôi ở `clips/`. Bài ballad buồn về chia tay, điệp khúc muốn cảnh mưa và đường phố đêm.

> Làm video lyric punk cho `song.mp3`, không có footage, phong cách grunge.

> Làm cho TikTok, Reels và YouTube: `song.mp3` + clip ca sĩ hát `perf.mp4`.

**Lưu ý**: render bản cuối mất khoảng bằng thời lượng bài trên CPU 6 nhân (nhanh hơn nhiều nếu có GPU) - có thể dựng
nháp ở máy yếu, render bản cuối ở máy mạnh. Bài hát và footage của người khác có bản quyền: nền tảng có thể tắt
tiếng hoặc chặn - agent sẽ nói rõ trước khi bạn đăng.

### Lên kế hoạch theo nền tảng trước
Trước khi chọn footage, agent hỏi **video sẽ đăng ở đâu** và in kế hoạch (`mv platforms --for tiktok,youtube`):
| | TikTok | Reels | Facebook Reels | Facebook feed | Shorts | YouTube |
|---|---|---|---|---|---|---|
| khung hình | 9:16 | 9:16 | 9:16 | 4:5 | 9:16 | 16:9 |
| dài tối đa | 10 phút | 3 phút | ~90 giây | dài | 3 phút | cả bài |
| hiệu quả nhất | 15-60 giây | 15-90 giây | 15-60 giây | 30 giây-3 phút | 20-60 giây | cả bài |
| tránh đặt chữ ở | trên 10 %, dưới 25 %, phải 14 % | trên 14 %, dưới 35 % | trên 14 %, dưới 35 % | mép | trên 10 %, dưới 25 % | mép |
Kế hoạch quyết định: **các bản cần render** (một bản dựng, đổi khung: `mv render <p> --format 16:9`; bản cắt ngắn đoạn
hook cho nền tảng giới hạn thời lượng: `mv render <p> --cut 0:45-1:30`), **loại footage cần tìm** (chỉ đăng video dọc →
clip dọc; dọc + YouTube → clip ngang 4K, nhân vật ở giữa, để một clip cắt được cả hai khung), **vùng an toàn** (lyric và
tiêu đề tự đặt vào trong), **hook** (hình mạnh nhất trong 1-3 giây đầu) và độ to âm thanh (nền tảng chuẩn hóa về khoảng
-14 LUFS). `mv review` có thêm mục kiểm tra theo nền tảng. Số liệu kiểm tra 11/2026 và thay đổi thường xuyên -
[`reference/platforms.md`](skills/mv-maker/reference/platforms.md).

## Video 2D, 3D và giải thích kỹ thuật

### 132 mẫu Explainer Video

Thư viện gồm 8 nhóm, dùng chung với 8 mẫu riêng của MV Maker. Cài Node.js 20 trở lên, Chrome
hoặc Edge và chạy lệnh cài gói dưới đây một lần ở thư mục gốc. Giữ thư mục
`vendor/explainer-video` cùng repo để chạy ngoại tuyến.

```powershell
npm.cmd ci --prefix skills/mv-maker/motion --ignore-scripts
.\skills\mv-maker\mv.cmd styles gallery --provider explainer
.\skills\mv-maker\mv.cmd styles list --collection ai-dev
.\skills\mv-maker\mv.cmd styles preview explainer:llm-transformer-3d --format 9:16 --duration 6
.\skills\mv-maker\mv.cmd explain projects/transformer skills/mv-maker/examples/explain/transformer.yaml
.\skills\mv-maker\mv.cmd review projects/transformer
.\skills\mv-maker\mv.cmd render projects/transformer --mode proxy
```

Mở `<workspace>/previews/explainer/gallery-all.html`, tìm theo tên hoặc nhóm và bấm vào ảnh để xem chuyển động.
Các nhóm gồm `product`, `shorts`, `ai-dev`, `investigations`, `business`, `science`, `mindset` và `cinema`.
Với kịch bản tiếng Việt, thêm `--style explainer:auto --collection ai-dev --tts` vào lệnh `explain`
để chọn mẫu theo từ khóa và căn thời lượng theo VieNeu. Có thể bỏ `--collection` để tìm trong cả 8 nhóm.

Chọn `mode: original` để giữ chữ gốc hoặc thay nhãn Canvas bằng `replace`. Chế độ `adapt` đưa tiêu đề
và dữ liệu của bạn lên hình. Cần kiểm tra lại các biểu đồ, chữ trong hình ảnh và bản đồ vẽ sẵn.
Xem [hướng dẫn tùy chỉnh](skills/mv-maker/reference/explainer-video.md) và
[kịch bản mẫu](skills/mv-maker/examples/explain/transformer.yaml).

### Mười một mẫu riêng của MV Maker

MV Maker có mười một mẫu chuyển động cho chữ theo nhạc, tranh giấy, ảnh ghép minh họa, sơ đồ hệ thống,
mạng nơ-ron 3D, tuyến đường minh họa và biểu đồ. Có thể dùng chung timeline với footage, Wan và Blender.
Sau khi cài MV Maker, cần thêm Node.js 20 trở lên và Chrome hoặc Edge nếu dùng các mẫu này.

```powershell
npm.cmd ci --prefix skills/mv-maker/motion --ignore-scripts
.\skills\mv-maker\mv.cmd styles gallery
.\skills\mv-maker\mv.cmd explain projects/network skills/mv-maker/examples/explain/network.yaml
.\skills\mv-maker\mv.cmd review projects/network
.\skills\mv-maker\mv.cmd render projects/network --mode proxy --format 9:16
```

Mở `<workspace>/previews/local/index.html` để xem mẫu ngang và dọc. Ví dụ mặc định không có âm thanh.
Thêm `--audio voice.wav` vào lệnh `explain` để dùng bản thu. Nếu mỗi cảnh có một tệp WAV, dùng
`--timing timing.json --audio-dir public` với tên tệp tương đối trong từng cảnh.

Lệnh `explain` đọc được các dạng `story.json`, `script.json`, `timing.json`, `film.json` của ytbclaude
và `listing.json` của rental-video. Công cụ chuyển nội dung, nhịp và thời gian thành storyboard có thể sửa.
Nhân vật, hiệu ứng tùy biến, mã JS và giọng đọc của dự án gốc cần xử lý riêng. Xem
[hướng dẫn và giới hạn](skills/mv-maker/reference/motion.md).

## Thuyết minh tiếng Việt bằng VieNeu-TTS

MV Maker dùng lại môi trường VieNeu của ytbclaude. Chạy một lần trong PowerShell ở thư mục gốc
của MV Maker, chỉnh đường dẫn nếu hai dự án nằm ở vị trí khác nhau.

```powershell
$tts = Resolve-Path ..\ytbclaude\hai-nhan-vat\tts-venv\Scripts\python.exe
.\skills\mv-maker\mv.cmd voices --tts-python "$tts" --remember
```

Lưu ví dụ sau thành `bai-hoc.yaml` với mã hóa UTF-8. Mỗi cảnh có thể chọn giọng riêng.

```yaml
title: Máy tính nhìn thấy gì?
lang: vi
voice: "Hải Đăng"
react: none
scenes:
  - id: intro
    style: paper-story
    title: Một bức ảnh
    tts: "Khi bạn gửi một bức ảnh, máy tính nhìn thấy gì?"
  - id: model
    style: neural-3d
    title: Mạng nơ-ron
    voice: "Ngọc Huyền"
    tts: "Mạng nơ ron xử lý các con số qua nhiều lớp, rồi đưa ra dự đoán."
```

```powershell
.\skills\mv-maker\mv.cmd explain projects/bai-hoc bai-hoc.yaml --tts
.\skills\mv-maker\mv.cmd review projects/bai-hoc
.\skills\mv-maker\mv.cmd render projects/bai-hoc --mode proxy
.\skills\mv-maker\mv.cmd srt projects/bai-hoc
```

Cũng có thể dùng `script.json` của ytbclaude hoặc `script.txt` với mỗi đoạn trên một dòng.
Độ dài WAV quyết định thời lượng cảnh. Phụ đề có mốc theo cảnh. Sửa trường `tts` của từng cảnh
trong `storyboard.yaml`, rồi chạy `mv tts projects/bai-hoc` để đọc lại các đoạn thay đổi.
Tùy chọn `--voice "Ngọc Huyền"` áp dụng cho toàn bộ lời đọc. Dùng `--gap 0.45` để thêm ít nhất
0,45 giây nghỉ sau mỗi đoạn. Xem [hướng dẫn VieNeu](skills/mv-maker/reference/vieneu.md).

## Tính năng
- **Duyệt storyboard trước, dựng sau**, 2 bước duyệt: storyboard + video nháp (chưa cần footage), rồi danh sách clip nguồn.
- **Phân tích bài hát**: tempo, beat, đoạn cao trào; thời gian từng chữ (Whisper) khớp với lời *bạn* đưa.
- **Đề xuất kỹ thuật**: catalogue ~45 kỹ thuật MV; agent đọc ý nghĩa bài hát và đề xuất ⭐ phương án chính + phương án khác cho từng đoạn, kèm lý do.
- **Bố cục**: toàn khung, chia đôi trên/dưới & trái/phải **viền mềm**, 3 tầng, khung trong khung, khung ngang trên nền blur, poster.
- **Chồng mờ** nhiều video (screen, overlay, soft light…), độ mờ, blur.
- **Màu**: 10 bộ màu (teal-orange, kodak, golden, moody, bleach, noir, pastel, matte, cyberpunk, cold-blue), vintage, phim cũ,
  VHS, đen trắng, glow, bloom, light leak, hạt phim, RGB split…
- **Preset phong cách**: `preset: tiktok-remix` (hoặc cinematic-ballad, kpop-stage, lofi-chill, rap-kinetic,
  wedding-romance, edm-neon, vintage-90s, rock-grunge, rnb-night, pop-bright).
- **Nhịp**: cắt theo beat, zoom nảy / nháy sáng / rung theo beat, slow-motion, **velocity edit** (chậm đúng beat, nhanh giữa
  các beat), 35+ kiểu chuyển cảnh (thêm zoom-blur, xoay, film burn, strobe), lyric nảy / sáng theo beat.
- **Từ poster và vài tấm ảnh**: `mv analyze` đọc phong cách bài hát (thể loại khả dĩ, cảm xúc, giọng, tempo; có thể
  bật model AudioSet để nhận diện bằng máy học), `mv stills` tìm các chi tiết đáng zoom vào, máy quay ảo (đẩy vào, kéo ra,
  lia, zoom chi tiết) và **parallax 2.5D** (tùy chọn) biến mỗi ảnh tĩnh thành nhiều shot sống động.
- **Footage nhiều nguồn thành một bộ phim**: tự khớp màu giữa các máy quay/nguồn, dùng file LUT `.cube`, khung dọc **tự
  bám theo nhân vật** khi cắt từ video ngang, chống rung, khử nhiễu, tăng tương phản cục bộ, upscale AI (tùy chọn), cảnh báo
  nguồn bị phóng to quá mức. Hoàn thiện kiểu phim nhựa: halation, flare anamorphic, hạt phim, bụi, rung khung, méo ống kính.
  Cảnh đặc trưng: **chữ chạy phía sau người** (tách người bằng MediaPipe, tùy chọn).
- **Lyric**: phụ đề (song ngữ), karaoke tô màu, hiện từng chữ, đánh máy, chữ lớn xếp tầng, neon, cuộn kiểu Apple Music,
  grunge (chữ thô kiểu punk), dải giấy cắt dán, bút dạ quang tô theo lời hát, kinetic (từ khóa thật lớn, chữ so le).
- **Dựng như MV chuyên nghiệp theo thể loại** (`genre: pop`): ballad, pop, K-pop, rap, EDM, rock, indie, R&B, mỗi thể
  loại có độ dài shot cho từng đoạn, tỉ lệ performance / câu chuyện và điểm cắt riêng. Mỗi shot ghi `role`
  (performance, câu chuyện, b-roll) và `size` (toàn → cận). `mv check` (có sẵn trong `storyboard.md`) cảnh báo lỗi
  jump cut, thiếu đổi cỡ cảnh, đoạn cắt quá chậm/nhanh, cắt lệch beat, 3 giây đầu thiếu hook, điệp khúc cuối không dồn.
  **Khớp khẩu hình**: `mv sync` so tiếng của clip ca sĩ với bài hát, rồi `lipsync: true` giữ khớp ở mọi cú cắt (như dựng
  multi-cam). `cut_lead: 1f` cắt sớm 1 frame so với beat; **title card** kiểu MV chính thức và **end card**.
- **Mẫu lyric video**: `mv auto <project> --template lv-grunge` dựng cả video lyric từ lời bài hát - kinetic, grunge,
  cozy, giấy, glow, khối màu tối giản, cinematic, CRT retro - với **nền tự sinh** (khói, bokeh, giấy, grunge, khối màu,
  CRT, gradient; không cần footage), đổi cảnh theo bài, bộ màu (theme), thanh spectrum, lyric hiện sớm để hát theo.
- **Nền chuyển động theo beat (shader GPU)**: đường hầm neon, warp xuyên không, lưới retro, cực quang, mực loang,
  bokeh có chiều sâu, kính vạn hoa, vòng spectrum, sóng xung kích mỗi beat, địa hình 3D raymarch và kim loại lỏng -
  mỗi khung hình đi theo nhịp, đồng hồ beat, năng lượng bass / mid / high và spectrum của bài (`gen: "tunnel:$1,$2,$a"`,
  template `lv-pulse`). Tự viết GLSL với cùng các đầu vào. Supersampling + motion blur cho bản final trên GPU mạnh;
  GPU nào có OpenGL 3.3 cũng chạy, không có thì tự lùi về nền FFmpeg.
- **Cảnh 3D bằng Blender** (tuỳ chọn, cho máy mạnh): vũ công trên sân khấu với đèn quét trong khói và đám đông nhún
  theo nhịp, multi-cam ảo đổi góc mỗi ô nhịp - mannequin dựng sẵn hoặc **nhân vật chibi hoạt hình vừa hát vừa nhảy**,
  **nhân vật có rig của bạn** (vòng nhảy retime khớp beat, hoặc gắn vũ đạo theo beat lên xương) hay **nhân vật anime
  từ VRoid Studio (.vrm)**, cel-shading + viền mực và **hát nhép theo giọng hát** trên shape key khuôn mặt; tiêu đề và lời hát 3D bay vào từng chữ; bìa đĩa than trượt ra và
  quay; bay qua thành phố đêm. Render nền trong suốt để ghép vũ công 3D lên footage (`blend: alpha`). Eevee cho tốc độ,
  Cycles (OptiX / CUDA / HIP / Metal) cho mức `ultra`.
- **Tự chấm và bản A/B**: `mv critique` xem bản render như một đạo diễn - shot tĩnh ở đoạn nhạc mạnh, đoạn "chết",
  hook 3 giây yếu, lyric khó đọc, chữ đè mặt, hai shot giống nhau, màu nhảy gắt - và ghi các sửa an toàn; `mv match`
  chọn cảnh động cho đoạn mạnh; `mv variants` cắt bản 15 / 30 s / full, mở bằng cao trào của bài và lặp vòng liền mạch,
  kèm ảnh bìa, để thử bản nào giữ người xem tốt hơn.
- **Học theo trend**: `mv trends` tìm các video edit đang hot (tìm YouTube Shorts, link TikTok / Reels) và
  `mv reference` đo cách chúng được dựng - độ dài shot tính theo beat, cắt trúng beat, chuyển cảnh flash / zoom / whip,
  nhịp zoom / rung / flash, velocity, kiểu chữ, màu, hook - thành kế hoạch cho bài của bạn. Chỉ học cách dựng; video
  tham khảo bị xoá sau khi phân tích.
- **Poster player**: 1 ảnh poster → video lyric có nền blur, bìa, tên bài/ca sĩ, sóng nhạc, thanh tiến trình, khung lyric chạy.
- **Tìm footage**: tìm YouTube, tải đúng đoạn cần, ảnh lưới khung hình có timecode để agent *nhìn* và chọn điểm cắt.
- **Chọn cảnh theo ý nghĩa** (miễn phí, chạy trên máy, SigLIP 2): mô tả hình ảnh (`look_for: "mưa trên cửa kính ban
  đêm"`) → `mv scout` xếp hạng clip trên mạng và **tìm đúng giây có cảnh khớp trong video YouTube trước khi tải** (chỉ
  tải đoạn đó); link TikTok / Facebook / Instagram bạn dán cũng được xếp hạng. `mv match` tự chọn cảnh + điểm vào từ
  **kho clip của bạn** cho mọi shot `layers: auto`, không lặp cảnh; `mv auto --template pop-bright --genre pop` dựng
  sẵn khung shot theo nhịp thể loại.
- **Dựng nhanh**: cache từng shot, bản nháp 540p, bản cuối dùng x264 / NVENC / QuickSync / AMF / VideoToolbox.
- **Xuất bản trong một lệnh**: `mv deliver` render mọi bản theo nền tảng và bản cắt ngắn (bắt đầu/kết thúc đúng ô nhịp,
  có fade âm thanh), xuất phụ đề `.srt`, chọn frame đẹp nhất làm thumbnail YouTube / ảnh bìa dọc kèm tên bài theo font
  MV, soạn sẵn mô tả có ghi nguồn, và kiểm tra từng file (khung đen, đứng hình, lệch tiếng, độ to, thời lượng so với
  giới hạn nền tảng).
- **Tiết kiệm token cho agent**: SKILL.md gọn (~2k token), `mv context` tóm tắt đúng phần cần thay vì đọc cả tài liệu,
  `plan.yaml` ngắn tự bung ra từng shot, `mv proof` (cả bản dựng trong 1 ảnh), `mv status` khi tiếp tục phiên mới, output
  lệnh gọn - giảm khoảng 60-70 % token mỗi MV mà chất lượng giữ nguyên.
- **Font & kiểu chữ**: dùng **bất kỳ font Google Fonts** nào (`"Kanit:900i"`, `"Archivo:900i@125"`), tự tải khi cần,
  có catalogue theo phong cách và ngôn ngữ (Latin, tiếng Việt, Thái, Nhật, Hàn, Trung, Ả Rập, Hindi…).
  Agent **bắt font theo poster**: chọn vài font gần giống, lấy màu từ ảnh (`mv palette`), render ảnh xem trước
  câu lyric thật bằng từng font để bạn chọn (`mv fonts preview`), rồi áp IN HOA, màu, viền, bóng, độ nghiêng (`typo`).
  Tự kiểm tra font có đủ dấu tiếng Việt.

## Cần có
- **FFmpeg** để phân tích/dựng (Windows: `winget install Gyan.FFmpeg` · macOS: `brew install ffmpeg` · Linux: `apt install ffmpeg`). Installer vẫn có thể cài skill/runtime trước khi có FFmpeg và sẽ báo rõ phần render đang chờ công cụ này.
- **Python 3.10+**
- CPU thường là đủ (bài 4 phút 1080×1920 render ≈ bằng thời lượng bài trên i5 6 nhân). GPU chỉ giúp Whisper và encode nhanh hơn.

### Kiểm tra máy (`mv doctor`)
Mỗi máy một cấu hình, nên lần đầu dùng agent sẽ chạy `mv doctor`: đo CPU/RAM/GPU/ổ đĩa, kiểm tra FFmpeg đủ filter,
**encode thử từng bộ encode phần cứng** (NVENC, QuickSync, AMF, VideoToolbox), benchmark render và lưu `machine.json`.
Sau đó render tự dùng encoder nhanh nhất chạy được, Whisper tự chọn model/thiết bị phù hợp. Nó cũng đề xuất nâng cấp
(Whisper chạy GPU, cập nhật driver, tách giọng demucs, yt-dlp mới, FFmpeg bản đầy đủ) và **agent sẽ hỏi bạn trước khi cài bất cứ thứ gì**.

### Không cài trùng
Mỗi bản skill (plugin, `.claude/skills` trong project, `~/.agents/skills` cho Codex) vốn tự tạo môi trường Python
~0,8 GB riêng. Mặc định `mv doctor` chỉ xem thư mục skill, project và PATH. **Khi bạn đồng ý**, agent chạy
`mv doctor --scan machine` (chỉ đọc) để tìm các bản mv-maker khác, môi trường Python/conda đã có đủ thư viện,
FFmpeg bản đầy đủ, font đã cài, model Whisper/Demucs đã tải - rồi đề xuất **dùng lại**: `--use-shared` (một môi
trường chung `~/.mv-maker/venv` cho mọi bản), `--use-python <path>` (dùng env có sẵn, mv-maker không bao giờ sửa env
không phải của nó), `--use-ffmpeg <path>`, `--remove-local-venv` (giải phóng dung lượng sau khi chuyển).

## Quản lý dung lượng

Chạy các lệnh sau từ thư mục gốc của repo. Dùng `doctor --share-runtime` một lần ở bản đã hoạt động
để các bản clone mới trên cùng máy dùng chung Python, Blender, Real-ESRGAN, mô hình tách nền và
VieNeu đã cấu hình. Giữ lại thư mục cài đặt nguồn. Công cụ chỉ ghi đường dẫn vào `~/.mv-maker`.

```powershell
.\skills\mv-maker\mv.cmd doctor --share-runtime
.\skills\mv-maker\mv.cmd storage projects
.\skills\mv-maker\mv.cmd clean projects/bai-hoc --mode proxy
.\skills\mv-maker\mv.cmd clean projects/bai-hoc --mode proxy --apply
.\skills\mv-maker\mv.cmd demo all --force --temporary
```

Lệnh `clean` mặc định chỉ liệt kê tệp. Khi thêm `--apply`, lệnh dọn cache có thể tạo lại,
giữ video đã xuất, giọng đọc, nguồn và các đoạn phim mà CapCut hoặc Premiere có thể đang dùng.
Chế độ `--temporary` tạo từng demo trong thư mục riêng rồi giữ lại ba khung hình để kiểm tra.
Xem thêm [hướng dẫn lưu trữ và khôi phục](skills/mv-maker/reference/storage.md).

## Cài đặt
**Claude Code (plugin):**
```bash
claude plugin marketplace add ngoctri3110/mv-maker
claude plugin install mv-maker@mv-maker
```
**Claude Code và/hoặc Codex (từ bản clone):**
```bash
git clone https://github.com/ngoctri3110/mv-maker.git && cd mv-maker
sh install.sh                                          # macOS / Linux
powershell -ExecutionPolicy Bypass -File install.ps1   # Windows
```
Lệnh này liên kết skill vào `~/.claude/skills/` và `~/.agents/skills/` (Codex) rồi cài thư viện + font. Nếu máy chưa có FFmpeg, phần skill/runtime vẫn được cài; chạy `mv doctor` sau khi cài FFmpeg để bật render.

**Chạy thử** bằng `skills/mv-maker/mv demo all` (Windows dùng `skills\mv-maker\mv.cmd demo all`) để tạo 12 video mẫu trong `projects/demo-*` với dữ liệu giả lập.

## Cách dùng
Nói với agent, ví dụ:

> Làm MV TikTok 9:16 cho `song.mp3`, lời bên dưới. Intro: flycam bay tới cửa, cửa mở đúng câu đầu.
> Verse: cảnh xưa ngồi đàn. Điệp khúc: trên là ca sĩ hát, dưới là fan vẫy lightstick, cảm giác hoài niệm.

> Làm video lyric từ `poster.jpg` và `song.mp3`, bản 9:16 và 16:9, lyric karaoke.

> Làm MV pop chuyên nghiệp: tôi có clip ca sĩ hát (`perf.mp4`) và vài clip câu chuyện.

> Làm video lyric punk cho `song.mp3`, không có footage, phong cách grunge.

Quy trình chi tiết: [`skills/mv-maker/SKILL.md`](skills/mv-maker/SKILL.md) · kỹ thuật:
[`techniques.md`](skills/mv-maker/reference/techniques.md) · thể loại: [`genres.md`](skills/mv-maker/reference/genres.md) · chọn cảnh: [`matching.md`](skills/mv-maker/reference/matching.md) · lyric: [`lyrics.md`](skills/mv-maker/reference/lyrics.md) ·
storyboard: [`storyboard-schema.md`](skills/mv-maker/reference/storyboard-schema.md)

### Tạo cảnh AI bằng Wan

Khai báo nguồn `wan` trong [storyboard](skills/mv-maker/reference/storyboard-schema.md) rồi đặt ID nguồn vào
`src` của shot. Dùng `prompt` để tạo cảnh từ mô tả, hoặc thêm `image` để tạo chuyển động từ ảnh có sẵn.
Sau khi duyệt storyboard, chạy `mv wan <dự-án> [id-nguồn]`. Clip MP4 tự xuất hiện trong timeline khi chạy
`mv render <dự-án> --mode proxy`. Các clip đã có được giữ lại, nên dùng ID mới cho phiên bản khác.

MV Maker dùng lại ComfyUI đang chạy trên máy hoặc tự khởi động bản đã cài trong `local-video/ComfyUI`.
Cần có sẵn model Wan 2.2 TI2V-5B, UMT5 và VAE.

## Bản quyền & sử dụng có trách nhiệm
Nhạc và video trên YouTube/TikTok/Facebook thường có bản quyền; tải về có thể vi phạm điều khoản nền tảng. Nền tảng
nhận diện được cả bài hát lẫn footage (Content ID…): video có thể bị claim, tắt tiếng, chặn hoặc không kiếm tiền được.
Hãy dùng footage tự quay, có xin phép, có giấy phép / Creative Commons / kho miễn phí (Pexels, Pixabay, Mixkit) và
điền cột `rights:` trong storyboard trước khi đăng. Bạn chịu trách nhiệm với nội dung mình đăng.

## Giấy phép
[MIT](LICENSE)
