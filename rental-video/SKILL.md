---
name: video-phong-tro
description: "Làm video dọc 9:16 (TikTok/Reels/Shorts) giới thiệu phòng trọ, nhà, căn hộ cho thuê kiểu bản đồ minh họa: bản đồ OSM thật zoom vào địa chỉ, các mốc gần đó, ảnh phòng có chú thích nội thất, bảng chi phí, giọng đọc VieNeu và phụ đề karaoke. Dùng khi người dùng gửi ảnh phòng + địa chỉ/kịch bản và muốn clip giới thiệu nhà/phòng cho thuê, video đăng tin, hoặc nhắc tới listing-video."
---

# Video giới thiệu phòng cho thuê (bản đồ + ảnh + giọng VieNeu)

Dùng thư mục rental-video của bản MV Maker dùng chung. Với Video Studio, lấy đường dẫn tuyệt đối
bằng lệnh `mv episode path <kênh> [chủ-đề] <tập>` của MV Maker rồi truyền đường dẫn có dấu nháy
thay cho <slug> khi gọi `python rental-video/make.py`. Nhạc và hiệu ứng nằm trong assets/audio/
của kênh. Không chạy `mv new` trong tập đã có listing.json.

Với tin mới, lấy thư mục từ `mv topic new <kênh> <chủ-đề>` rồi thêm `episodes/<mã-tập>`.
Chạy `python rental-video/make.py new "<đường-dẫn-tuyệt-đối-của-tập>"` từ gốc repo.
Các lệnh sau dùng cùng đường dẫn thay cho <slug>. Mỗi tập có `listing.json`, `img/`,
`build/` và `out/`. Tên ngắn <slug> chỉ dành cho bố cục cũ `listings/<slug>/`.

Dùng `listing-template.json` làm mẫu trống. Đặt dữ liệu riêng trong Video Studio.

Với tin mới, dùng mẫu trống `listing-template.json`, không tìm tin cũ làm mẫu.
Mặc định đề xuất `area3d` → ảnh phòng → chi phí khi có vị trí và tiện ích đã xác minh.
So sánh hành trình tại TP.HCM dùng `city3d`. Chỉ chiếu ảnh thì mỗi ảnh dùng một cảnh `photo`.
`tiles` là thẻ biểu tượng và chữ. Nếu chỉ dùng ảnh hoặc bảng giá, bỏ khối `place`
và bỏ qua hai bước `locate`, `osm`.
Nếu người dùng không muốn bản đồ, bỏ cả thẻ kết có bản đồ. Duyệt kịch bản và bản xem trước
với người dùng trước khi xuất bản cuối.

## Chọn kiểu video trước

| Người dùng gửi | Kiểu | Lệnh tạo |
|---|---|---|
| Ảnh + địa chỉ, muốn thấy vị trí, tiện ích | bản đồ (mặc định) | `make.py new <tập>` |
| Kịch bản đối thoại 2 người | `"style": "duo"` | `make.py new <tập>` rồi thêm `style`, `cast` |
| Kịch bản 3 người, có cãi nhau hoặc cú lật | drama | `make.py new <tập> drama` |

### Làm nhanh một video drama

1. `make.py new "<tập>" drama`, rồi `make.py photos "<tập>" <các ảnh gốc>`: chép ảnh thành `img/1.jpg`... và vẽ `build/photos.jpg`
   có lưới 0..1. Xem **một ảnh** này để chia ảnh cho cảnh và đọc `x`, `y` của callout. Soi người, biển số, bóng trong gương;
   thấy thì che mờ trước khi dùng.
2. Điền mọi `TODO` trong `listing.json`. Mẫu đã có sẵn giọng, tốc độ, nét mặt, dáng, cảm xúc, chỗ chen lời, chỗ ngắt nhạc.
   Thêm bớt câu hay cảnh tùy kịch bản. Đổi tên nhân vật thì đổi cả trong `cast`, `who` và `others`.
3. `make.py act "<tập>"`: thu 2-3 lượt mỗi câu, máy nghe lại, giữ lượt vừa rõ vừa nhiều ngữ điệu. Dòng có `<- LISTEN` thì sửa
   cách viết trong `tts` hoặc thu lại `make.py act "<tập>" 7 12`.
