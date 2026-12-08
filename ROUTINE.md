# Hướng dẫn cho routine đăng video Design24 (2 bài/ngày)

Mỗi tối routine chạy một lần, soạn và **hẹn giờ 2 video cho ngày hôm sau** trên 3 kênh Facebook, TikTok, YouTube của Design24 qua Buffer.

| Giờ đăng (giờ Việt Nam) | Nội dung | Độ dài |
| --- | --- | --- |
| 9:00 | Mẹo thiết kế: màu, bố cục, khoảng trắng, căn lề, lưới | 45 đến 70 giây |
| 19:00 | Chữ và thương hiệu: phông chữ, phân cấp, tương phản, logo, poster | 45 đến 70 giây |

Thư mục làm việc `D`: `/mnt/project-files/design24-auto-post/` nếu có. Nếu phiên không có thư mục đó, dùng `nhat-ky/` trong repo và cuối buổi commit `nhat-ky/da-dang.md`, `nhat-ky/bao-cao/` lên nhánh `nhat-ky` (không đưa video vào nhánh này; video đã nằm ở nhánh `media`).

## 0. Kiểm tra trước khi làm

1. `channels.json` phải có `"confirmed": true`. Nếu chưa: dừng, chỉ ghi báo cáo "chưa xác nhận kênh".
2. `python3 -m autopost.buffer channels` phải liệt kê đúng 3 kênh Design24 có trong `channels.json`. Thấy kênh của thương hiệu khác (ví dụ Tìm Việc Số) mà không thấy kênh Design24: dừng và báo lỗi khóa Buffer. **Không bao giờ đăng vào kênh không có trong `channels.json`.**
3. `pip install -r requirements.txt` nếu thiếu thư viện. Nhạc nền là nhạc tự tạo, không dùng nhạc có bản quyền: `autopost.run` tự dùng bản marimba (`render/tracks.py`), do người dùng chọn. Không cần đặt trường `music`.

## 1. Chọn chủ đề

- Lấy 2 chủ đề trong `assets/chu-de.md` theo đúng khung giờ, chưa có trong `D/da-dang.md` trong 45 ngày gần nhất.
- Tìm 2 đến 3 nguồn uy tín (Interaction Design Foundation, Nielsen Norman Group, Canva Design School, Smashing Magazine, Material Design, Adobe...). Viết lại bằng lời của mình, không chép nguyên văn. Ghi tên nguồn vào `sources`.

## 2. Viết kịch bản `video.json` (mẫu Studio)

Người dùng không muốn video đóng khuôn. Mỗi video phải có cách kể, hình ảnh và nhịp riêng, như một người làm nội dung giỏi thật sự hiểu người xem. `examples/studio-tuong-phan.json` chỉ là **một** ví dụ về cú pháp, không phải khuôn để chép thứ tự cảnh.

### 2.1 Hiểu người xem trước khi viết

Người xem là người mới học thiết kế, sinh viên, chủ shop nhỏ tự làm bài đăng. Họ lướt nhanh trên điện thoại, quyết định ở lại hay lướt đi trong 1 đến 2 giây đầu.

- **Câu mở đầu đánh vào thứ họ đang gặp**, không chào hỏi, không giới thiệu bản thân. Xoay vòng các kiểu mở đầu, không dùng cùng một kiểu 2 bài liền nhau:
  - chỉ ra lỗi họ đang mắc ("Poster của bạn khó đọc vì một lý do"),
  - câu hỏi đố ("Thiết kế nào trông đắt tiền hơn?"),
  - hiểu lầm phổ biến ("Nhiều màu chưa chắc đã nổi bật"),
  - cho xem kết quả trước ("Từ bài đăng này thành bài đăng này chỉ bằng 1 thay đổi"),
  - con số hứa hẹn ("3 lỗi khiến slide trông nghiệp dư").