4. `make.py sheet "<tập>"`: sửa hết `PROBLEM`, xem `build/sheet.jpg` (nhãn đè nhau, che đồ đạc).
5. `make.py draft "<tập>"`: ra `out/<tập>_nhap.mp4`, tự kiểm tra file, và `build/draft.jpg` để soát. Gửi người dùng duyệt.
6. Duyệt rồi mới `make.py render "<tập>"`: bản 1080x1920, tự kiểm tra độ dài, cỡ hình, âm lượng, đoạn đen.

Người dùng chê một câu: tìm số câu theo bản in của `act`, sửa rồi `act <số câu>`, không thu lại cả video.
Nói rõ với người dùng là máy chỉ đo được độ rõ và ngữ điệu, chưa ai nghe bằng tai.

## Tiết kiệm token (quan trọng)

- **Không đọc** `src/*.tsx`, `build/osm_raw.json` hay `build/props.json`. Mọi thứ của một căn nằm trong `listing.json`. Lỗi cấu hình được `make.py build` in ra thành từng dòng `PROBLEM: ...`.
- Chỉ cần đọc: `listing.json` mẫu, kết quả lệnh `osm` và `build`, và **một ảnh** `build/sheet.jpg` (khoảng 12 khung hình, số trên mỗi ô là số khung hình). Không trích từng khung hình, không xem cả video.
- Ảnh phòng: xem mỗi ảnh một lần để gán vai trò (phòng ngủ, WC, ban công...) và lấy tọa độ chú thích.
- Quy trình này chạy tốt trên model rẻ (Sonnet/Haiku). Chỉ cần model mạnh khi phải **thêm loại cảnh mới**, tức là sửa `src/Video.tsx`.

## Quy trình

1. **Thu thập** (hỏi gộp một lần):
   - địa chỉ (số nhà và tên đường);
   - ảnh phòng;
   - kịch bản, hoặc danh sách: nội thất, tiện ích, chi phí, lời kêu gọi.
   - Không bịa giá thuê hay số điện thoại. Không có thì không đưa vào video.
2. `make.py new <slug>`: tạo `listing.json` có sẵn cấu trúc đoạn của mẫu, mọi chữ riêng của căn là `"TODO"`.
   - Lệnh build từ chối chạy khi còn `TODO`, hãy điền dữ liệu đã xác nhận.
   - Bỏ đoạn nào không cần.
   - Chép ảnh vào `img/` của tập và đặt tên ngắn: `1.jpg`, `2.jpg`...
3. `make.py locate <slug>`: tìm `place.address` trong OSM rồi in tọa độ. Chép vào `place.pin`. Không thấy thì hỏi người dùng tọa độ (Google Maps, nhấn giữ). Không dùng dịch vụ geocode khác.
4. `make.py osm <slug>`: tải OSM quanh ghim (một lần, có cache) và in ra:
   - các phường quanh đó (dấu `*` là phường chứa ghim);
   - số đoạn của con đường;
   - các mốc ứng viên theo loại, kèm khoảng cách.
   Chọn `areaWards` và `pois` **từ danh sách in ra**.
5. Viết `listing.json`. Mỗi câu thoại là một `line`. `text` là phụ đề, giữ nguyên chữ người dùng. `tts` là cách đọc: số viết thành chữ, thêm dấu phẩy để ngắt hơi.
6. `make.py go <slug>`: tạo giọng, rồi build (kiểm tra lỗi), rồi `build/sheet.jpg`. Sửa hết `PROBLEM` rồi xem sheet.
   - `sheet` và `render` luôn build lại trước, nên sau khi `retake` hay sửa `listing.json` cứ chạy tiếp.
7. `make.py check <slug>`: Whisper large-v3 nghe lại từng câu và in những từ nghe lệch.
   - Giọng miền Nam đọc "gi" thành "d" và lệch thanh; Whisper cũng nghe sai. Một hai từ lệch thì báo người dùng tự nghe.
   - Chỉ khi điểm dưới 0.85 mới chạy `make.py retake <slug> <số câu> 4`, tối đa một lượt.
8. `make.py render <slug>`: khoảng 3 phút cho video 70 giây, tự chuẩn hóa về -14 LUFS / -1.5 dBTP. Gửi file cho người dùng.
9. **Bản 3D** (không bắt buộc, khi người dùng muốn clip diorama): `make.py area3d <slug>` dựng bản đồ giấy màu nước của khu vực thật.
   - Trên bản đồ có tòa nhà của phòng (cửa sổ phòng sáng, thang máy kính, máy nước nóng năng lượng mặt trời nếu tin có).
   - Mỗi mốc trong `place.pois` có một mô hình nhỏ và đường chấm vẽ từ phòng tới. Kết bằng thẻ chi phí lấy từ đoạn `costs`/`end`.
   - Lệnh chỉ cần `osm`, không cần giọng. Xem **một ảnh** `build/area3d_sheet.jpg`.
   - `make.py area3d <slug> --render` ghi `out/<slug>-3d.mp4`, khoảng 30–35 s, 1 phút render, rồi tự kiểm tra từng khung và chuẩn hóa âm lượng.