- **Mở một vòng tò mò và chỉ đóng nó ở gần cuối** (hứa "lỗi thứ 3 ít ai để ý", "đáp án ở cuối video").
- **Đổi hình ảnh mỗi 3 đến 5 giây**: đổi loại cảnh, nền, cỡ khung, hoặc có chuyển động mới (khoanh, phóng to, sửa). Không để một khung hình đứng yên quá một câu.
- **Ưu tiên ảnh chụp ngoài đời thật** (người dùng yêu cầu ngày 04/12/2026): biển hiệu, menu quán, tủ kính cửa hàng, poster dán tường, bao bì sản phẩm thật. Người xem tin một mẹo hơn khi thấy nó ở ngoài đời. Mỗi video có ít nhất 2 cảnh ảnh thực tế (`real` hoặc `collage`, mục 2.4), đặt xen giữa các cảnh mẫu thiết kế, không dồn một chỗ.
- **Ví dụ gần gũi với đời sống Việt Nam**: menu quán, bài đăng bán hàng Facebook/Shopee, poster sự kiện ở trường, slide thuyết trình, danh thiếp, ảnh bìa YouTube. Tự viết chữ trên mẫu (tên quán, sản phẩm, giá bằng đồng) cho khớp câu chuyện của bài, không dùng chữ mặc định.
- **Lời đọc như nói chuyện**: xưng "bạn", một ý mỗi cảnh, có con số cụ thể, tránh giọng sách giáo khoa và câu thừa.
- **Ưu tiên văn nói, không dùng văn viết** (người dùng yêu cầu 05/12/2026): nói như đang trò chuyện với khách, câu ngắn, từ thường ngày. Không dùng câu nhử kiểu "lỗi cuối cùng ít người để ý", "điểm thứ ba hay bị bỏ qua nhất": nghe không hay. Bộ kiểm thử (`render/kiem_thu.py`) chặn các cụm này.
- **Lời đọc rõ nghĩa, dễ đọc** (người dùng phàn nàn đọc sai, đọc ngọng, câu tối nghĩa ngày 04/12/2026):
  - Mỗi câu đủ chủ ngữ, vị ngữ, nghe một lần là hiểu. Không viết câu cụt kiểu "Bước 1:", "Bước 3 ít shop làm:". Viết "Bước ba, bước mà nhiều người hay bỏ qua, là bớt đồ trang trí."
  - Không dùng từ tiếng Anh trong lời đọc: shop -> cửa hàng, sticker -> hình trang trí, font/phông -> kiểu chữ, layout -> bố cục, sale -> giảm giá. Chữ trên hình vẫn có thể giữ (không đọc).
  - Số viết bằng chữ khi đọc ("hai phần ba", "bốn điều"). Câu ngắn hơn 12 ký tự tự gộp với câu sau (trừ đếm ngược "Ba, hai, một.").
  - Video **không có phụ đề** (người dùng yêu cầu bỏ). Lời đọc phải tự đủ nghĩa, không dựa vào chữ trên màn hình.
- **Kết bằng một điều làm được ngay** rồi mới kêu gọi. Đổi cách kêu gọi giữa các bài: lưu lại, bình luận chọn A hay B, gửi cho bạn đang học thiết kế, theo dõi Design24.

### 2.2 Chọn dạng video theo chủ đề

Chọn dạng hợp chủ đề nhất, và khác dạng của bài đăng ngay trước đó (xem cột "Dạng" trong `da-dang.md`):

| Dạng | Cách kể | Cảnh hay dùng |
| --- | --- | --- |
| Sửa thiết kế thật | 1 mẫu xấu được sửa từng bước tới đẹp | `hook`, nhiều `show` nối nhau trên cùng mẫu, `gallery` |
| Soi ngoài đời | Đi "dạo phố" xem biển hiệu, menu, bao bì thật làm đúng hay sai, rồi rút ra quy tắc | `real`, `collage`, `show`, `stat` |
| Đố vui | 2 đến 3 vòng A hay B, giải thích sau mỗi vòng | `quiz`, `big`, `show` |
| Hiểu lầm và sự thật | Nêu niềm tin sai, lật lại bằng ví dụ | `big`, `split`, `stat` |
| Top lỗi | 3 lỗi, mỗi lỗi một cảnh sai/đúng, lỗi cuối bất ngờ nhất | `split`, `show`, `tips` |
| Quy tắc và con số | Một quy tắc có số đo, minh họa bằng mẫu | `stat`, `swatches`, `show` |
| Trước và sau nhanh | Nhiều mẫu khác nhau, mỗi mẫu một thay đổi | `gallery`, `split`, `show` |

### 2.3 Luật đa dạng (bắt buộc)

- 8 đến 12 cảnh, tổng 50 đến 80 giây (chưa tính avatar, outro); mỗi `say` 60 đến 140 ký tự, 2 câu.
- Mỗi video dùng ít nhất 4 loại cảnh khác nhau; không loại nào quá 3 lần; 2 cảnh liền nhau không cùng loại và cùng nền.
- Ít nhất 3 loại mẫu thiết kế (`kind`) khác nhau trong một video. Loại mẫu chính không trùng bài đăng trước.
- Ít nhất 2 cảnh ảnh thực tế (`real`, `collage`). `autopost.run` kiểm tra luật này.
- Mỗi ảnh chỉ dùng 1 lần trong video (trừ trước/sau của cùng một mẫu). Ảnh tự động không lặp giữa các bài nhờ nhật ký `anh-da-dung.tsv`. Từ khóa ảnh viết bằng tiếng Anh, cụ thể, tả cảnh có thật ("bubble tea shop", "cafe chalkboard menu", "shop sale poster window"). Kết quả tìm ảnh xếp khá lỏng, nên **trước khi viết `#n`, xem lưới ảnh**: `python3 -m autopost.photos xem "<từ khóa 1>" "<từ khóa 2>"` in ra đường dẫn ảnh lưới đánh số `#0` đến `#7`; mở ảnh lưới, chọn ảnh hợp nội dung rồi ghi `photo:<từ khóa>#<số>`. Bỏ ảnh hở hang, bạo lực, ảnh mờ, ảnh có người nổi tiếng hoặc logo hãng lớn chiếm trọn khung. Sau khi dựng vẫn xem lại `video/public/photos/`.
- Đổi bảng màu mẫu (`pal`) theo câu chuyện của bài, không giữ màu mặc định mãi.
- Không bắt đầu 2 bài liền nhau bằng cùng một loại cảnh. Loại mẫu chính không trùng bài trước. Thứ tự cảnh không giống bài trước quá nửa.

### 2.3b Phong cách hình ảnh (tự động, không cần làm tay)

Người dùng đã phàn nàn video "đơn điệu, một màu". Vì vậy mỗi video có một **phong cách** riêng: bảng màu nền, màu nhấn, phông tiêu đề, họa tiết nền, hình trang trí, kiểu phụ đề, bố cục cảnh mở đầu, khung đặt mẫu và bộ chuyển cảnh. Có 10 phong cách tươi sáng trong khối `LOOKS` của `video/src/studio/looks.ts`: `nang-vang`, `bien-he`, `dua-hau`, `chanh-bac-ha`, `cam-tuoi`, `tim-mong-mo`, `pastel-keo`, `hoang-hon`, `chanh-vang`, `bien-xanh`. Các phong cách tông tối cũ (`dem-xanh`, `cam-dat`, `bao-do`, `rung-reu`, `neon-dem`, `toi-gian`) nằm trong `RETIRED_LOOKS`: không dùng cho bài mới (người dùng muốn màu tươi sáng), chỉ giữ để dựng lại bài cũ.

- `autopost.run` **tự chọn** phong cách khác 5 bài gần nhất và ghi vào trường `look` của `video.json`. Không cần đặt `look`; nếu đặt mà trùng 5 bài gần nhất thì nó tự đổi. Muốn ép một phong cách: `--look <tên>`.
- Trường `bg` của cảnh (`dark`, `ink`, `blue`, `paper`) là **vai trò nền**, màu thật lấy theo phong cách (ví dụ `blue` ở phong cách `chanh-vang` là nền vàng chanh). 2 cảnh liền nhau trùng nền thì mẫu tự đổi nền. Vẫn nên xen kẽ nền tối và sáng.
- `autopost.run` **kiểm tra luật đa dạng** ở mục 2.3 (số cảnh, số loại cảnh, cảnh liền nhau, loại mẫu, so với bài trước) trước khi dựng. Không đạt thì dừng và in lỗi: sửa `video.json` theo lỗi rồi chạy lại. Kiểm tra trước bằng `python3 -m autopost.dadang <thư mục bài>`.
- Không được né kiểm tra bằng cách bỏ `"template": "studio"` hay dùng mẫu cũ.