10. **Lồng 3D vào video chính**: thêm một section `{"kind": "area3d", ...}` (kicker, title, lines, chips).
   - `build` tự render cảnh 3D nhanh (nhà -> 3-4 tiện ích gần nhất -> toàn cảnh) theo độ dài giọng của section vào `build/public/clipN.mp4`, không tiếng; chỉ render lại khi cảnh đổi.
   - Ghi `place.approx: true` khi địa chỉ chỉ là khu vực (nhãn ghi "khoảng X km"). `area3d.homeTitle` đặt tên trên nhà.
   - Section `end` cần 2 dòng: dòng đầu hiện ảnh, dòng cuối hiện bản đồ + CTA.
11. **Bản đồ khối TP.HCM (so sánh quãng đường)**: section `{"kind": "city3d", "mode": "far"|"near", "beats": {...}}` + khối `city` ở cấp listing:
   `{"from": {"label": "Chỗ ở hiện tại", "district": "Quận 12"}, "nearLabel": "...", "dests": [{"title", "at": [lat, lon] hoặc "district", "model": center|tower|office, "side": -1|0|1}]}` (tối đa 3 nơi).
   - `far`: ghim chỗ ở xa, đường đỏ + km đường đi (OSRM, cache `build/city_routes.json`) tới từng nơi; beats `work`/`play`/`center` (cụm từ trong lời đọc), `search` (dấu ?), `price` (quận trung tâm mọc cao = giá trên trời). Có thể thêm `stamp`.
   - `near`: ghim phòng giới thiệu, đường xanh, thẻ ghi km mới cạnh km cũ gạch đi, rồi lao xuống ghim; beats `pin`, `routes`. Đặt ngay trước section `area3d`.
   - Ranh giới quận: `assets/city/hcm_districts.json` (ranh cũ, OSM historic; tạo lại bằng `python scripts/fetch_city.py`). Thủ Đức chưa có.
   - Dòng `PROBLEM: ... frames look blank` nghĩa là có khung trắng: chạy lại render.

## listing.json

- `voice`: tên giọng VieNeu (mặc định "Ngọc Huyền").
- `place`:
  - `pin` [lat, lon], `address` {number, street};
  - `pinLabel`: nhãn trên ghim;
  - `areaName`, `areaWards`: các phường mới hợp thành quận cũ, tên đúng như lệnh `osm` in ra;
  - `wardLabel`: dùng tên phường đã xác minh, có thể thêm tên cũ trong ngoặc.
  - `near` {match, label, icon}: mốc sát bên, không bắt buộc;
  - `pois` [{match | kind, icon, label, chip}]: nên dùng `match` = một phần tên OSM. `kind` một mình sẽ lấy mốc gần nhất cùng loại, có thể sai nhãn.
  - Sau khi build, xem dòng `poi 'nhãn' = OSM 'tên'` để chắc nhãn đúng chỗ.
- `area3d` (không bắt buộc, chỉ cho bản 3D):
  - `title`: tối đa 15 ký tự, mặc định "Đi đâu cũng gần";
  - `kicker`;
  - `floors`: số tầng, 2..9, mặc định 5;
  - `openingOrbit`: đặt `true` để mở cảnh 3D trong video chính bằng góc quay 90° quanh nhà.
    Đặt section `area3d` đầu tiên nếu muốn mở clip bằng cảnh này. Dành khoảng 10 giây cho
    ba tiện ích. Mặc định máy quay lao xuống từ trên cao. Bản 3D độc lập giữ cách quay cũ;
  - `features`: tối đa 3 thẻ ngắn cắm quanh tòa nhà. Mặc định tự lấy từ icon elevator, finger, sun, scooter, washer, clock, line;
  - `homeTitle`, `homeTag`.
  - Mô hình 3D có sẵn cho icon/kind: mall, supermarket, market, school, plane/airport, hospital, park, station, court. Loại khác dùng một tòa nhà chung.
  - Mốc quá gần nhau được tự dời ra trên bản đồ (in dòng `moved ... m`). Số km trên nhãn vẫn là khoảng cách thật.