### 2.4 Cú pháp

Gốc JSON: `"template": "studio"`, `series` ("Mẹo thiết kế" hoặc "Chữ và thương hiệu"), `topic`, `date`, `sources`, `scenes`. Ảnh viết `"photo:<từ khóa tiếng Anh>"` (thêm `#n` để lấy ảnh thứ n), được tải tự động qua Openverse: **ảnh chụp ngoài đời** từ Flickr, Wikimedia... giấy phép CC0, Public Domain, CC BY hoặc CC BY-SA (dùng thương mại được, ảnh CC BY tự hiện dòng "Ảnh: tác giả · nguồn · giấy phép" nhỏ ở góc ảnh, không được xóa). Muốn ảnh sản phẩm nền trơn kiểu stock (CC0, rawpixel) cho mẫu thiết kế thì viết `"stock:<từ khóa>"`. Cảnh `big`, `stat` có `photo` thì hiện ảnh in khung trắng rõ nét (không còn làm nền mờ); `tips` có `photo` thì ảnh nằm ở dải trên, danh sách trên nền sáng bên dưới. Trong chữ tiêu đề, `*từ khóa*` được đánh dấu bằng màu nhấn của phong cách. Mọi cảnh có `say` và có thể có `bg`: `dark`, `ink`, `blue`, `paper` (vai trò nền theo phong cách, xem 2.3b), `photo` (ảnh mờ, cần `photo`) hoặc mã màu. Trường gốc `look` do `autopost.run` tự điền.

| type | Dùng khi | Trường |
| --- | --- | --- |
| `hook` | Mở đầu bằng ảnh tràn màn hình, chữ động | `photo`, `kicker`, `lines` (2 đến 4 dòng, mỗi dòng dưới 12 ký tự) |
| `big` | Câu chốt, lật vấn đề, mở đầu không ảnh | `lines`, `sub`, `icon` |
| `show` | Sửa trực tiếp một mẫu | `title`, `spec`, `from`, `to` (núm), `at` (0..1 lúc sửa), `notes` [{`x`,`y`,`w`,`h`,`text`,`at`,`side`}], `meter` (["ink","bg"] hoặc ["accentInk","accent"] để hiện độ tương phản), `labels` [trước, sau], `zoom` {`x`,`y`,`z`} |
| `split` | Sai và đúng cạnh nhau | `title`, `spec`, `bad`, `good` (núm), `badLabel`, `goodLabel` |
| `quiz` | Đố A hay B, đếm ngược 3-2-1 | `question`, `spec`, `a`, `b`, `answer` |
| `stat` | Một con số cần nhớ | `kicker`, `value` ("4,5:1", "60%"), `label`, `items` [{`value`,`label`}] |
| `swatches` | Các cặp màu chữ/nền, tự tính tỷ lệ tương phản | `title`, `rows` [{`bg`,`ink`,`label`}], `min` |
| `tips` | 2 đến 4 mẹo nhanh | `title`, `items` (mỗi ý dưới 40 ký tự), `photo` (nền mờ) |
| `gallery` | Loạt mẫu đẹp cắt nhanh | `title`, `specs` (2 đến 4 mẫu) |
| `real` | Ví dụ ngoài đời: 1 ảnh chụp thật to, khoanh và dán nhãn lên ảnh | `photo`, `kicker` (mặc định "Ngoài đời thực"), `title`, `notes` [{`text`, `x`, `y` (0..1 trên ảnh, bỏ trống thì thành nhãn dán dưới ảnh), `r` (cỡ vòng), `at`, `ok` (true xanh, false đỏ)}], `focus` {`x`,`y`,`z`} (phóng dần vào một điểm), `verdict` ("good"/"bad", dấu ✓/✗ lớn) |
| `collage` | 2 đến 3 ảnh thật dán chồng như ảnh in, mỗi ảnh một nhãn | `kicker`, `title`, `items` [{`photo`, `label` (dưới 26 ký tự), `ok`}] |
| `cta` | Kết | chỉ `say` |

Mẫu thiết kế `spec`: `kind`, `photo`, `pal` {`bg`,`ink`,`sub`,`accent`,`accentInk`}, `text` (đổi chữ trên mẫu), và các núm.

| kind | Là gì | Chữ đổi được (`text`) |
| --- | --- | --- |
| `event` | Poster sự kiện, ảnh nền toàn khung | `kicker`, `title` (`\n` xuống dòng), `sub`, `button` |
| `cafe` | Bài đăng vuông của quán | `brand`, `title`, `sub`, `button` |
| `sale` | Bài bán hàng có giá | `tag`, `title`, `sub`, `price`, `old`, `button` |
| `app` | Màn hình ứng dụng trong điện thoại | `hello`, `title`, `sub`, `button` |
| `landing` | Trang web trong laptop | `logo`, `title`, `sub`, `button` |
| `thumb` | Ảnh bìa YouTube | `title` (dòng đầu màu nhấn) |
| `slide` | Slide thuyết trình | `kicker`, `title`, `sub`, `items` (ngăn bằng `\|`), `page` |
| `card` | Danh thiếp | `name`, `role`, `phone`, `mail`, `logo` |
| `story` | Story/menu dọc | `kicker`, `title`, `sub`, `price`, `button` |

Núm (dùng trong `from`, `to`, `bad`, `good`, `a`, `b`, hoặc thẳng trong `spec`): `pal` (màu), `overlay` (0..1 lớp phủ tối trên ảnh), `font` (`head`, `sans`, `serif`, `mixed` là lộn xộn), `align` (`left`, `center`), `head`, `body` (hệ số cỡ chữ), `gap` (khoảng cách, 1 chuẩn), `pad` (lề), `mis` (0..1 lệch lề), `noise` (0..1 chi tiết thừa), `btn` (cỡ nút).

Biểu tượng (`icon`): book, bookmark, brush, check, eye, heart, layers, grid, bulb, megaphone, monitor, click, palette, pen, pipette, search, send, sparkles, type, follow.

Kiểm tra lời đọc: `python3 render/voice.py <thư mục>/video.json --dry-run`. Từ tiếng Anh hay viết tắt đọc sai thì thêm vào `assets/phat-am.json`.

**Nghe lại bằng máy (bắt buộc trước khi dựng):** `python3 render/nghe_lai.py <thư mục>/video.json` (cần `pip install faster-whisper`). Lệnh tạo giọng từng câu, cho máy nghe lại và in các câu "LỆCH" kèm từ bị đọc khác. Đổi từ bị lệch sang từ khác cùng nghĩa, dễ đọc hơn (ví dụ "hình dán" -> "hình trang trí", "căn thẳng theo lề" -> "thẳng hàng bên trái", "đè" -> "che"), chạy lại tới khi in "Mọi câu máy nghe khớp lời viết". Giọng đã tạo được lưu sẵn, lúc dựng dùng lại nên không tốn thêm Vbee. Giọng mặc định là clone Hoài Anh bản đọc nhanh (`s_cantho_male_nghoaianhdocnhanh_zero_shot_advertise_vc`), do anh/chị chủ kênh chọn ngày 04/12/2026.