- `camera` (không bắt buộc): ghi đè `area`, `close`, `poi`, `cta` bằng {x, y, z}. Mặc định camera tự canh khung.
- `sections`: mỗi đoạn có `kind`, `kicker` (chữ hoa ngắn), `title` (24 ký tự trở xuống), `tone`, `lines`, `chips` [{icon, text, at}].

| kind | dùng cho | trường riêng |
|---|---|---|
| `chat` | đối thoại kiểu tin nhắn, mỗi câu một bong bóng | `chat` {name, sub}; mỗi câu thêm `side` left/right, `photo` (không bắt buộc) |
| `hook` | mở đầu, quạt ảnh | `photos` (tối đa 5, ảnh cuối nằm trên cùng), `stamp` {text, at} |
| `area` | bản đồ quận, tên các phường | (không có) |
| `photo` | một ảnh lớn | `photo`, `pos` ("x% y%"), `zoom`, `stamps` [{text, color, at, x, y, rot}], `callouts` [{icon, text, x, y, at}] với x, y là tỉ lệ 0..1 trên ảnh gốc (build báo nếu điểm rơi ra ngoài phần ảnh bị cắt), `card: "solar"` |
| `location` | ghim, con đường, phường, các mốc | không cần gì thêm, tự lấy từ `place`; chip tự sinh nếu để trống |
| `tiles` | thẻ tiện ích | `layout` "rows" (tối đa 4 thẻ) hoặc "grid" (2 cột), `items` [{icon, text, at, tone}] |
| `costs` | bảng giá | `rows` [{icon, name, price, unit, at}], `badge` {icon, text, at} |
| `end` | kêu gọi liên hệ | `photo`, `pos`, `cta` {icon, title, sub, address} |

- Đối thoại nhiều giọng: mỗi câu trong `lines` có thể ghi `voice` riêng, `who` (nhãn tên cạnh phụ đề) và `whoTone`.
- Ảnh ngang 4:3: `frame: [1000, 750]` hiện trọn ảnh. `moves` [{at, x, y, z}] đẩy máy quay tới điểm x, y (0..1) với độ phóng z.
- `area3d.distanceFrom`: chữ dưới số km, ví dụ "từ công viên ABC" khi ghim không phải địa chỉ nhà.
- `at` là **cụm từ trong câu thoại của chính đoạn đó**, ví dụ "máy lạnh": phần tử bật lên đúng lúc giọng đọc tới cụm đó. Cũng có thể ghi `[câu, tỉ lệ]` hoặc một số 0..1.
- `tone` / `color`: accent, accentDeep, hot, green, blue, purple, pink, ink.
- Icon có sẵn: ac, fridge, wardrobe, bed, sun, solar, elevator, finger, clock, washer, line, bolt, drop, service, scooter, home, mall, school, market, plane, court, check, sparkle, chat, pin, money, park, hospital, supermarket, tv, kitchen, sink, shower, balcony. Cần icon khác thì vẽ thêm vào `src/Icons.tsx` (SVG khung 100x100).

## Luật

- Giữ dòng "© OpenStreetMap contributors" (tự có). Khoảng cách là đường chim bay, có ghi chú trên hình.
- Không dùng OSRM hay dịch vụ chỉ đường: tránh gửi tọa độ căn nhà ra ngoài.
- Không lấy logo, thương hiệu hay hình 3D của kênh trong clip mẫu.
- Chữ trên hình lấy từ lời người dùng. Không thêm thông tin không có trong kịch bản.
- Bản 3D: trang là `area3d/template.html` (Three.js, chạy bằng HyperFrames), bố cục và thời gian nằm ở `scripts/area3d.py`.
  - Thêm mô hình mới: viết một hàm `makeX()` trong template, rồi thêm vào `MODEL` trong area3d.py.
  - Render luôn chạy 1 worker: chạy nhiều worker sẽ ra khung trắng.
- Thêm loại cảnh hay hiệu ứng mới: sửa `src/Video.tsx` và `make.py`, rồi chạy kiểm thử bằng dữ liệu giả lập.

## Duo style (two chibi characters)

`"style": "duo"` at the top of `listing.json` switches to the character look: two original chibi characters stand left and
right, talk with their mouths following the voice, and one content card sits above them, with pill captions and a step bar
below. Listings without `style` keep the map look. Code: `src/Duo.tsx` (layout), `src/Chibi.tsx` (characters).