**Bộ kiểm thử trước khi xuất bản (bắt buộc, người dùng yêu cầu 05/12/2026):** `python3 render/kiem_thu.py <thư mục bài>` trước khi dựng, và `python3 render/kiem_thu.py <thư mục bài> --video <video.mp4>` sau khi dựng. `autopost/run.py` tự chạy cả hai và không cho tải lên nếu video không khớp `kiem-thu.json`. Bốn bước: (1) soát kịch bản, chặn mọi từ trong `assets/tu-doc-sai.json`, chữ cái đứng riêng, từ tiếng Anh, số dài, câu quá 110 ký tự; (2) nghe từng câu bằng hai bộ nghe máy (wav2vec2 và PhoWhisper), mỗi câu tới 4 bản đọc, giữ bản cả hai cùng khớp; (3) nghe giọng đoạn avatar; (4) soát video thành phẩm. Máy nghe vẫn có thể bỏ sót lỗi dấu thanh (ví dụ "lỗi" đọc thành "lối": cả ba bộ nghe đều đoán đúng theo ngữ cảnh), nên bộ này tạo thêm `nghe-duyet.mp3` và `nghe-duyet.txt` (từng câu có số, sau tiếng bíp) để người duyệt nghe một lượt. Người dùng báo từ nào đọc sai thì thêm ngay vào `assets/tu-doc-sai.json` kèm từ thay thế, để các bài sau tự bị chặn.

**Chọn bản đọc đúng từng tiếng (bắt buộc):** `python3 render/doc_chuan.py <thư mục>/video.json` (cần `pip install torch transformers` bản CPU). Mỗi câu tạo tới 4 bản đọc, máy nghe theo âm (không đoán chữ như Whisper) và giữ bản đúng dấu nhất. Câu nào in "CÒN SAI" thì đổi từ rồi chạy lại, sau đó chạy thêm `nghe_lai.py` để hai bộ nghe soát chéo.

**Hình vẽ minh họa thay ảnh chụp khi ảnh thật bị rối (05/12/2026):** ảnh phố thật dính quá nhiều biển hiệu khác, người dùng muốn quay về hình vẽ. Bài về biển hiệu dùng mẫu vẽ mặt tiền cửa hàng `"spec": {"kind": "store"}` với núm `busy` (nhồi thêm món, số điện thoại, địa chỉ), `far` (nhìn lướt: chữ nhỏ nhòe), `"font": "thin"` (nét mảnh), `pal` (màu biển). Cảnh mở đầu không có ảnh thì đặt `spec` cho cảnh hook để có hình vẽ ở nửa trên. Chữ trên hình phải đúng chính tả và không đè nhau: luôn xem ảnh từng cảnh trước khi dựng.

**Ảnh phải đúng chủ đề:** ưu tiên ảnh Wikimedia Commons theo tên file (`"photo": "commons:<Tên file.jpg>"`), xem lưới ảnh của một thể loại bằng `python3 -m autopost.photos commons "Shops in Hanoi" [trang]`. Không dùng ảnh chỉ "gần gần" chủ đề (ví dụ tô phở cho bài biển hiệu).

**Soát video thành phẩm (bắt buộc trước khi hẹn giờ):** `python3 render/kiem_tra_video.py <video.mp4> --json <thư mục>/video.json --main <số giây phần chính>`. Lệnh đo độ lớn tiếng (chuẩn -14 LUFS, đỉnh dưới -0.5 dBTP), tìm khoảng lặng dài, khung đen, hình đứng yên, độ sáng từng giây, cho máy nghe lại bản trộn cuối, và lưu lưới ảnh `<video>-luoi.jpg` để xem bằng mắt. Phải in "ĐẠT" mới được hẹn giờ.

Kiểm tra hình trước khi hẹn giờ: dựng bằng `--dry-run`, rồi cắt 24 khung hình đều nhau thành một ảnh lưới và xem kỹ: chữ không tràn, không đè nhau, vòng khoanh đúng chỗ, ảnh hợp nội dung, không có 2 khung liền nhau trông giống hệt. Có lỗi thì sửa `video.json` và dựng lại với `--rerender --dry-run` trước khi hẹn giờ.

Mẫu cũ (Artboard, `examples/artboard-*.json`) vẫn chạy được nhưng không dùng cho bài mới.

### 2.5 Câu tóm tắt cho đoạn avatar (bắt buộc)

Cuối mỗi video, trước outro "Bản tin Design24", có một đoạn avatar AI đọc 2 câu: tóm tắt ý chính, rồi kêu gọi theo dõi kênh. Thêm vào gốc `video.json`:

```json
"avatar": {"recap": "Một tấm ảnh sản phẩm đẹp có thể bị phá hỏng chỉ vì đặt chữ sai chỗ. Đừng bao giờ để chữ đè lên sản phẩm. Phủ một lớp tối mờ, căn chữ thẳng một mép, và mạnh tay bỏ bớt sticker thừa. Khi ảnh có chỗ thở, khách sẽ nhìn đúng vào sản phẩm và giá tiền, và đó mới là lúc họ muốn mua."}
```

- `recap` 250 đến 300 ký tự, 3 đến 4 câu (cả đoạn avatar khoảng 20 giây), chốt lại vấn đề của bài một cách truyền cảm: nói thẳng cái giá của việc làm sai rồi điều cần làm, như đang nói với một người bạn. Không mở đầu bằng "Tóm lại" hay câu sáo rỗng (người dùng yêu cầu ngày 04/12/2026).
- Câu kêu gọi theo dõi phải dứt khoát, thúc người xem bấm theo dõi ngay.
- Câu kêu gọi theo dõi có sẵn (`render/avatar.py`, đổi bằng `avatar.cta` nếu cần).
- Xem trước lời đọc và thời lượng: `python3 render/avatar.py script <thư mục bài>`. Tạo giọng Vbee: `python3 render/avatar.py voice <thư mục bài>` (ra `avatar-giong.mp3`).
- Video Topview tải về (`avatar-topview-goc.mp4`) vẽ lại chữ trong ảnh nên chữ bị méo. Luôn chạy `python3 render/lower_third.py <ảnh avatar gốc> avatar-topview-goc.mp4 avatar.mp4`: che vùng băng chữ rồi cho tên, từng dòng, từng logo cắt từ ảnh gốc bật lên lần lượt.
- Có `avatar.mp4` thì cảnh `cta` cuối bị bỏ khi dựng (avatar đã kêu gọi theo dõi).
- Khi có `avatar.mp4` (avatar Topview nhép môi theo `avatar-giong.mp3`) cạnh `video.json`, `render/video.sh` tự chèn trước outro. Không có file đó thì video dựng như cũ. Không tự gọi Topview: tốn credit, phải hỏi người dùng.

## 3. Chú thích