- `cast`: `{"<who>": {"char": "khach"|"ban"|"vy"|"than", "side": "left"|"right"|"center"}}`. Every line needs a `who` listed here. Two people on
  the same side take turns: the stage swaps when the other one first speaks in a section.
- Section: `step` (name in the step bar; sections sharing it form one step), `accent` (part of the title shown in green).
- Line: `mood` smile/happy/worried/wow, `pose` idle/point/wave/think/cheer/open/hip/phone/clipboard, `other` {mood, pose} for the
  listener, `bubble` (short speech bubble, `\n` breaks; use it in sections without `chips`).
- Kinds: hook, chat, tiles, photo, area3d, city3d, end. `chat` shows `items` as cards (`"bad": true` = red cross) and then the
  line's `photo`. `chips` become check pills between the characters (5 at most). Set photo `frame` to `[900, 675]`.
- A hook with `"photos": []` opens on the district map with a cross popping on each area ward, so the room stays a surprise.
- Preview the characters: `npx remotion still src/index.ts CastSheet cast.png`. Keep new characters original: a sample video
  is a guide to layout and pacing, never a source of its characters, badge or handle.

Any line may set `pitch` (semitones, -6..6; formants move too, so +1..+3 gives a smaller, cuter voice) and `tempo` (1.1 = 10%
faster), applied after VieNeu. Keep both constant per character. Above +2 the Southern voices start to lose consonants: run
`check` after a change. A tested cute Southern pair: "Thục Đoan" pitch 2, and "Mỹ Duyên" pitch 1 tempo 1.18.

### Effects (duo style, `src/Fx.tsx`)

- Photo section `reveal`: whip, iris, flip, zoom, flash, or `{"type": "door", "at": "<phrase>"}` (double door that rattles, then
  opens on the phrase; `door` = the sign on it). Keep one door per video, for the first look at the room.
- Any section `fx`: `[{"type", "at", "x", "y"}]` with confetti, sparkle, hearts, rays, petals, coins, shake, flash.
- Line `emote` (and `other.emote`): `!`, `!!`, `?`, `?!`, heart, star above the head. Chat line `locked`: its photo stays blurred
  behind a padlock with that text, to save the room for the door.
- Sounds come with the effects and are synthesised by `scripts/sfx.py` into the build folder.

### Three people and drama (duo style, `src/Drama.tsx`)

- A third cast member stands in the middle with `"side": "center"` (enters in the first section where they speak). Leave out
  `chips` and `bubble` then: the middle is taken. Characters: khach, ban, vy, than. Extra moods: angry, smug, sad.
- `others`: `{"<who>": {mood, pose, emote}}` gives each listener their own reaction; `other` is the fallback for all.
- Portrait photos: `"frame": [900, 880]` with `pos` "50% 82%". With three people the cast stands below the photo, so nothing
  in the room is covered. Keep callouts off the top right corner (the counter badge) and off each other.
- Opening outside the flat: hook sections with `"photos": []` and `door` (the sign) show a hallway and a shut door until the
  photo section with `reveal: door`. No map or `place.pin` needed.
- `kind: "drama"`: split-screen close-ups of the left and right character. `look` duel (VS) or sad (rain, broken heart);
  `warm` = the phrase on which a sad scene heals.
- Line `pause` (seconds): music cut, freeze and grey picture after the line. Line `count` with top-level `counter` (label):
  a badge that counts, such as "Bạn thân chê 3".

### Acted voices (any style, `scripts/expressive.py`)

- Voice defaults live in `cast`: `voice`, `tone`, `pitch`, `tempo`, `actedTempo` (used on lines with an emotion). A line's own
  `voice`, `whoTone`, `pitch`, `tempo` win.
- Line `emotion`: angry (loud, wide, stressed), excited, tease, sad (slow, soft). Leave plain information lines without one.
- Writing does half the work. In `tts` use short bursts ("Hả?! Mày nói vậy là sao?!"), an opening "Ê!", "Nè!", "Trời ơi!", and
  the engine's tags `[cười]`, `[thở dài]`, `[hắng giọng]`. Keep the tags out of `text`: it is the caption.
- Line `overlap` (frames, 2-8): the next speaker cuts in before this line ends. Use it in quarrels, not on facts.
- Tested trio: Khách "Mỹ Duyên" pitch 1, tempo 1.2/1.14; Vy "Thục Đoan" pitch 2; Bạn thân "Kim Thanh" tempo 1.3/1.2.
- `act` prints the melody spread: a flat reading is 6-8 semitones, a quarrel should reach 10-15.