Theo `examples/bai-mau-kienthuc/`: `caption-facebook.txt` (tóm tắt ý, nguồn, lời mời theo dõi, design24.vn, 8 đến 12 hashtag), `caption-tiktok.txt` (1 đến 2 câu, 5 đến 6 hashtag), `youtube-tieude.txt` (dưới 100 ký tự, có #Shorts), `youtube-mota.txt`.

## 4. Dựng và hẹn giờ

Mỗi bài một thư mục `D/bai/<ngày>-<giờ>/` (bắt buộc đúng tên này: nhật ký ảnh `D/anh-da-dung.tsv` dựa vào nó) (ví dụ `D/bai/2026-11-05-0900/`), chứa `video.json` và 4 file chú thích.

```
python3 -m autopost.run D/bai/2026-11-05-0900 --at 2026-11-05T09:00:00+07:00
python3 -m autopost.run D/bai/2026-11-05-1900 --at 2026-11-05T19:00:00+07:00
```

Lệnh này tự tạo giọng Vbee (giọng clone Hoài Anh bản quảng cáo, `s_cantho_male_nghoaianh_zero_shot_advertise_vc`), dựng video, nén, đưa lên nhánh `media` để có URL công khai, rồi hẹn giờ trên cả 3 kênh. Trước khi hẹn giờ, xem vài khung hình của `video.mp4` (ffmpeg) để chắc chữ không tràn, không đè nhau. Muốn thử mà không đăng: `--dry-run` (chỉ dựng) hoặc `--draft` (lưu nháp trong Buffer).

## 5. Ghi lại

- Thêm vào `D/da-dang.md` một dòng: ngày, giờ, chủ đề, dạng video, kiểu mở đầu, loại mẫu chính, phong cách (`look` trong `video.json` sau khi dựng) để bài sau chọn khác.
- Báo cáo `D/bao-cao/<ngày>.md`: 2 chủ đề, nguồn, đường dẫn video, id bài Buffer từng kênh, lỗi nếu có. Kênh lỗi thì thử lại tối đa 2 lần rồi ghi lỗi, không đăng trùng.
- Mỗi tuần một lần (thứ Hai) chạy `python3 -m autopost.insights` nếu có, ghi lượt xem để chọn chủ đề tốt hơn.

**Cảnh "case" (phân tích thiết kế, từ 07/12/2026):** nền trắng, chữ đen hiện dần từng dòng theo lời đọc (ý chính `*in đậm*`), bên dưới là tư liệu thật: `grid` (lưới biểu tượng, ví dụ bộ AIGA trong `video/public/aiga`, phạm vi công cộng), `photo`, hoặc `pair` (cặp SAI/ĐÚNG có nhãn). Mỗi dòng tối đa khoảng 22 ký tự. Người dùng thích cách lấy tư liệu này: dùng chính sản phẩm thiết kế thật, đặt cũ và mới hoặc sai và đúng cạnh nhau.

**Chuẩn dựng được người dùng duyệt (07/12/2026, tập "Vinamilk đổi logo 2023"):** dựng theo kiểu case study thương hiệu thật. Toàn bộ cảnh `case`: nền trắng, chữ đen hiện dần, ý chính in đậm. Tư liệu là đồ thật: ảnh sản phẩm hoặc kệ hàng có bao bì cũ và mới, logo cũ và mới đặt cạnh nhau có nhãn CŨ/MỚI, phóng to vào chi tiết. Ảnh lấy từ Wikimedia Commons (tìm theo tên thương hiệu bằng API search, namespace 6), đúng giấy phép, có ghi nguồn. Câu chuyện: họ đổi gì, phản ứng ra sao, điều gì được giữ lại, bài học. Không đưa số liệu kết quả nếu không có nguồn nối thẳng với thay đổi thiết kế. Tên thương hiệu nước ngoài khó đọc thì thêm cách máy nghe ghi vào `BRAND_HEARD` trong `render/doc_chuan.py`; chữ "logo" khi đọc thì thay bằng "biểu tượng".

**Phát âm (07/12/2026):** người dùng báo giọng clone đọc sai "cả mạng" thành "cả màng", "cũ" thành "cẩu". Giữ nguyên giọng clone (người dùng không muốn đổi giọng), chỉ đổi từ và cách nói. `render/doc_chuan.py` có thêm bộ nghe thứ ba (Whisper medium, bắt buộc khớp), mỗi câu tới 6 bản đọc; `render/nghe_ca_bai.py` (bước 2b của kiem_thu) nghe cả bài liền một mạch và bắt thêm lỗi mà nghe từng câu bỏ sót. Từ giọng clone hay đọc lệch: "bao bì" (thành "báo bì"), "bàn tán", "bên trái/phải" (thành "bình"), "hộp" (thành "hợp"), "chữ cái" (thành "chữ kế"), "đổi" đứng đầu câu (thành "rỏi"), "chê, khen". Câu nói ngắn, nghỉ giữa câu 0,45 giây.

**Chọn đề tài (08/12/2026):** ưu tiên tin thiết kế, thương hiệu mới nhất (trong vài tuần gần đây), tránh tin cũ (người dùng chê tin Vinamilk 2023 là quá cũ). Ảnh thông cáo báo chí của chính hãng dùng được cho tin thời sự, ghi nguồn "Ảnh: <hãng> · thông cáo báo chí <ngày>", khai báo kích thước và dòng ghi nguồn trong `photoInfo` của video.json. Giọng đọc: luôn dùng giọng Hoài Anh đọc nhanh (mặc định). Giọng này hay đọc méo tiếng đầu câu ("Vấn đề", "Bài học", "Vậy", "Đổi"), nên mở câu bằng từ êm như "Từ", "Nhưng", "Dù". Tên hãng nước ngoài viết tách tiếng trong lời đọc ("Tô mi ca") và thêm vào `BRAND_NORM` trong `render/doc_chuan.py`.
