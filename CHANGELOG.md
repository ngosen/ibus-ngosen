# Nhật ký thay đổi

Mọi thay đổi đáng kể của Ngó Sen cho GNOME (`ibus-ngosen`) được ghi ở đây. Cách ghi theo
[Keep a Changelog](https://keepachangelog.com/vi/1.1.0/). Mỗi dòng nói người dùng thấy gì thay đổi.

Số version của `ibus-ngosen` riêng, không theo số của Ngó Sen đầy đủ (`fcitx5-ngosen`). Mỗi release có
tag `ibus-ngosen-<version>` và ghi tag lõi Ngó Sen đang dùng.

## [Chưa phát hành]

## [1.16.1-1] — 02/01/2027

Ngó Sen vừa sửa hay đoán dấu một chữ, bấm Backspace là lấy lại chữ đã gõ; bỏ dấu không còn nháy chữ trong Firefox,
Konsole và kitty. Dùng lõi Ngó Sen `ngosen-1.23.7-1`. Tải gói ở
[release ibus-ngosen-1.16.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.16.1-1).

### Thêm

- Menu `` ` `` trong terminal có mục **Tắt tiếng Việt trong nvim**, theo tên chương trình đang gõ; dấu nhắc lệnh và chương trình khác vẫn gõ tiếng Việt. Muốn bật lại, bấm phím chuyển Anh/Việt ở chương trình đó. (#364)

### Thay đổi

- Cửa sổ cài đặt: phím mở menu `` ` ``, **Phím chuyển áp dụng cho** và ba công tắc **Hiển thị Teencode**, **Hiển thị Vim mode**, **Hiển thị Ký hiệu LaTeX** nay nằm cuối trang **Theo từng app**, như bản fcitx5. Cài đặt của bạn giữ nguyên. (#365)

### Sửa

- **Gõ Sen** trong ô viết trên trang web như Facebook, mở bằng Chrome: bỏ dấu không còn nháy chữ liên tục, chỉ còn có thể nháy ở một hai lần đầu trong ô. (ngosen/ngosen#1798)
- Terminal, khi bật **Cả trong terminal, kèm sửa phím gõ nhầm**: tên tệp có chữ tắt ở cuối như `foo.ko` nay giữ nguyên, trước đây ra `foo.không`. (ngosen/ngosen#1806)
- Terminal, khi bật **Cả trong terminal, kèm sửa phím gõ nhầm**: kiểu gõ VNI nay cũng sửa được hai chữ cái gõ đảo chỗ ở chữ có dấu, như `kha1ch hnag2` ra `khách hàng`. (ngosen/ngosen#1808)
- Khi bật **Đoán dấu** hoặc **Sửa lỗi gõ**: Ngó Sen vừa đổi một chữ, bấm Backspace ngay sau đó là lấy lại chữ đã gõ. (ngosen/ngosen#1830)
- Khi bật **Đoán dấu** hoặc **Sửa lỗi gõ**: bấm phím dấu trễ sau dấu cách nay được đưa về đúng chữ, như `nguoif wddi` ra `người đi`. (ngosen/ngosen#1830)
- Hai cách sửa trên chạy cả khi gõ nhanh trong Firefox và trong LibreOffice Writer; ở chế độ gạch chân của Writer, Backspace sau dấu cách không còn để thừa dấu cách. (ngosen/ngosen#1833)
- **Gõ Sen** trong Firefox và trong vài ô của Chrome: bỏ dấu không còn nháy chữ, và gõ nhanh không còn mất dấu như `tieengs` ra `tiêngs`. (ngosen/ngosen#1822, ngosen/ngosen#1827, ngosen/ngosen#1828)
- **Gõ Sen** trong Konsole và kitty: bỏ dấu không còn nháy chữ. (ngosen/ngosen#1823)

## [1.16.0-1] — 01/01/2027

Mỗi app có thể có kiểu gõ và bảng mã riêng, chỉnh ở trang **Theo từng app** hoặc mở thẳng từ menu **V**. Dùng lõi
Ngó Sen `ngosen-1.23.5-1`. Tải gói ở
[release ibus-ngosen-1.16.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.16.0-1).

### Thêm

- Mỗi app có thể dùng kiểu gõ và bảng mã riêng. Cài bản IBus lần đầu trên máy đã có bản fcitx5 thì các lựa chọn này tự chuyển sang. Nếu đã dùng bản IBus, bấm **Sao lưu** ở bản fcitx5 rồi **Khôi phục** ở bản IBus. (#352)
- Trang **Theo từng app** hiện tên thật của app. Bấm **Thêm app…** để chọn app bạn đã gõ chữ từ lúc mở Ngó Sen, rồi chỉnh riêng chế độ gõ, kiểu gõ, bảng mã, Teencode, Vim mode và ký hiệu LaTeX. Thay đổi có hiệu lực ngay và có **Hoàn tác**. (#353)
- Menu **V** trên thanh trên cùng có mục **Chỉnh riêng cho app này…**: mở thẳng trang **Theo từng app** ở app đang gõ, khỏi phải tìm trong danh sách. Mục này ẩn khi Ngó Sen chưa biết tên app. (#354)

### Thay đổi

- **Đưa về mặc định** nay xoá cả Vim mode và ký hiệu LaTeX của từng app. Có thể bấm **Hoàn tác**. (#353)

### Sửa

- Bản sao lưu nay có cả danh sách app đã bật Vim mode. (#353)
- Chế độ gõ, Teencode, Vim mode và ký hiệu LaTeX đặt riêng cho Telegram không còn bị mất. (#352)
- **Cứu dấu** trên X11 (như Linux Mint, Xfce): bôi đen một chữ trong Chrome rồi gõ phím dấu nay đổi được dấu: bôi đen `chao`, gõ `f` ra `chào`. Trước đây chữ bị thay bằng `f`. (#358)
- Bấm **Cài đặt** trong menu **V** khi cửa sổ cài đặt đang mở nằm sau app khác thì cửa sổ nay hiện lên trước. Trước đây nó vẫn nằm sau và GNOME chỉ hiện một thông báo. (#355)

## [1.15.0-1] — 31/12/2026

Lưu được mẫu tin nhắn nhiều dòng trong gõ tắt, xem và quên từng chữ đã học, chỉnh Steam để gõ tiếng Việt. Dùng lõi
Ngó Sen `ngosen-1.23.5-1`. Tải gói ở
[release ibus-ngosen-1.15.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.15.0-1).

### Thêm

- Lưu được mẫu tin nhắn nhiều dòng trong gõ tắt. Ở trang **Gõ nhanh**, bấm **Soạn mẫu nhiều dòng** hoặc dán cả đoạn vào ô **Thay bằng** để mở trang soạn. Mỗi mẫu tối đa 2.000 ký tự. (#346)
- Tắt được việc tự bỏ phím thừa và thêm space khi bấm Space, với mọi từ, như `víd` ra `ví`, ở **Nâng cao → Sửa chữ → Tự bỏ phím thừa và thêm space**. Mặc định vẫn bật. (#343, ngosen/ngosen#1777)
- Trang **Kiểm tra máy** nay chỉnh giúp Steam để gõ được tiếng Việt trong cửa sổ Steam: bấm **Chỉnh Steam**, thoát hẳn Steam rồi mở lại từ menu ứng dụng. Bấm **Trả về như cũ** để bỏ. Chỉ có với Steam cài bằng gói của bản phân phối, chưa có với Flatpak và Snap. (#340)
- Trang **Chữ đã học** có thêm những phần như bản fcitx5: **Chữ mới đã học** để tìm và quên từng chữ, **Chữ của tôi** để thêm chữ và cụm chữ không bao giờ phai (dùng chung với bản fcitx5), và nút lưu chữ đã học ra tệp hoặc nhập lại từ tệp. (#345)
- Khi sao lưu có thể chọn **Kèm chữ Đoán dấu đã học**. Mục này bỏ trống sẵn vì chữ đã học có thể cho thấy câu bạn đã gõ. Khôi phục thì chữ được thêm vào, Hoàn tác không gỡ phần này. (#345)
- Trang **Kiểm tra máy** có phần **Test một app**: gõ câu mẫu trong app, lưu nhật ký gõ rồi đọc ở đây để biết app nhận đúng hay sai. Kết quả đi kèm khi gửi báo lỗi. (#344, #347)
- Trang **Kiểm tra máy** nay cho biết máy có bật repo Ngó Sen để nhận version mới không; chưa bật thì có link hướng dẫn. (#344)

### Thay đổi

- Phím chuyển `Ctrl+Shift`: giữ Ctrl rồi bấm Shift nhiều lần để chuyển Anh/Việt qua lại, không cần nhả Ctrl. (#348, ngosen/ngosen#1791)
- Hai mục dễ nhầm trong cài đặt có tên mới: **Sửa lỗi trượt phím** (trước là Sửa chữ gõ sai) và **Giữ nguyên từ không phải tiếng Việt** (trước là Tự khôi phục từ gõ sai). Cài đặt của bạn giữ nguyên. (#339, ngosen/ngosen#1770)

### Sửa

- Ở trang **Gõ nhanh**, lưu ra tệp và nhập từ tệp nay giữ đủ các dòng của từ gõ tắt nhiều dòng, kể cả tệp của EVKey và bản sao lưu từ Windows. (#346)
- Khi đang soạn gõ tắt trong cửa sổ cài đặt, mẫu nhiều dòng khác không bung chen vào giữa nữa. Từ gõ tắt một dòng vẫn bung. (#346)
- Gõ dấu trong Minecraft Java không còn thừa chữ sau khi bấm Backspace: trước đây `aa` ra `aâ`, `trowif` ra `troơiời`. (#335, ngosen/ngosen#1736)
- **Sửa lỗi trượt phím** trong Minecraft Java: bấm Backspace ngay sau khi chữ được sửa không còn xoá lố một chữ. Chỉ gặp khi bật đoán dấu trong terminal. (#336, ngosen/ngosen#1741)
- Gõ tắt nhiều dòng ở kiểu gạch chân trong Firefox: rời ô giữa chừng thì các dòng còn lại không còn rơi sang ô kế tiếp. (#336, ngosen/ngosen#1741)
- **Gõ Sen** trong VS Code trên GNOME Wayland: lỡ gõ thêm rồi xoá lùi về chữ trước thì nay sửa tiếp được chữ đó. (#337, ngosen/ngosen#1749)
- Telex và VNI, bấm Backspace ngay sau dấu cách để sửa dấu: lỡ bỏ nhầm dấu thì nay bỏ lại được. Trước đây `được` sửa thành dấu huyền rồi sửa lại dấu nặng ra `duơcfj`. (#337, ngosen/ngosen#1764, ngosen/ngosen#1767)
- Xoá lùi về chữ trước rồi gõ phím dấu nay đổi được dấu cả khi tắt **Cứu dấu**: `banf b`, xoá hai lần, gõ `s` ra `bán`. Chỉ có ở ô cho Ngó Sen đọc chữ. (#337, ngosen/ngosen#1766)
- **Gõ Sen** trong Sublime Text và ở dòng lệnh bash, zsh, fish trong terminal: lỡ gõ thêm rồi xoá lùi về chữ trước thì nay sửa tiếp được chữ đó. Ví dụ `banf b`, xoá hai lần, gõ `s` ra `bán`. GNOME 50.0 đến 50.3 cần bật extension của Ngó Sen. (#339, ngosen/ngosen#1746, ngosen/ngosen#1779)
- Telex: gõ đúp phím dấu để bỏ dấu trong từ tiếng Anh nay ra đúng từ thường dùng. Gõ `casse` ra `case`, `bussy` ra `busy`. (#339, ngosen/ngosen#1775)
- Gõ mật khẩu trong **GNOME Terminal** trên GNOME Wayland, như khi chạy `sudo`, nay luôn giữ nguyên phím đã gõ; trước đây `vieetj` thành `việt`. (#337, ngosen/ngosen#1754)
- **Sửa lỗi trượt phím** trong terminal của GNOME như Ptyxis, GNOME Terminal: bấm Backspace ngay sau khi bị sửa nay trả lại chữ đã gõ. Gõ `odc` ra `doc`, Backspace ra lại `odc`. (#336, ngosen/ngosen#1717)
- Khi tắt **Giữ nguyên từ không phải tiếng Việt**, từ gõ tắt có phím dấu như `tysm` nay bung ngay; trước đây ra `tým` và phải gõ `tyssm` mới bung. (#336, ngosen/ngosen#1723)
- Tên riêng và chữ tiếng Anh trong nội dung gõ tắt nay giữ nguyên khi bung. Trước đây khi bật **Sửa lỗi trượt phím**, chữ như `tbong` có thể bị đổi thành `trong`. (#336, ngosen/ngosen#1725)
- Gõ đường dẫn trong thanh địa chỉ của Nautilus nay giữ nguyên như đã gõ; trước đây `/us` ra `/uú`. (#336, ngosen/ngosen#1732)
- Từ gõ tắt có ký hiệu như `#dc` nay bung được khi gõ ngay đầu một ô vừa bấm vào, ở đầu dòng trong khung soạn của vài trang web, và trong Google Docs trên Chrome chạy Wayland. (#336, ngosen/ngosen#1705, ngosen/ngosen#1708)
- Gõ tắt nhiều dòng trong ô chat Messenger và các trang dùng cùng khung soạn (Lexical) nay ra đủ các dòng khi phía trước đã có chữ; trước đây chỉ còn dòng đầu. Chrome trên X11 vẫn còn lỗi này. (#336, ngosen/ngosen#1706, ngosen/ngosen#1711, ngosen/ngosen#1712)
- Gõ tiếp ngay sau một mẫu gõ tắt nhiều dòng trong Tiptap và Quill trên Chrome nay ra đúng chỗ; trước đây chữ gõ tiếp chèn vào giữa mẫu. Chrome trên X11 vẫn còn lỗi này. (#336, ngosen/ngosen#1706)
- Gõ tắt nhiều dòng trong ô soạn thảo của trang web trên Firefox nay xuống dòng đúng; trước đây các dòng có thể dính thành một. (#336, ngosen/ngosen#1706)
- Gõ thêm một `e` (Telex) để bỏ dấu mũ trong từ tiếng Anh nay ra đúng từ: `keeep` ra `keep`, trước đây ra `kêep`. (#336, ngosen/ngosen#1709)
- **Gõ Sen** trong cửa sổ Steam không còn mất chữ khi máy dùng IBus 1.5.32 đến 1.5.34, như Ubuntu 26.04: trước đây `việt` ra `vit`. Riêng Steam gõ theo kiểu gạch chân, chữ hiện khi gõ xong từ; các app khác giữ nguyên, và Steam trở lại Gõ Sen khi máy lên IBus 1.5.35. Vẫn phải mở Steam với `LC_CTYPE=zh_CN.UTF-8`. (#341, ibus/ibus#2896)
- **Quên hết** khi Ngó Sen không chạy nay xoá cả danh sách chữ được giữ như đã gõ và chữ đã quên; trước đây các tệp này còn lại trên máy. (#345)
- **Gõ Sen** trong thanh địa chỉ Chrome, Brave: bỏ dấu nay phần lớn hiện ngay, trước đây lần nào chữ cũng bị thiếu một thoáng. (#348, ngosen/ngosen#1792)
- **Gõ Sen** trong kitty và Konsole: quay lại từ `được`, gõ nhầm `f` rồi bấm Backspace nay ra lại `được`, trước đây ra `duơcfđược`. (#348, ngosen/ngosen#1783)
- Trong terminal và các app không báo chữ cho bộ gõ: quay lại từ bằng Backspace rồi gõ số nay giữ nguyên dấu, cả VNI và Telex. Từ `việt` gõ tiếp `2026` ra `việt2026`, trước đây ra `viêt2026`. (#348, ngosen/ngosen#1784, ngosen/ngosen#1788)
- Terminal: vừa chuyển sang cửa sổ terminal là xoá lùi về chữ trước rồi sửa dấu được ngay, kể cả khi vừa dùng Vim ở terminal khác. (#348, ngosen/ngosen#1786)
- **Sửa lỗi trượt phím**: quay lại từ `được`, gõ nhầm `f`, bấm Space rồi Backspace, gõ `j` nay luôn ra lại `được`. Trước đây trong app như Sublime Text có lúc ra `duocfj`. (#348, ngosen/ngosen#1785)

## [1.14.0-1] — 27/12/2026

Gõ Telex, `is` và `if` đứng riêng ra `í`, `ì`. Chuyển mã đoạn dài không còn mất chữ. Cài được trên NixOS. Dùng lõi
Ngó Sen `ngosen-1.23.0-1`. Tải gói ở
[release ibus-ngosen-1.14.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.14.0-1).

### Thêm

- Cài được trên NixOS bằng flake của kho này, và tải được bản build sẵn từ `ngosen.cachix.org`. Cách thêm vào cấu hình nằm trong README, mục **Cài qua kho phần mềm**. (#329)

### Thay đổi

- Gõ `is`, `if` riêng lẻ (Telex) nay ra `í`, `ì`; sau từ tiếng Anh hay tên riêng như `he is`, `Windows is` vẫn giữ nguyên. Muốn ra tiếng Anh trước như cũ, bật **Ưu tiên từ tiếng Anh trùng phím** trong **Nâng cao**. (#323, ngosen/ngosen#1694, ngosen/ngosen#1695, ngosen/ngosen#1696)
- Gõ `now`, `see`, `tree`, `seen` (Telex) nay lại ra `nơ`, `sê`, `trê`, `sên`. Sau một từ tiếng Anh như `right now` thì vẫn giữ tiếng Anh; ở chỗ khác gõ đúp để ra tiếng Anh: `noww`. (ngosen/ngosen#1686)
- Danh sách từ tiếng Anh nay do Ngó Sen tự lập, nên gõ tiếng Anh ở chế độ tiếng Việt ít bị đặt nhầm dấu hơn: `Arizona` nay giữ nguyên, trước đây ra `Aiona`. (ngosen/ngosen#1668)
- Từ gõ tắt có nội dung nhiều dòng nay giữ nguyên chữ đã gõ trong terminal, để terminal không chạy từng dòng như lệnh. Từ gõ tắt một dòng vẫn bung như cũ. (#325)

### Sửa

- Gõ `didn't`, `isn't`, `hasn't`, `there's`, `this'll`, `must've` nay giữ nguyên, trước đây ra `đin't`, `ín't`, `thể's`. (ngosen/ngosen#1672)
- Gõ `off` nay ra `off`, trước đây mất một chữ `f`. (ngosen/ngosen#1672)
- Gõ `bếp gas á`, `đồng crypto há` nay ra đúng chữ có dấu, trước đây ra `as`, `has`. (ngosen/ngosen#1679)
- Gõ nhanh qua Enter trong Firefox, chữ đầu dòng sau nay nằm đúng dòng, trước đây có lúc nhảy lên cuối dòng trên. (ngosen/ngosen#1682)
- Chuyển mã một đoạn dài mà app chỉ báo một phần không còn mất phần còn lại: Ngó Sen hỏi trước, bấm phím lần nữa mới chuyển. (#326, ngosen/ngosen#1688)
- Phím chuyển mã: bấm Ctrl+A trong app như Text Editor rồi bấm phím này thì nay được hỏi lại, bấm lần nữa là chuyển cả bài. Trước đây có lúc bấm mãi vẫn báo chưa bôi đen. (#328, ngosen/ngosen#1697)
- Chuyển mã một đoạn dài mà chuyển sang ô khác giữa chừng không còn mất phần chưa chuyển: Ngó Sen báo, bạn quay lại cuối đoạn rồi bấm lại phím để chèn nốt. (#325)
- Khôi phục bản sao lưu từ Ngó Sen cho Windows nay giữ cả **Gõ ngắn**, **Sửa lỗi hỏi, ngã**, và giữ riêng **Tự viết hoa đầu câu** với **Tự viết hoa đầu dòng**. (#324)

## [1.13.0-1] — 25/12/2026

Chọn được từng từ gõ tắt bung khi gõ tiếng Anh, tiếng Việt hoặc cả hai. Xoá dấu cách rồi gõ tiếp để sửa chữ trước như
khi gõ liền. Dùng lõi Ngó Sen `ngosen-1.22.0-1`. Tải gói ở
[release ibus-ngosen-1.13.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.13.0-1).

### Thêm

- Trong **Gõ nhanh**, chọn **Dùng khi** cho từng từ gõ tắt: **Cả hai**, **Gõ tiếng Việt** hoặc **Gõ tiếng Anh**. Từ gõ tắt có ký hiệu như `>=` đã lưu từ trước vẫn chỉ bung khi gõ tiếng Việt. (#315)
- **Tự viết hoa đầu câu** và **Tự viết hoa đầu dòng** nay là hai mục riêng. Nếu đã bật viết hoa tự động, cả hai vẫn bật. Ô email không còn bị viết hoa chữ đầu. (#318)
- Trên Arch, gói AUR `ibus-ngosen-git` build mã mới nhất trên nhánh `next`, dành cho ai muốn thử trước khi phát hành. (#313)

### Thay đổi

- Gõ `w` (Telex) hoặc `7` (VNI) vào chữ có vần `ông`, `ôc` nay đổi sang `ưng`, `ưc`, dấu thanh giữ nguyên: `công` thành `cưng`. (ngosen/ngosen#1637)

### Sửa

- Bấm dấu cách rồi Backspace để gõ thêm phím nay cho kết quả như gõ liền: `ddaay`, dấu cách, Backspace, `s` ra `đấy` thay vì `days`. (ngosen/ngosen#1632)
- Xoá lùi qua nhiều dấu cách hoặc cả chữ sau rồi gõ tiếp nay sửa được cả nguyên âm và `đ` của chữ trước, ở ô cho Ngó Sen đọc chữ. (ngosen/ngosen#1644)
- **Gõ tắt**: ô mật khẩu nay giữ nguyên nội dung bạn gõ, dù bật hay tắt chế độ gõ tiếng Việt. (ngosen/ngosen#1647)
- Trong **Gõ nhanh**, nay nhập được `evkmacro.txt` do EVKey 6.2.1 tự lưu, trước đây báo không tìm thấy từ gõ tắt nào. Từ gõ tắt có nội dung nhiều dòng thì bị bỏ qua, cửa sổ báo là dòng nào. (#316)
- Trên GNOME Wayland, bấm **Khởi động lại IBus** ở trang **Kiểm tra máy** không còn làm game và app X11 cũ mất tiếng Việt. Nếu đã mất do chạy `ibus restart`, trang này nay báo và có nút bật lại. (#314)

## [1.12.0-1] — 24/12/2026

Sửa lỗi gõ nhầm dấu hỏi và dấu ngã khi bấm dấu cách, giữ nguyên từ và tên tiếng Anh thường gặp. Cửa sổ cài đặt có chú
thích ngắn hơn và trang riêng cho chữ đã học. Dùng lõi Ngó Sen `ngosen-1.21.0-1`. Tải gói ở
[release ibus-ngosen-1.12.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.12.0-1).

### Thêm

- **Sửa lỗi hỏi, ngã**: gõ `chổ` rồi bấm dấu cách nay ra `chỗ`. Bấm Backspace ngay sau đó để lấy lại chữ đã gõ. Có sẵn khi cài hoặc cập nhật, tắt ở trang **Gõ chữ**. (#309)

### Thay đổi

- Gõ tiếng Anh không cần đổi chế độ: từ rất hay gặp như `is`, `of`, `now` nay giữ nguyên thay vì thành `í`, `ò`, `nơ`. Muốn chữ Việt đó thì xoá phím cuối rồi gõ lại. (#309)
- Ngay sau một từ tiếng Anh, từ như `this`, `has`, `last` nay giữ nguyên thay vì thành `thí`, `há`, `lát`: `I think this`. (#309)
- Tên riêng tiếng Anh có chữ đúp nay giữ đủ chữ: `Russia`, `Larry`, `Mississippi` thay vì `Rusia`, `Lary`, `Misissippi`. (#309)
- Khi bật **Teencode**, tên và từ tiếng Anh như `wifi`, `fifa`, `ios` nay giữ nguyên thay vì thành `wìi`, `fìa`, `ió`. (#309)
- Khi bật **Teencode**, `was`, `fair`, `ask` và các từ tiếng Anh khác nay luôn giữ nguyên. Muốn `wá` thì gõ `was`, nhấp `Ctrl` rồi gõ dấu cách. (ngosen/ngosen#1618)
- Danh sách chính tả tiếng Việt được làm lại: bỏ nhiều chữ sai như `phầm`. Những chữ sai hay gặp này vẫn giữ nguyên dấu, trừ khi **Sửa chữ gõ sai** đổi thành chữ đúng. Từ điển bạn tự sửa được giữ nguyên. (#309, ngosen/ngosen#1616)
- Cửa sổ cài đặt gọi tên một số mục giống bản fcitx5, như **Dùng gõ tắt**, **Đoán dấu** và **Sơ đồ phím**. Các cài đặt đã lưu vẫn như cũ. (#309)
- Cửa sổ cài đặt nay có chú thích ngắn gọn hơn và dòng riêng cho ví dụ gõ như `xem phmi → xem phim`. Bấm **Tìm hiểu thêm** để xem chi tiết. (#307)
- Trang **Gõ chữ** gọn hơn: các mục xem và quên chữ đã học chuyển sang trang riêng **Chữ đã học**, ô **Gõ thử** nằm ở cuối trang. (#305)
- Cửa sổ cài đặt đồng bộ hơn với bản fcitx5: dùng màu xanh men Ngó Sen, mục **Theo từng app** ra cột trái, trang Kiểm tra đổi tên thành **Kiểm tra máy** và nút menu sang góc phải. (#304)
- Trang **Nâng cao** còn 3 nhóm gập lại; **Bảng mã**, **Hai gạch nối thành gạch dài** và **Ngôn ngữ giao diện** nay hiện sẵn dưới
  **Khác** ở cuối trang (#306).
- Trang **Có gì mới & mẹo** nay đưa **Mẹo hay** lên ngay sau bản mới nhất. Các bản cũ thu gọn trong **Các bản trước**
  (#302).
- Trang **Gõ nhanh** nay đưa **Tệp gõ tắt** lên trước **Gõ tắt của bạn**, nơi ô thêm nằm ngay trên danh sách gõ tắt
  (#302).

### Sửa

- Từ như `honor`, `virus`, `visa`, `tips`, `reset` nay giữ nguyên thay vì thành `hổn`, `víu`. Tên viết hoa ở giữa câu như `Mary`, `Luis`, `Host` cũng vậy. (ngosen/ngosen#1622)
- Khi bật **Teencode**, gõ `goyf` nay ra `gòy` thay vì `goỳ`. (ngosen/ngosen#1620)
- Khi bật **Teencode**, từ không dấu hay gặp như `axit`, `osin`, `maroc` và từ bạn đã thêm vào từ điển nay giữ nguyên. (ngosen/ngosen#1617, ngosen/ngosen#1619)
- Trong cửa sổ cài đặt, khi chọn VNI, ví dụ ở ba mục tự viết hoa, chốt chữ và gõ tắt chat trong terminal nay dùng đúng phím VNI, như `ban. to6i → ban. Tôi`. (#308)
- Ô tìm kiếm trong cửa sổ cài đặt nay tìm được theo những tên quen dùng như Telex, VNI, Unicode, TCVN3, macro, chính
  tả, gạch chân và cả các mục Sao lưu, Khôi phục, Đưa về mặc định trong menu (#301).
- Khi nhập chữ gõ tắt, chữ trong từ điển hay phím không hợp lệ, lý do hiện ngay dưới ô nhập. Chữ đã có trong từ điển
  cũng được báo (#301).
- Danh sách gõ tắt và Sơ đồ phím có dòng báo khi chưa có mục nào (#301).
- Khi Ngó Sen chưa chạy, đầu trang **Gõ chữ** có biểu tượng cảnh báo và lối tới cách sửa. Trang **Kiểm tra** nay tô
  nổi nút sửa lỗi (#301).
- Thu hẹp cửa sổ cài đặt không còn làm nội dung bị cắt bên phải (#301).
- Trong cửa sổ cài đặt, phím Tab nay đi qua cột trái trong một lần bấm, không còn nhảy sang trang **Giới thiệu**
  (#303).
- Lời nhắc về bảng mã ở trang **Kiểm tra máy** nay chỉ đúng chỗ đổi: **Nâng cao › Bảng mã** (#306).

## [1.11.1-1] — 23/12/2026

Sửa chữ Teencode bung thành phím và gõ tắt có ký hiệu không bung. Dùng lõi Ngó Sen `ngosen-1.20.2-1`. Tải gói ở
[release ibus-ngosen-1.11.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.11.1-1).

### Sửa

- Trong app bật **Teencode**, chữ được đổi dấu ngay cuối từ nay không bung thành phím khi bấm dấu cách, như `gofr` ra
  `gỏ` (ngosen/ngosen#1568).
- Gõ tắt có ký hiệu, như `g.h` hay `>=`, nay bung được sau dấu cách trong Sublime Text, và ngay sau một chữ vừa bung
  trong Excel Online trên Chrome, như `vn g.h` (ngosen/ngosen#1397).

## [1.11.0-1] — 22/12/2026

Cửa sổ cài đặt còn 7 trang như bản fcitx5, có thêm Gõ ngắn, menu cố định, và bỏ gợi ý emoji, khung gợi ý chữ cùng ca
dao. Dùng lõi Ngó Sen `ngosen-1.20.1-1`. Tải gói ở
[release ibus-ngosen-1.11.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.11.0-1).

### Thêm

- **Gõ ngắn** nay có ở bản này, tắt sẵn: Âm cuối một phím (`ah` → `anh`) và Phụ âm đầu một phím (`zi` → `đi`). Đã bật ở
  bản fcitx5 thì mang sang (#290).
- Khôi phục trong cửa sổ cài đặt nay nhận cả tệp sao lưu của Ngó Sen cho Windows: mang sang cài đặt, gõ tắt và chữ của
  tôi. Mục chưa từng đổi trên Windows thì giữ như đang đặt ở Linux, riêng Tự viết hoa thì tắt như trên Windows. Chữ của
  tôi được thêm vào từ điển đang có, không thay từ điển. Mục nào bản này không dùng được, kể cả chữ đã học, thì cửa sổ
  báo trước khi khôi phục. Tệp sao lưu tạo ở đây nay ghi riêng những chữ bạn tự thêm vào từ điển. Chưa test với tệp từ
  máy Windows thật (#277).
- Tệp sao lưu nay lưu cả những chữ viết tắt khi chat bạn đã tắt riêng, như `ko`. Khôi phục thì những chữ đó lại tắt,
  bấm **Hoàn tác** thì trở về như trước. Tệp cũ không có danh sách này thì những chữ đang tắt trên máy giữ nguyên. Tệp
  của bản fcitx5 và của Ngó Sen cho Windows cũng mang theo danh sách này (#285).
- Arch: gói AUR mới `ibus-ngosen-bin` tải thẳng gói đã dựng sẵn của release, không phải build trên máy (#286).

### Thay đổi

- Trang **Gõ nhanh** thay trang Gõ tắt, như bản fcitx5: gõ tắt, chữ viết tắt khi chat, Phím gõ, Gõ ngắn, Dấu câu và viết
  hoa, kèm dòng cho biết đang bớt khoảng bao nhiêu phần trăm số phím (#290).
- Cửa sổ cài đặt nay còn 7 trang như bản fcitx5. Trang **Gõ chữ** mở đầu bằng dòng cho biết Ngó Sen đang chạy hay
  chưa, rồi tới Sửa chữ gõ sai và Học từ chữ bạn gõ; trang Đoán chữ bỏ đi, **Đoán dấu** dời vào Nâng cao › Sửa chữ. Chú
  thích dài có nút **Tìm hiểu thêm**, Từ điển và Sơ đồ phím báo khi chưa có tác dụng (#291).

- **Tự viết hoa đầu câu và đầu dòng** nay tắt sẵn khi mới cài. Ai đang dùng Ngó Sen vẫn giữ như cũ, kể cả người cài từ
  bản 1.10 đang được bật sẵn. Muốn bật thì vào cửa sổ cài đặt (#278).
- Arch: gói AUR `ibus-ngosen` nay build nhanh hơn nhờ dùng Ninja và không chạy lại bộ test đã chạy trước khi phát hành (#286).

- **Sửa chữ gõ sai**, **Bung chữ viết tắt khi chat** và ba mục **Hiển thị Teencode**, **Hiển thị Vim mode**, **Hiển thị Ký hiệu LaTeX** nay tắt sẵn khi mới cài. Ai đang dùng vẫn giữ như cũ, kể cả cài đặt mang sang từ bản fcitx5 (#284).

- Cập nhật lõi Ngó Sen `ngosen-1.20.0-1`: Đoán dấu giữ chữ tiếng Anh như `it`, `that`; gõ nhầm một phím giữa chữ không còn mất đuôi chữ. Cài đặt đang có giữ nguyên (#282).

- Menu nguồn nhập nay có đúng sáu mục như bản fcitx5: Tiếng Việt, kiểu gõ, bảng mã, **Gõ tắt**, **Lưu nhật ký gõ** và
  Cài đặt; không còn ẩn hay thêm mục (#283).

- Menu `` ` `` nay có phím cố định: `1` Gõ Sen, `q` Gạch chân, `e` Tắt, `t` Teencode, `v` Vim mode, `l` Ký hiệu LaTeX.
  App đang bật Teencode, Vim mode hay LaTeX vẫn thấy mục đó dù đã ẩn. Phím mở menu trùng một phím trên thì bấm `f` để gõ ra nó (#283).

- Cửa sổ cài đặt có trang **Nâng cao** mới, gom Chế độ, Theo từng app, Từ điển, Sơ đồ phím, Bảng mã, Sửa chữ và Giao
  diện thành các nhóm thu gọn như bản fcitx5. Nhóm **Có ở bản fcitx5** dời sang trang Giới thiệu. Mọi cài đặt giữ
  nguyên, ô tìm kiếm mở đúng nhóm (#289).

- **Phím chốt chữ** nay là ô **Nhấp Ctrl để giữ nguyên chữ**. Ai đã chọn Shift hay Alt vẫn giữ phím đó (#283).

- Cửa sổ cài đặt không còn hiện **Bỏ dấu kiểu mới (oà, uý)**, **Gõ tự do**, **Gõ tắt chữ hoa** và **Gõ thô sau dấu /
  đầu từ**. Các mục này vẫn chạy như đang đặt và sửa được trong `~/.config/ngosen/ngosen.conf` (#283).

- Khi mới cài, gõ tắt nay vẫn bung khi đổi sang tiếng Anh, trừ trong terminal, trình soạn code như VS Code và app đã
  chọn Tắt ở menu `` ` ``. Ai đang dùng vẫn giữ như cũ. Cửa sổ cài đặt bỏ mục **Gõ tắt cả khi đang gõ tiếng Anh** (#287).

- Bỏ mục **Đoán cả trong terminal**. Đoán dấu và Sửa chữ gõ sai vẫn tắt trong terminal theo mặc định. Ai đã bật mục này
  vẫn giữ như cũ (#287).

### Bỏ

- Bỏ gợi ý emoji, khung gợi ý chữ và ca dao trong Đoán dấu. Bản sao lưu cũ vẫn khôi phục được; phần không còn dùng
  thì bỏ qua và báo trước (#281).

- Bỏ đổi thứ tự và ẩn chế độ trong menu `` ` ``, phím riêng cho từng chế độ, phím chuyển chế độ kế tiếp và **Backspace
  xoá dấu thanh**. Ai gõ VIQR hay bảng phím riêng có dùng `` ` `` thì không mở được menu này; đổi Gõ Sen trong cửa sổ cài
  đặt (#283).

### Sửa

- Trên GNOME, **Cứu chữ** không còn lấy nhầm chữ đã gõ ở app trước (#287).
- Trên GNOME Wayland, chế độ Gõ Sen trong app Windows chạy qua Wine không còn rối chữ (như `tiêến` thay vì `tiếng`) khi tiện ích GNOME của Ngó Sen đang tắt (#293).

## [1.10.1-1] — 19/12/2026

Cửa sổ cài đặt hiện logo cạnh tên và có trang Giới thiệu như bản fcitx5. Dùng lõi Ngó Sen `ngosen-1.18.0-1`. Tải gói
ở [release ibus-ngosen-1.10.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.10.1-1).

### Sửa

- Cửa sổ cài đặt hiện logo cạnh chữ Ngó Sen ở đầu cột trái và có trang Giới thiệu ở cuối cột, như bản fcitx5 (#272).

## [1.10.0-1] — 18/12/2026

Bật được Ký hiệu LaTeX theo từng app, cửa sổ cài đặt có trang Chế độ, và thanh trên cùng hiện `V•` khi gõ bằng bảng mã
cũ. Dùng lõi Ngó Sen `ngosen-1.18.0-1`. Tải gói ở
[release ibus-ngosen-1.10.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.10.0-1).

- Thêm **Ký hiệu LaTeX**, bật riêng cho từng app trong menu `` ` `` (bấm `` ` `` rồi `l`): gõ `\alpha` rồi Space ra `α`, `$\leq$` ra `≤`. Tắt sẵn để app viết mã LaTeX giữ nguyên chữ gõ (#267).
- Menu chế độ nay đưa Gõ Sen, Gạch chân và Tắt lên đầu, rồi mới đến các mục bật theo app. Thứ tự đã chọn trong từng nhóm được giữ nguyên (#267).
- Cửa sổ cài đặt có trang **Chế độ** thay cho trang Theo từng app: gom phím tắt menu, các cách gõ và các mục bật theo app, cho biết app nào đã bật; xếp lại được bằng kéo thả, Alt+↑/Alt+↓ hoặc chuột phải. Theo từng app là tab thứ hai (#267).
- Khi gõ bằng bảng mã cũ như TCVN3, VNI, thanh trên cùng hiện `V•` thay cho `V`, để thấy ngay trước khi gõ ra chữ lỗi (#267).
- **Tự viết hoa đầu câu và đầu dòng** bật sẵn khi mới cài. Ai đang dùng vẫn giữ thiết lập cũ (#267).
- Cập nhật lõi Ngó Sen `ngosen-1.18.0-1`: trong chế độ Gạch chân, Backspace ngay sau dấu cách đưa chữ về để sửa trong Writer và Firefox; gõ tắt có ký hiệu như `g.h` dùng được sau Space hoặc Enter trong VS Code và các app tương tự; Sửa chữ gõ sai giữ nguyên tên app, chữ chat và tên riêng như `cô An`; LibreOffice Calc không còn mất dấu khi hiện gợi ý Nhập tự động (#266).
- README gọn hơn, có link tới bản Windows (wingosen) (#265).

## [1.9.1-1] — 16/12/2026

Cửa sổ cài đặt nay theo bản fcitx5, với ít mục hơn và công tắc Gợi ý cụm chữ. Trong chế độ Gạch chân, bấm Backspace
sau dấu cách cuối chữ không còn làm lặp chữ trong Firefox và Writer. Dùng lõi Ngó Sen `ngosen-1.17.1-1`. Tải gói ở
[release ibus-ngosen-1.9.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.9.1-1).

### Thay đổi

- Trang Gõ tắt và tệp gõ tắt nay nhận chữ cái không dấu, chữ số và ký hiệu trong cùng một chữ gõ tắt, như `g.h` để
  gõ `GitHub`. Chữ gõ tắt vẫn không được chứa dấu cách hay dấu hai chấm, bắt đầu bằng `#` hay `;`, hoặc có chữ mang
  dấu tiếng Việt cạnh ký hiệu, như `đ.t` (#260).
- Khi chỉ bật **Học từ chữ bạn gõ** và tắt cả **Đoán dấu** lẫn **Sửa chữ gõ sai**, bạn vẫn có thể bật **Gợi ý chữ**
  cho từng app trong menu chế độ và **Gợi ý cụm chữ** ở trang Đoán chữ (#260).
- Cập nhật lõi Ngó Sen để Space phản hồi nhanh hơn sau chữ lạ như tên lệnh, Enter giữ phần tự điền và gõ tắt bằng
  ký hiệu hoạt động đúng hơn (#260).
- Cửa sổ cài đặt IBus nay theo bản fcitx5. Mục **Sửa mạnh tay đến đâu** và công tắc thử nghiệm Sửa rộng đã bỏ. Khi
  bật **Sửa chữ gõ sai**, Ngó Sen luôn sửa ở mức mạnh nhất, kể cả chữ gõ lệch hai ba phím trong Telex (#261).
- Trang Emoji bỏ hai mục **Phím chọn emoji** và **Số emoji hiện ra**. Mỗi từ hiện tối đa năm emoji. Bấm `;` để chọn
  emoji đầu, Tab để chọn emoji thứ hai và phím số để chọn các emoji sau. Cách bấm Tab rồi bấm số đã bỏ. Khi gõ VNI,
  phím số dùng để thêm dấu nên không chọn emoji (#261).
- **Gợi ý cụm chữ** ở trang Đoán chữ thành công tắc bật/tắt (bật sẵn, gợi cụm hai chữ). Ai đã tắt thì vẫn tắt,
  kể cả khi nhập cài đặt từ bản fcitx5 hoặc khôi phục bản sao lưu (#261).
- Hai công tắc viết hoa gộp thành **Tự viết hoa đầu câu và đầu dòng**. Mục Tự viết hoa trên menu thanh trên cùng
  nay là một mục bật/tắt, thay cho menu con. Nếu đã bật viết hoa đầu văn bản, công tắc mới sẽ bật sau khi cập nhật.
  Mục **Vẫn gõ dd ra đ khi tự khôi phục** cũng đã bỏ (#261).

### Sửa

- Giữ lựa chọn tắt **Gợi ý cụm chữ** khi nhập cài đặt từ bản fcitx5 ở lần chạy đầu hoặc khi khôi phục bản sao lưu.
  Trước đây, Ngó Sen bỏ qua `PhraseSuggestions=False` trong tệp cài đặt của bản fcitx5 mới hơn, khiến gợi ý bật
  lại (#261).
- Trong chế độ Gạch chân (preedit) trên GNOME, bấm Backspace ngay sau dấu cách kết thúc một chữ nay chỉ mở lại chữ
  khi GNOME có thể xóa đúng chỗ. Các trường hợp còn lại chỉ xóa dấu cách vừa gõ. Trước đây, `go ` có thể thành
  `go go` ở đầu ô trống trong Firefox hoặc ở chữ đầu trong LibreOffice Writer. Giữa dòng trong Writer, `go go `
  có thể thành `gogo`. Đã thử trên Ubuntu 26.04 với GNOME 50.1 trong Firefox và LibreOffice Writer (#260).
- Trang Đoán chữ không còn làm mờ Gợi ý cụm chữ khi tắt Đoán dấu mà vẫn bật Sửa chữ gõ sai: gợi ý vẫn chạy trong trường hợp này, như bản fcitx5 (#259).

## [1.9.0-1] — 15/12/2026

Gõ tắt dùng được ký hiệu trên bàn phím như `>=` để gõ `≥`, và công tắc Học từ chữ bạn gõ nay chạy riêng.
Trong Hylki, `đầu` và `ạ` không còn mất dấu. Dùng lõi Ngó Sen `ngosen-1.17.0-1`. Tải gói ở
[release ibus-ngosen-1.9.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.9.0-1).

### Thêm

- Gõ tắt dùng được ký hiệu trên bàn phím, như `>=` ra `≥`, `+-` ra `±` và `!=` ra `≠`, kể cả khi thêm từ tệp.
  Chữ gõ tắt bung khi đứng đầu chữ và có dấu cách ngay sau, trong các app mà Ngó Sen đọc được chữ trong ô (hầu hết
  app). Gõ liền `a>=b` hoặc gõ trong terminal hay ô mật khẩu thì giữ nguyên như đã gõ (ngosen/ngosen#1384).
  Cửa sổ cài đặt cũng nhận chữ gõ tắt bằng ký hiệu (#255).
- Từ điển thêm 135 chữ hay gặp khi chat, như `gòi`, `chời` và `zậy` (ngosen/ngosen#1376). Gõ `xinhj` ra `xịnh`
  (ngosen/ngosen#1377).

### Thay đổi

- Nhận lõi `ngosen-1.17.0-1` (thay cho `ngosen-1.16.0-1`) (#255).
- Công tắc **Học từ chữ bạn gõ** nay chạy riêng. Khi tắt cả Đoán dấu lẫn Sửa chữ gõ sai, Ngó Sen vẫn học chữ có
  dấu bạn gõ và giữ nguyên mọi chữ. Ai chưa từng nhận thông báo học chữ sẽ được báo một lần khi bắt đầu học.
  Muốn thôi học, tắt công tắc này ở trang Đoán chữ (ngosen/ngosen#1375, #255).
- Bản IBus bỏ qua bước sửa dấu cách bấm sớm hoặc trễ một phím (`truowc sddi` → `trước đi`) vì lõi coi mọi ô nhập
  qua IBus đều báo chữ trễ.

### Sửa

- Trong Hylki trên GNOME, gõ `ddaafu` ra `đầu` và `vaang aj` ra `vâng ạ` ngay cả khi chữ ký bên dưới con trỏ có
  các chữ cái vừa gõ (#248, ngosen/ngosen#1386).
- Gõ `duaanr` ra `duẩn` (ngosen/ngosen#1380) và `huowang` ra `hướng` (ngosen/ngosen#1381).
- Khi Đoán dấu không thêm dấu, chữ gõ trượt vẫn giữ dấu do chính các phím đã gõ tạo ra. Chẳng hạn, `khoong` gõ
  trượt được sửa thành `không` (ngosen/ngosen#1361).
- Gõ `cso` ra `có`.

## [1.8.0-1] — 13/12/2026

Thêm gõ tắt từ tệp của Unikey, EVKey hoặc ibus-bamboo; công tắc giữ nguyên từng chữ viết tắt khi chat; thử nghiệm sửa
cả chữ trượt 2–3 phím. Trong Hylki chữ không còn mất dấu. Dùng lõi Ngó Sen `ngosen-1.16.0-1`. Tải gói ở
[release ibus-ngosen-1.8.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.8.0-1).

### Thêm

- Trang Gõ tắt có **Thêm…** và **Lưu…** trong mục **Tệp gõ tắt**: mang danh sách gõ tắt từ Unikey, EVKey hoặc
  ibus-bamboo sang (`ukmacro.txt`, `evkmacro.txt`), hoặc lưu ra tệp mà ba bộ gõ đó mở được. Chữ bạn đã có mà tệp
  ghi khác thì giữ nghĩa của bạn, trừ khi bạn chọn **Dùng nghĩa trong tệp**; **Hoàn tác** trả bảng về như trước
  (#249).
- Mỗi chữ viết tắt khi chat trong trang Gõ tắt có công tắc: tắt đi thì chữ đó giữ nguyên như gõ, bật lại thì bung
  (#249).
- Thử nghiệm: công tắc **Sửa cả chữ trượt 2–3 phím** trong trang Đoán dấu sửa cả chữ có hai, ba phím gõ trượt
  sang phím bên cạnh (`rhyws` → `thứ`, `ffuwowhgf` → `trường`). Chỉ với kiểu gõ Telex, mặc định tắt (#249).
- Bung chữ viết tắt khi chat có thêm 13 chữ: bth, bthg (bình thường), klq (không liên quan), lsao (làm sao), mqh
  (mối quan hệ), ntin (nhắn tin), nvay (như vậy), qhe (quan hệ), qtrong (quan trọng), sdung (sử dụng), vde
  (vấn đề), đky (đăng ký) và mxh (mạng xã hội) (#249).

### Thay đổi

- Nhận lõi `ngosen-1.16.0-1` (thay cho `ngosen-1.15.3-1`) (#249). Bấm Backspace ngay sau một chữ viết tắt khi chat
  chỉ lấy lại chữ bạn gõ lần đó; chữ viết tắt không còn tự bị giữ nguyên sau hai lần Backspace. **Quên hết** ở
  trang Đoán dấu không xoá những chữ viết tắt đang được giữ nguyên như gõ.
- Gõ tắt gõ bằng chữ thường giữ nguyên chữ hoa bạn đã viết: `blackpink` ra `BLACKPINK`, `vn` ra `Việt Nam`
  (#249).

### Sửa

- Mục **Gợi ý chữ** trong menu chế độ hiện lại khi tắt Đoán dấu mà vẫn bật Sửa chữ gõ sai, như cài đặt mặc định
  (#249). Trước đây cài đặt mặc định không có cách nào bật Gợi ý chữ.
- Gõ dấu câu như dấu chấm, dấu phẩy cũng bỏ phím thừa hoặc tách từ như Space (`đượcd,` → `được,`,
  `côngty.` → `công ty.`), trừ trong terminal và thanh địa chỉ (#249).
- Trong Hylki, chữ không còn mất dấu khi chữ ký bên dưới con trỏ có các chữ cái vừa gõ (`email nafy` thay vì
  `email này`) (#248, #249).

## [1.7.1-1] — 11/12/2026

Sửa chữ gõ sai thành công tắc riêng, bật sẵn; Đoán dấu tắt sẵn. Chọn emoji bằng một phím. Trên GNOME 48 trở lên chữ
còn gạch chân không còn mất khi bấm sang cửa sổ khác. Dùng lõi Ngó Sen `ngosen-1.15.3-1`. Tải gói ở
[release ibus-ngosen-1.7.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.7.1-1).

### Thêm

- Nhận lõi `ngosen-1.15.3-1` (thay cho `ngosen-1.15.1-1`) (#246). Công tắc mới **Sửa chữ gõ sai** ở trang Đoán dấu, bật sẵn:
  chữ gõ trượt phím được sửa mà giữ nguyên dấu bạn gõ (`xem phmi` thành `xem phim`). Chữ tiếng Anh gõ đúng
  (`scar`, `going`) không còn bị coi là gõ trượt.
- Chọn emoji bằng một phím (#246): `;` chèn emoji đầu, Tab emoji thứ hai, phím số các emoji sau; bấm Backspace
  ngay sau thì lấy lại chữ. Trang Emoji có thêm ô **Phím chọn emoji** (giữ được cách cũ "Tab rồi bấm số", hợp
  với VNI), ô **Số emoji hiện ra** (1–5), công tắc **Từ khoá có sẵn** và nút **Bật hết / Tắt hết** cho từng
  emoji. Cài mới thì Từ khoá có sẵn tắt; máy đang dùng cập nhật lên vẫn giữ bật.
- Cửa sổ cài đặt có mục **Đưa về mặc định…** trong menu ở góc trên, như bản fcitx5 (#241): đưa mọi cài đặt
  về mặc định, xoá gõ tắt, từ thêm vào từ điển, phím tự đặt, từ khoá emoji, chế độ đã nhớ cho từng app và danh
  sách app bật Emoji, Teencode, Gợi ý chữ. Danh sách app dùng Vim mode, những gì Đoán dấu đã học và công tắc học
  được giữ. Hộp hỏi lại trước khi làm, và có nút Hoàn tác ngay sau đó. Nếu một tệp không đọc được thì không tệp
  nào bị đổi.

### Thay đổi

- Đoán dấu nay tắt sẵn vì có thể đổi cả chữ cố ý gõ không dấu (`mac` thành `mạc`). Khi cập nhật, Ngó Sen tắt
  Đoán dấu cả khi bạn đã bật; ai đã tắt Đoán dấu thì Sửa chữ gõ sai cũng tắt theo. Bật lại ở trang Đoán dấu.
  (#246)

### Sửa

- Trên GNOME 48 trở lên, chữ còn gạch chân không còn mất khi bấm sang cửa sổ khác: extension GNOME Shell của Ngó
  Sen giữ chữ lại và gõ vào khi bạn quay về đúng cửa sổ đó (ngosen/ngosen#1286). Khi mutter tự giữ được chữ
  (bản sửa mutter!4618), extension không gõ chữ đó thêm lần nữa (ngosen/ngosen#1302).
- Ở chế độ gạch chân, Backspace ngay sau dấu cách nay mở lại chữ vừa gõ trong Firefox (ngosen/ngosen#1293).

## [1.7.0-1] — 09/12/2026

Gõ không dấu cũng ra chữ có dấu (Đoán dấu, mặc định bật), bung chữ viết tắt khi chat, gợi ý chữ bật cho từng app,
và cửa sổ cài đặt có trang Theo từng app. LibreOffice giao diện X11 trên GNOME Wayland không còn để lại chữ cũ khi
đổi dấu. Dùng lõi Ngó Sen `ngosen-1.15.1-1`. Tải gói ở
[release ibus-ngosen-1.7.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.7.0-1).

### Thêm

- Nhận lõi `ngosen-1.15.1-1` (thay cho `ngosen-1.14.6-1`): khi Caps Lock hay Num Lock đang bật, bấm Shift,
  Caps Lock, Num Lock hay AltGr giữa chừng không còn chốt chữ đang gạch chân; gõ đúp chữ cái cuối rồi Space
  (`khoongg`) ra `không`; gõ tắt tự đặt trùng cách gõ một chữ teencode nay bung khi bấm dấu cách; trình soạn thảo
  Froala trên Chrome chuyển sang gõ gạch chân khi thấy ô rời focus mỗi lần xoá chữ; terminal của Xfce được nhận ra
  là terminal; máy big-endian (s390x) nhận cú bấm chuột trong app X11; trong Gõ Sen với Telex, gõ `iss`, bấm
  Backspace rồi gõ `h` ra `ih` thay vì `ish` (ngosen/ngosen#1034, ngosen/ngosen#1128, ngosen/ngosen#1132,
  ngosen/ngosen#1134, ngosen/ngosen#1138, ngosen/ngosen#1141, ngosen/ngosen#1225, ngosen/ngosen#1232, #236, #240).
- Đoán dấu: gõ không dấu `toi di hoc` ra `toi đi học`, sửa chữ gõ nhầm, và học chữ có dấu bạn gõ. Mặc định bật,
  như bản fcitx5. Chữ đã học lưu ở `~/.local/share/ngosen`, dùng chung với bản fcitx5. Trên IBus, chữ đã đoán
  không trả lại được bằng Backspace hay Ctrl, và chữ phía trước không được sửa lại khi gõ tiếp, vì IBus báo chữ
  quanh con trỏ chậm hơn lõi cần (#236).
- Bung chữ viết tắt khi chat: `ko` ra `không`, `dc` ra `được`. Bấm Backspace ngay sau dấu cách để lấy lại chữ đã
  gõ. Mặc định bật (#236).
- Gợi ý chữ: bật riêng cho từng app bằng phím `g` trong menu chế độ; khung nhỏ dưới con trỏ hiện các chữ mà chữ
  đang gõ có thể thành, phím `;` lấy chữ đầu, Tab lấy chữ thứ hai (#236).
- Cửa sổ cài đặt có trang Đoán chữ: bật tắt Đoán dấu, mức sửa, đoán trong terminal, ca dao tục ngữ, học, gợi ý
  cụm chữ; xem và quên những gì đã học; thôi thay một chữ; danh sách app đang bật Gợi ý chữ. Trang Gõ tắt có danh
  sách chữ viết tắt khi chat và nút bung lại chữ đã giữ nguyên. Bản sao lưu mang theo danh sách app bật Gợi ý chữ
  (#236).
- Cửa sổ cài đặt có trang Theo từng app: xem app nào có chế độ riêng, ngôn ngữ phím chuyển đã nhớ, Emoji, Teencode,
  Gợi ý chữ hay chế độ Vim, và gỡ từng thứ (có Hoàn tác). Trước đây chế độ riêng chọn cho một app không xem hay gỡ
  được trong cửa sổ (#237).

### Sửa

- LibreOffice giao diện X11 (`SAL_USE_VCLPLUGIN=gen`) trên GNOME Wayland: gõ `chungs` nay ra `chúng`, không còn ra
  `Chunúng`. LibreOffice chỉ nhận một trong mấy phím Backspace bộ gõ gửi qua XIM; nay extension GNOME Shell của
  Ngó Sen bấm chúng giúp, như bản fcitx5 (#238). Còn lỗi ở IBus 1.5.32 đến 1.5.34 (như Ubuntu 26.04): ibus-x11
  làm rơi chữ chỉ tiếng Việt mới có (`ư`, `ơ`, `ạ`, `ệ`…) trước khi tới app dùng XIM, ở cả chế độ Sen lẫn gạch
  chân (`người` ra `ngi`). IBus 1.5.35 đã sửa (ibus/ibus#2896); bộ gõ không vá được từ phía mình (#239).

## [1.6.5-1] — 05/12/2026

Ba lệnh của bản IBus đổi tên thành `ibus-ngosen-toggle`, `ibus-ngosen-check` và `ibus-ngosen-save-log`; tên cũ vẫn
chạy. Bản phân phối có thể dựng gói không kèm tiện ích GNOME. Dùng lõi Ngó Sen `ngosen-1.14.6-1`. Tải gói ở
[release ibus-ngosen-1.6.5-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.5-1).

### Thêm

- README có thêm biểu đồ lượt sao ở cuối trang (#226).

### Thay đổi

- Ba lệnh của bản IBus đổi tên thành `ibus-ngosen-toggle`, `ibus-ngosen-check` và `ibus-ngosen-save-log`, để không
  trùng tên lệnh của bản fcitx5. Gói tải từ GitHub vẫn có tên cũ `ngosen-toggle`, `ngosen-check`, `ngosen-save-log`,
  nên phím tắt đã gán vẫn chạy. Bản phân phối muốn cài cạnh bản fcitx5 thì tắt tên cũ bằng
  `-DNGOSEN_IBUS_LEGACY_COMMANDS=OFF` (#229).
- Thêm tùy chọn build `NGOSEN_IBUS_SHELL_EXTENSION`, mặc định bật. Bản phân phối đóng gói bản IBus cùng
  `fcitx5-ngosen` có thể dùng `-DNGOSEN_IBUS_SHELL_EXTENSION=OFF` để bỏ tiện ích `forward-keys@ngosen.github.io`
  khỏi gói IBus vì bản fcitx5 đã cài tiện ích này. Gói tải từ GitHub vẫn kèm tiện ích. Tiện ích chỉ cần trên
  GNOME 50.0 đến 50.3 để chuyển tiếp các phím GNOME bỏ sót. Trên các phiên bản này, nếu gói thiếu tiện ích,
  trang Kiểm tra đổi lời nhắc đăng xuất lại thành thông báo gói thiếu tiện ích và hướng dẫn cập nhật lên
  GNOME 50.4 hoặc cài gói từ GitHub (#231).

## [1.6.4-1] — 03/12/2026

Trên GNOME, chữ sửa dấu trong Firefox và các trang Chromium ít khi phải chờ lâu; tag người
khác trong Lark không còn bị xoá khi gõ tiếp. Dùng lõi Ngó Sen `ngosen-1.14.6-1`. Tải gói ở
[release ibus-ngosen-1.6.4-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.4-1).

### Thêm

- Nhận lõi `ngosen-1.14.6-1` (thay cho `ngosen-1.14.3-1`): trên GNOME, chữ sửa dấu trong Firefox ít khi phải
  chờ lâu. Đo trên GNOME 50.1 khi gõ nhanh, chữ sửa dở hiện lâu nhất khoảng 50 ms thay vì 108 ms;
  trong Chrome lâu nhất khoảng 7 ms thay vì 54 ms. Trên các trang Chromium, gõ nhanh ngay sau khi bấm
  Backspace giữa chữ không còn thỉnh thoảng mất dấu, và ô chat Messenger, ô bình luận Facebook hiện chữ đã sửa ngay
  khi trang xoá xong. Tag người khác trong Lark không còn bị xoá khi chọn tên rồi gõ tiếp (ngosen/ngosen#1075,
  ngosen/ngosen#1083, ngosen/ngosen#1084, ngosen/ngosen#1091, ngosen/ngosen#1093, ngosen/ngosen#1114).

## [1.6.3-1] — 26/11/2026

Trong ô soạn thảo của Chrome trên GNOME (như ô viết bài voz), chữ vừa sửa dấu không còn thỉnh thoảng mất; trong WPS
Office 12, thêm dấu không còn giữ lại chữ cũ. Dùng lõi Ngó Sen `ngosen-1.14.3-1`. Tải gói ở
[release ibus-ngosen-1.6.3-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.3-1).

### Sửa

- Trong ô soạn thảo của Chrome trên GNOME (như ô viết bài voz), chữ vừa sửa dấu không còn thỉnh thoảng mất ("người" ra
  "ời"): ô rời focus vài lần sau mỗi lần xoá, có lúc quay lại chỉ vài ms, và chữ gửi đúng lúc đó bị mất. Bộ gõ nay chờ
  ô ở yên rồi mới gửi (ngosen/ngosen#1025) (#215).
- Gõ trong WPS Office 12 không còn giữ lại chữ cũ khi thêm dấu ("tiếng" ra "tieêngếng"), và trong bảng tính dấu vừa
  thêm không còn hay mất ("thử" ra "thu"): bộ gõ nay nhận ra WPS theo tên cửa sổ (ngosen/ngosen#1027) (#216).

## [1.6.2-1] — 26/11/2026

Gõ trong ô soạn thảo của Chrome trên GNOME (như ô viết bài voz) không còn mất dấu sau Backspace hay mất chữ khi gõ
nhanh. Dùng lõi Ngó Sen `ngosen-1.14.2-1`. Tải gói ở
[release ibus-ngosen-1.6.2-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.2-1).

### Thêm

- Nhận lõi `ngosen-1.14.2-1`: trong editor của Antigravity, chữ không còn bị dính phần cũ lẫn phần mới
  ("tiêngếng") hay để nguyên phím thô ("ddaay") khi máy đang bận; ở ô viết bài voz và các ô soạn thảo trên web, chữ có
  dấu hiện sớm hơn khoảng 40–60 ms; gõ `tieesng` hiện "tiế" ngay thay vì thoáng hiện "tíê", `cuow` ra "cươ"
  (ngosen/ngosen#987, ngosen/ngosen#990, ngosen/ngosen#995, ngosen/ngosen#999, ngosen/ngosen#1004,
  ngosen/ngosen#1009) (#212).

### Sửa

- Trong ô soạn thảo của Chrome trên GNOME (như ô trả lời của diễn đàn), gõ xong một chữ rồi bấm Backspace để thêm dấu
  không còn ra "banf" thay vì "bàn": focus nảy ra rồi vào lại ngay sau dấu cách không làm mất chữ vừa gõ nữa (#211).
- Gõ nhanh trong ô soạn thảo đó không còn mất chữ hay ra "trươngf", "vieetj": ô rời focus một lúc sau mỗi lần xoá và
  xoá từng ký tự rất chậm, nay bộ gõ chờ ô quay lại và xoá xong rồi mới gửi chữ (#211).

## [1.6.1-1] — 25/11/2026

Gợi ý emoji tắt sẵn, bật cho từng app; bấm Ctrl+Shift chậm vẫn đổi Anh/Việt; cài được trên Fedora 45. Dùng lõi Ngó Sen
`ngosen-1.14.1-1`. Tải gói ở
[release ibus-ngosen-1.6.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.1-1).

### Thêm

- Nhận lõi `ngosen-1.14.1-1`: Firefox không còn mất chữ khi gõ ngay trước một link, và bản Flatpak không còn mất
  dấu thanh khi gõ nhanh sau một lần sửa ("được" ra "đưc"). Với bảng mã Unicode tổ hợp, terminal chạy bash hay fish
  không còn mất chữ trước dấu thanh ("nhiều" ra "nhều"). Telex gõ "booots" ra "boots"; gõ kéo dài chỉ giữ dấu ở chữ
  đầu, như "afaaa" ra "àaaa", giống UniKey. Danh sách emoji tự ẩn sau 4 giây để yên; ở cuối câu, bấm `Tab` rồi mới
  chọn emoji bằng số, còn số gõ khi danh sách vừa hiện được nhập như thường. "Lưu nhật ký gõ" giữ khoảng nửa phút
  gõ gần nhất trong trình duyệt thay vì 7 giây (ngosen/ngosen#970, ngosen/ngosen#975, ngosen/ngosen#952,
  ngosen/ngosen#976, ngosen/ngosen#980, ngosen/ngosen#973, ngosen/ngosen#968, ngosen/ngosen#953) (#205).

### Sửa

- Cài được bằng lệnh một dòng `install.sh --ibus` trên Fedora 45; release có thêm gói cho x86_64 và aarch64. Trước
  đây lệnh báo không có gói dựng sẵn (#207).
- Bấm Ctrl+Shift chậm vẫn đổi được Anh/Việt: giữ tới một giây vẫn tính, như bản fcitx5; trước đây quá nửa giây là
  không có tác dụng. Trang "Có gì mới" trong cửa sổ cài đặt nay hướng dẫn đúng cách bật và chọn emoji, và ví dụ gõ
  kéo dài ra "àaaa" như bản lõi mới (#206).

### Thay đổi

- Gợi ý emoji nay tắt sẵn ở mọi app, như bản fcitx5; bấm `` ` `` rồi `w` để bật cho từng app muốn dùng. Danh sách app
  đã tắt emoji trước đây không còn dùng; trang **Emoji** trong cửa sổ cài đặt nay liệt kê "App đã bật emoji", và sao
  lưu trao đổi danh sách này với bản fcitx5 (#206).

## [1.6.0-1] — 22/11/2026

Ở chế độ gạch chân, bôi đen một từ rồi gõ phím dấu để đổi dấu; phím chuyển mã chạy trên KDE, Sway và Hyprland;
hàng emoji trên KDE hiện số một lần; có lệnh để nhờ AI giúp. Dùng lõi Ngó Sen `ngosen-1.14.0-1`. Tải gói ở
[release ibus-ngosen-1.6.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.6.0-1).

### Thêm

- Lệnh `ngosen-check` in kết quả Kiểm tra máy ra terminal, kèm cách sửa từng bước, để AI chạy lệnh được đọc. Lệnh
  không đổi gì trên máy (#188).
- Lệnh `ngosen-save-log` lưu nhật ký gõ từ terminal như mục "Lưu nhật ký gõ" trong menu, rồi in đường dẫn tệp (#189).
- Lên lõi ngosen-1.14.0-1: ở chế độ gạch chân, bôi đen một từ đã gõ rồi gõ phím dấu thì từ hiện lại với dấu mới (bôi đen
  "tiềng", gõ `s` ra "tiếng") ở app GTK 4 và Chrome, như Gõ Sen đã làm; gõ lại phím dấu đó để giữ phím. App khác vẫn
  thay từ bằng phím như trước. Gợi ý emoji không còn hiện cho chữ cái đơn, con số và chữ tắt khi chat, như `t` ra 🦖
  hay `ng` ra 🆖 (#199).

### Bỏ

- Bỏ ô "Kiểm tra chính tả" khỏi cửa sổ cài đặt và menu trên thanh trên cùng, vì nó chỉ có tác dụng khi "Tự khôi
  phục từ gõ sai" đang bật: nay Tự khôi phục luôn so với từ điển, như bản fcitx5. Ai từng tắt ô này để giữ dấu cho
  chữ kiểu chat như `zậy`, `kạ`, hãy bật Teencode cho app đó (bấm `` ` `` rồi `t`), hoặc thêm chữ muốn giữ vào Từ
  điển tuỳ chỉnh (ngosen/ngosen#112) (#183).

### Sửa

- Trên KDE, Sway và Hyprland, bôi đen chữ trong app GTK3 hay Firefox rồi bấm phím chuyển mã nay đổi được chữ, như bản
  fcitx5; trước đây phím không làm gì. Gói cần thêm `libwayland-client`, thường đã có sẵn (#190, #202).
- Trên KDE Plasma, hàng emoji không còn hiện số hai lần kiểu "1. 1.😂": bộ gõ gửi số làm nhãn riêng thay vì ghép vào emoji. Trên GNOME, số trong hàng emoji nay có màu nhạt và cách emoji một khoảng (#198).

### Thay đổi

- README ghi lệnh cài một dòng `install.sh --ibus` của Ngó Sen ở đầu phần Cài đặt, và `--uninstall` để gỡ; tải gói
  cài bằng tay thành mục riêng (#200).

## [1.5.1-1] — 22/11/2026

xterm gõ đúng khi bấm Backspace, cả trên Wayland lẫn X11; terminal xterm.js trong app chưa có tên được tự nhận ra
và nhớ sau khi khởi động lại; app không tên giữ lựa chọn của từng ô khi đổi cửa sổ. Bản này nay tên là Ngó Sen bản
IBus, README chỉ rõ bước nào chỉ cho GNOME. Dùng lõi Ngó Sen `ngosen-1.13.2-1`. Tải gói ở
[release ibus-ngosen-1.5.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.5.1-1).

### Sửa

- Gõ trong xterm có bấm Backspace không còn sai dấu: bộ gõ nhận ra app XIM như bản fcitx5 (#178).
- App không có tên giữ lựa chọn Vim mode, gợi ý emoji và teencode của từng ô khi đổi cửa sổ rồi quay lại, như bản fcitx5 (#179).
- Bấm phím chuyển mã ở app không cho đọc chữ đang bôi đen (như LibreOffice Writer) thì dòng báo chỉ thêm cách dán chữ vào trang Chuyển mã (#181).
- xterm trên X11 không còn thừa chữ khi đổi dấu: bộ gõ chờ phím Backspace mà xterm trả lại thay vì tưởng là người dùng bấm (#182).
- Lên lõi ngosen-1.13.2-1: terminal của Orca IDE không còn lặp chữ, quay lại terminal của VS Code hay các IDE Electron từ cửa sổ khác không còn ra chữ sai, chuyển mã ở ô như VS Code không còn lấy chữ bôi đen ở app khác, và trang Emoji sửa vài lỗi. Terminal xterm.js trong app chưa có tên trong danh sách được tự nhận ra sau vài từ đầu và nhớ cả sau khi khởi động lại, trong `~/.config/ngosen/ngosen-web-terminal-apps.conf`, như bản fcitx5 (#193).

### Thay đổi

- Lời dặn chuyển sang bản fcitx5 (README và cửa sổ cài đặt) nay ghi đúng: trên Fedora lệnh cài cũng tự thay bản này, chỉ openSUSE và Arch phải gỡ `ibus-ngosen` trước (#184).
- Ô "Phím tắt menu chế độ gõ" trong cửa sổ cài đặt ghi rõ "`` ` (phím trên Tab) ``" thay vì một dấu `` ` `` nhỏ tới mức trông như ô trống (#187).
- Bản này nay tên là Ngó Sen bản IBus thay cho Ngó Sen cho GNOME, trong README, hộp Giới thiệu và mô tả gói: bản này chạy cả trên Cinnamon, Xfce, KDE Plasma khi dùng IBus, và tính năng như bản fcitx5 (#185, #186).
- README ghi rõ "trên GNOME" ở các bước chỉ đúng với GNOME (thêm nguồn nhập, phím tắt `ngosen-toggle`, mở cửa sổ cài đặt) và chỉ người dùng Cinnamon, Xfce, KDE Plasma sang phần thiết lập riêng; distro dùng IBus mặc định như Ubuntu, Fedora Workstation thì bản IBus là lựa chọn đơn giản (#192).

## [1.5.0-1] — 21/11/2026

Gợi ý emoji khi gõ, có trang Emoji để sửa, xuất và nhập từ gợi ý; chuyển mã chữ TCVN3, VNI ngay tại chỗ. Ctrl+Shift
đổi Anh/Việt cho mọi app cùng lúc như UniKey, và lệnh `ngosen-toggle` đổi được từ một phím tắt của GNOME. Teencode theo
từng app và gõ kéo dài chữ. Khớp đủ tính năng bản fcitx5 trừ những mục ghi ở "Có ở bản fcitx5". Dùng lõi Ngó Sen
`ngosen-1.13.1-1`. Tải gói ở [release ibus-ngosen-1.5.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.5.0-1).

### Thêm

- Gợi ý emoji khi gõ như bản fcitx5: gõ xong `cười`, `con mèo` hay `haha` là hiện `Tab: 😂 …` cạnh con trỏ; Tab để
  đánh số rồi chọn bằng số, Space hay Enter lấy cái đầu, Esc giữ nguyên chữ. Tắt riêng cho app đang dùng bằng mục
  "Gợi ý emoji" (phím `w`) trong menu `; cửa sổ cài đặt có trang Emoji (#161).
- Trang Emoji trong cửa sổ cài đặt như bản fcitx5: tìm emoji, bấm vào từ để tắt hay bật, thêm từ của riêng mình, bật
  lại emoji cho app đã tắt. Sao lưu và khôi phục mang theo cả hai danh sách này (#164).
- Chuyển mã như bản fcitx5: bôi đen chữ cũ (TCVN3, VNI…) rồi bấm phím là đổi sang Unicode ngay tại chỗ, cả trong
  Firefox (LibreOffice chưa được). Đặt phím, bảng mã, chữ hoa/thường ở trang Chuyển mã, có ô dán chữ để đổi tại chỗ (#165).
- Nhận lõi 1.13: gợi ý emoji mặc định hiện ở cuối câu thành một hàng, gõ `. ! ?` rồi bấm số để chọn (Telex), emoji
  thêm sau dấu câu; muốn như trước thì chọn "Sau mỗi từ" ở "Gợi ý emoji" trên trang Emoji. Từ tiếng Anh như `cat`,
  `thumbs up` cũng gợi ý emoji, tắt được bằng "Từ khoá tiếng Anh". Gõ kéo dài chữ (`afaaa` ra `àààà`) và không còn ra
  chữ đôi trong terminal dùng xterm.js (ngosen/ngosen#878) (#168).
- Teencode theo từng app như bản fcitx5: bấm ` rồi `t` trong app đang gõ là giữ chữ kiểu `zậy`, `đag` thay vì trả
  về phím đã gõ. Trang Gõ liệt kê các app đang bật, có nút tắt; sao lưu mang theo danh sách này (#169).
- Lệnh `ngosen-toggle` như bản fcitx5: gán vào một phím tắt của GNOME (vd. `Alt + Z` như UniKey) để đổi Anh/Việt cả
  khi chưa bấm vào ô nào. Ngó Sen không phải nguồn nhập đang dùng thì lệnh báo lý do (#174).
- Trang Emoji có nút "Xuất…" và "Nhập…" như bản fcitx5: Xuất lưu các từ mình đã bật ra một file nhỏ, Nhập thêm từ của
  file vào mà giữ nguyên từ mình đã tắt. File của hai bản đọc được lẫn nhau; "Khôi phục bản sao lưu" không nhận file này (#170).

### Thay đổi

- Ctrl+Shift giờ chuyển Anh/Việt cho mọi app cùng lúc như bản fcitx5 và UniKey, trừ app đã chọn "Tắt" trong menu `
  (bấm Ctrl+Shift ở đó mở menu). Muốn mỗi app nhớ riêng như trước thì chọn "Từng app" ở "Phím chuyển áp dụng cho" trên
  trang Gõ (#172).
- Trang Kiểm tra máy nhắc khi Bảng mã không phải Unicode, kèm cách đổi lại; bản báo lỗi copy ra cũng ghi bảng mã. Mục
  "Có ở bản fcitx5" thêm lệnh `ngosen-toggle` (#171).
- Trên GNOME, đặt dấu trong Chrome, Edge và các app khác (trừ Firefox) nhanh hơn: phần xoá và chữ mới được gửi
  cùng lúc thay vì cách nhau một khoảng chờ, như bản fcitx5 (#163).
- Menu ` ghi đang đổi chế độ gõ cho app nào, như "Chế độ gõ cho Firefox", và đánh dấu ✓ cạnh chế độ app đang dùng,
  nên vẫn thấy chế độ hiện tại khi dùng phím mũi tên đi qua các mục (#154).
- README trình bày lại như bản fcitx5, có ảnh cửa sổ cài đặt và đủ tính năng của bản 1.5 (#167).

### Sửa

- Nhận lõi 1.13.1: bấm Backspace khi đang gõ dở chữ kéo dài hay chữ teencode, như `chaiiif` ra `chàiii`, chỉ xoá
  một chữ, không còn mất dấu. Nhập từ emoji bỏ qua từ có ký tự NUL. Lời giải thích dưới Bảng mã nói rõ "Unicode tổ
  hợp" gửi dấu tách khỏi chữ nên terminal và nhiều app gõ sai (#173).
- Trên Plasma, chọn chế độ trong menu ` giờ đổi chế độ chung cho mọi app, như khi đổi trong cửa sổ cài đặt. Trước đây
  lựa chọn bị lưu dưới tên "wayland", áp cho mọi app mà vẫn đè lên cửa sổ cài đặt; lựa chọn cũ dưới tên đó nay được
  bỏ qua (#154).
- Khôi phục bản sao lưu fcitx5 có chế độ Emoji Picker giờ ra Gõ Sen như bản fcitx5, thay vì gạch chân. Mục "Có ở bản
  fcitx5" trong cửa sổ cài đặt chỉ còn những gì bản IBus chưa có, và "Có gì mới" có mục cho bản 1.5 (#166).

## [1.4.1-1] — 18/11/2026

Trên GNOME, gõ nhanh ngay sau khi mở Firefox rồi xoá bằng Backspace không còn mất phím hay lộn chữ. Gõ lại dấu thanh
sau phụ âm cuối ra đúng chữ, và Brave không còn mất dấu. Menu chọn chế độ gõ đóng như bản fcitx5: phím không có trong
menu được gõ ra, click ra ngoài hay để yên 5 giây thì menu đóng. Arch cài được từ AUR. Dùng lõi Ngó Sen
`ngosen-1.12.2-1`. Tải gói ở [release ibus-ngosen-1.4.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.4.1-1).

### Thêm

- Arch và các distro dựa trên Arch cài được từ AUR: `yay -S ibus-ngosen`. Mỗi version mới tự lên AUR khi phát
  hành (#158).

### Thay đổi

- Bỏ nhãn "(thử nghiệm)" sau ba tuỳ chọn "Tự viết hoa đầu câu", "Hai dấu cách thành dấu chấm" và "Tự viết hoa chữ
  đầu văn bản và đầu dòng" trong cửa sổ cài đặt, như bản fcitx5; mặc định giữ nguyên (ngosen/ngosen#796) (#155).

### Sửa

- Bản IBus nhận bản sửa của lõi: trên GNOME, gõ nhanh ngay sau khi mở Firefox, nhấn Backspace hai lần liền không còn
  mất một lần (`nam tieesng`, xoá `ng` rồi gõ lại nay ra `nam tiếng`, trước đây ra `nam tiiếng`) (ngosen/ngosen#815) (#155).
- Bản IBus nhận các bản sửa của lõi 1.12.2: gõ lại dấu thanh sau phụ âm cuối ra đúng chữ (`mooxtj` ra `một`, `toorts`
  ra `tốt` thay vì `mỗ`, `tổ`), `aface` không còn bị cắt thành `ầ` (ngosen/ngosen#835); trên GNOME, gõ nhanh ngay sau
  khi mở Firefox, xoá vài chữ bằng Backspace rồi gõ tiếp không còn thỉnh thoảng ra `nam tiếig` (ngosen/ngosen#831);
  Brave trên GNOME không còn mất dấu hay lộn chữ (`oonr` ra `ổn`) (ngosen/ngosen#842) (#155).
- Menu chọn chế độ gõ (mở bằng `` ` ``) nay đóng như bản fcitx5: bấm phím không có trong menu thì menu đóng và gõ ra
  phím đó thay vì nuốt phím, click ra ngoài hay vào ô đang gõ thì menu đóng, để yên 5 giây thì menu tự tắt (#157).

## [1.4.0-1] — 16/11/2026

Gõ thừa phím sau từ tiếng Việt không còn làm mất dấu: nhấn Space thì bỏ phím thừa, tách `côngty` thành `công ty` hoặc
đổi `nhưg` thành `nhưng`. Nhận các bản sửa của lõi cho Firefox, bảng tính web trên Chrome và app bận trên GNOME; tab
Kiểm tra báo đúng hơn trên desktop khác GNOME. Chữ không phải tiếng Việt như `rose` hiện đúng phím đã gõ, và nhấn
Backspace trong lúc chờ app báo chữ không còn làm mất dấu. Khay IBus hiện V hoặc E, và mục "Tiếng Việt" trong
menu đổi đúng app vừa gõ. Dùng lõi Ngó Sen `ngosen-1.11.2-1`. Tải gói ở
[release ibus-ngosen-1.4.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.4.0-1).

### Thay đổi

- Bản IBus nhận thay đổi từ lõi: gõ thừa phím sau từ tiếng Việt vẫn giữ chữ, như Telex `dduowjcd` ra `đượcd`;
  bấm Space thì bỏ phím thừa (`được`), tách `côngty` thành `công ty` hoặc hiểu `g` là `ng` (`nhưg` thành `nhưng`).
  Bấm Backspace ngay sau đó khôi phục những gì đã gõ; từ thường viết liền như `lênin` vẫn giữ nguyên
  (ngosen/ngosen#756, ngosen/ngosen#757, ngosen/ngosen#760) (#145).
- Bấm Space sau từ kéo dài khi chat giữ nguyên chữ đang hiện, như `ừaaa`, `khônggg` (ngosen/ngosen#768); gõ dấu
  thanh sau phụ âm cuối ở từ có trong từ điển, như `peks` rồi Space, ra `pék` (ngosen/ngosen#753) (#146).
- Chữ không phải tiếng Việt mà vẫn đúng luật đánh vần, như `rose`, `case`, `Sose`, hiện đúng phím đã gõ ngay khi
  không còn từ nào trong từ điển bắt đầu như vậy, thay vì `roé`, `caé`, `Soé`; BackSpace sau chữ như vậy chỉ xoá
  phím cuối. Muốn giữ dấu cho chữ như `tunx` thì nhấn Ctrl, nhấn tiếp thì đổi qua lại giữa phím đã gõ và chữ có
  dấu (ngosen/ngosen#764) (#146).

### Sửa

- Bản IBus nhận các bản sửa của lõi cho GNOME: Firefox không còn xoá mất, đảo hay giữ nguyên chữ khi gõ nhanh kèm
  BackSpace, ngay sau Alt+Tab hoặc trên trang bận (ngosen/ngosen#739, ngosen/ngosen#741, ngosen/ngosen#743,
  ngosen/ngosen#745, ngosen/ngosen#747); bảng tính web Univer trên Chrome không còn sót dấu thanh khi chuyển cell
  (ngosen/ngosen#732); app như ô chat Antigravity ít mất chữ hơn khi máy bận (ngosen/ngosen#767,
  ngosen/ngosen#773) (#146).
- Bản IBus nhận các bản sửa của lõi cho app báo chữ chậm trên GNOME: nhấn Backspace trong lúc chờ không còn làm
  mất dấu (`thuwcx`, Backspace, `j` ra `thực`) hay đặt dấu nhầm sang từ trước (ngosen/ngosen#785,
  ngosen/ngosen#787); ô chat Lark không còn ra `Viĩnh` khi gõ `Vinxh` (ngosen/ngosen#790); trên GNOME
  50.0–50.3, phím Backspace gõ sau khi GNOME làm mất Backspace của Ngó Sen không còn tới thẳng Firefox
  (ngosen/ngosen#789) (#146).
- Tab Kiểm tra đọc biến bộ gõ (`GTK_IM_MODULE`, `QT_IM_MODULE`, `XMODIFIERS`) từ bộ gõ desktop đã chạy lúc đăng nhập,
  không còn đọc của cửa sổ cài đặt: mở cửa sổ từ terminal có biến khác không còn làm tab báo sai (#143).
- Tab Kiểm tra trên Xfce, Cinnamon, KDE Plasma và các desktop khác GNOME không còn báo "Máy đã sẵn sàng" khi Ngó Sen
  chưa có trong danh sách bộ gõ của IBus: tab báo thiếu và có nút "Thêm Ngó Sen". Trên KDE Plasma Wayland, khi IBus
  không chạy, tab chỉ tới Bàn phím ảo thay cho lệnh `ibus start` (#144).
- Trên KDE Plasma và các màn hình dùng khay IBus, biểu tượng khay hiện V hoặc E theo tiếng đang gõ (đăng nhập lại sau
  khi cập nhật). Dấu tích và biểu tượng mục Kiểm tra trong cửa sổ cài đặt không còn hiện thành ảnh vỡ trên Ubuntu
  26.04, Debian 13, Fedora 44 và Arch (#147).
- Bấm "Tiếng Việt" trong menu thanh trên cùng của GNOME hoặc menu khay IBus (KDE Plasma…) đổi đúng tiếng của app vừa
  gõ, và menu hiện đúng tiếng của app đó. Trên KDE không còn cửa sổ "Tiếng Anh/Tiếng Việt" lạc giữa màn hình (#148).
- Sau khi bấm "Thêm Ngó Sen" ở tab Kiểm tra, tab nhắc đăng xuất rồi đăng nhập lại nếu menu IBus chưa có Ngó Sen: khay
  IBus trên KDE Plasma chỉ đọc danh sách bộ gõ lúc khởi động (#150).

## [1.3.0-1] — 12/11/2026

Ctrl+Shift và mục Tắt chỉ đổi Anh/Việt cho app đang dùng, như bản fcitx5. Vim mode cho từng app trong menu `, từ bắt
đầu bằng `/` giữ nguyên như gõ, gõ Telex quên mũ hoặc móc vẫn ra đúng chữ. Menu ` sắp xếp được theo ý mình, cửa sổ
cài đặt có ô tìm và trang "Có gì mới & mẹo", Cứu chữ chạy cả trên Wayland. Dùng lõi Ngó Sen `ngosen-1.10.0-1`. Tải
gói ở [release ibus-ngosen-1.3.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.3.0-1).

### Thêm

- Đổi thứ tự hay ẩn bớt Gõ Sen, Gạch chân và Tắt trong menu phím `, và đặt phím chuyển nhanh (như Ctrl+`) đưa
  app đang dùng sang chế độ kế tiếp rồi nhớ cho app đó, như bản fcitx5. Menu mở ra trỏ sẵn vào chế độ app đang gõ
  (#100).
- Ẩn bớt mục trong menu trên thanh trên cùng (Kiểu gõ, Bảng mã, Kiểm tra chính tả, Gõ tắt, Tự viết hoa…) ở nhóm
  "Hiện trong menu thanh trên cùng" của cửa sổ cài đặt, như bản fcitx5 ẩn mục trong menu khay (#101).
- Chọn giao diện tiếng Anh ở "Ngôn ngữ giao diện" trong cửa sổ cài đặt như bản fcitx5: menu trên thanh trên cùng, menu
  phím ` và thông báo đổi ngay, cửa sổ cài đặt đổi ở lần mở sau (#104).
- Ô "Tìm cài đặt" trên thanh bên của cửa sổ cài đặt như bản fcitx5: gõ không dấu cũng tìm được, Enter hay bấm vào
  kết quả thì mở đúng mục đó; Ctrl+F đưa về ô tìm (#111).
- Trang "Có gì mới & mẹo" trong cửa sổ cài đặt như bản fcitx5: tính năng mới của từng bản và mẹo gõ, mỗi mục có
  nút mở thẳng tới cài đặt liên quan; đầu trang Gõ hiện một mẹo ngẫu nhiên. Nhãn nút không còn bị gãy thành
  nhiều dòng như lỗi vừa sửa ở bản fcitx5 (#112, #118).
- Sau khi cập nhật lên bản có tính năng mới, Ngó Sen báo một lần "Ngó Sen có gì mới?" như bản fcitx5, nút "Xem"
  mở thẳng trang "Có gì mới & mẹo"; cài mới thì không báo (#113).
- Như bản fcitx5, khi terminal hỏi password ẩn chữ (sudo, passwd…) Ngó Sen tự ngừng gõ tiếng Việt: phím đi
  nguyên vẹn, không ghi vào nhật ký gõ; xong tự bật lại. Gõ `vim` hay `nvim` ở terminal rồi Enter thì Ngó Sen
  cho lệnh Vim đi qua nguyên vẹn, từ đầu tiên gõ trong file có dấu ngay; thoát bằng `:q`, `:wq`, `ZZ` (#120).
- Mục Vim mode trong menu phím ` (phím `v`) như bản fcitx5: bật cho app đang dùng thì Ngó Sen theo phím lệnh của
  Vim ở chế độ normal, nhớ riêng cho từng app trong `ngosen-vim-apps.conf`, chép sang từ bản fcitx5 lúc chạy lần
  đầu. Ẩn mục hay đổi phím của nó trong nhóm "Menu chế độ gõ" của cửa sổ cài đặt (#121).
- Như bản fcitx5, một từ bắt đầu bằng / ở đầu dòng hay sau dấu cách được giữ nguyên như đã gõ, nên lệnh chat
  (/cost) và đường dẫn (/usr/share) không bị thêm dấu; và/hoặc, @tên vẫn có dấu. Tắt ở "Gõ thô sau dấu / đầu từ"
  trong nhóm "Gõ nhanh" của cửa sổ cài đặt (#129).
- Mẹo Steam trong trang "Có gì mới & mẹo": Steam chỉ nhận bộ gõ khi chạy bằng `LC_CTYPE=zh_CN.UTF-8 steam`, giao
  diện vẫn giữ ngôn ngữ cũ (#131).

### Thay đổi

- Ctrl+Shift đổi Anh/Việt riêng cho app đang dùng như bản fcitx5: mỗi app nhớ lựa chọn của nó, app chưa đổi lần
  nào thì theo lần đổi gần nhất. Mục "Tiếng Anh" trong menu phím ` thành "Tắt" và cũng chỉ tắt cho app đang dùng.
  Sao lưu và khôi phục mang theo lựa chọn Anh/Việt của từng app, cùng tệp với bản fcitx5 (#94).
- Cứu chữ chạy cả trên phiên Wayland như bản fcitx5, không chỉ X11: lỡ gõ vieetj lúc tiếng Anh rồi nhấp Ctrl+Shift
  là thành việt. Bấm chuột sang chỗ khác trước khi chuyển thì chữ giữ nguyên (#117).
- Menu phím ` bỏ mục "Chế độ gõ mặc định" như bản fcitx5: chọn lại chế độ app vẫn dùng là app đó lại theo cài đặt
  chung, chọn chế độ khác thì nhớ riêng cho app. Phím chuyển nhanh cũng bỏ bước này (#122).
- Công tắc "Gõ Sen" trong cửa sổ cài đặt thành mục "Chế độ gõ" với hai nút Gõ Sen và Gạch chân như bản fcitx5, nhìn
  là biết app chưa chọn riêng đang gõ kiểu nào (#127).
- Dùng lõi Ngó Sen `ngosen-1.10.0-1`: gõ Telex quên mũ ở vần luôn có mũ như `tienf`, `viecj`
  nay ra tiền, việc khi chốt chữ (ngosen/ngosen#696); từ điển có thêm âm tiết của tên xã, phường và dân tộc như Đakrông, Mnông, kmăl
  (ngosen/ngosen#708) (#135).
- Như bản fcitx5, bản IBus nạp danh sách từ tiếng Anh thông dụng. Nhờ vậy tên riêng mở đầu bằng phụ âm ghép như
  plông, drăng, Hrê, Brâu gõ được mà `draw` vẫn là draw (ngosen/ngosen#706), và BackSpace trong một từ tiếng Anh
  đang hiện nguyên phím chỉ xoá một chữ như app thấy (#135).

### Sửa

- Trong cửa sổ ẩn danh của Chrome, Cứu chữ, Cứu dấu và tự viết hoa đầu dòng chạy như ở cửa sổ thường; chữ gõ trong
  đó vẫn không ghi vào nhật ký gõ, như bản fcitx5 (#138).
- Theo lõi `ngosen-1.10.0-1`: gõ thừa chữ `d` sau chữ có `đ` rồi bấm BackSpace không còn mất nét của `đ`
  (ngosen/ngosen#712); từ bắt đầu bằng / không còn bị thêm dấu sau BackSpace trong ô trống, khi app reset sau mỗi
  phím, trong ô soạn thảo của Firefox hay lần gõ đầu sau khi mở lại trình duyệt (ngosen/ngosen#716, ngosen/ngosen#718,
  ngosen/ngosen#719, ngosen/ngosen#721).

## [1.2.3-1] — 11/11/2026

Ở Gõ Sen, từ bắt đầu bằng chữ hoa gõ bằng Shift không còn mất dấu; bấm Enter sau chữ đang gạch chân đổi dấu và bung gõ
tắt như dấu cách. Dùng lõi Ngó Sen `ngosen-1.9.3-1`. Tải gói ở
[release ibus-ngosen-1.2.3-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.2.3-1).

### Sửa

- Ở Gõ Sen, từ bắt đầu bằng chữ hoa gõ bằng Shift không còn bị mất dấu và hiện nguyên phím đã gõ, như "Vieejt" thay vì
  "Việt"; Gạch chân không bị lỗi này (#132).
- Bấm Enter ngay sau chữ đang gạch chân nay ra đúng chữ như bấm dấu cách: đổi dấu sau phụ âm cuối (`mootxj` ra "một")
  và bung gõ tắt, thay vì giữ nguyên phím đã gõ (#133).
- Dùng lõi Ngó Sen `ngosen-1.9.3-1`: gõ từ không phải tiếng Việt liền chữ số như "Sose2026" rồi BackSpace lùi vào phần
  đã gõ nay giữ đúng chữ, không còn rối chữ hay mất dấu (ngosen/ngosen#643, ngosen/ngosen#646, ngosen/ngosen#661);
  BackSpace khi từ đang hiện nguyên phím gõ chuyển phần còn lại thành tiếng Việt, như "thuwcx", BackSpace rồi "j" ra
  "thực" (ngosen/ngosen#651; danh sách từ tiếng Anh của bản fcitx5 chưa có ở bản này); chữ Telex sai chính tả như `moot`, `tienr` giữ nguyên phím đã gõ (ngosen/ngosen#693); thêm vài sửa
  cho trang web trên Chrome như Messenger và bảng tính Lark (ngosen/ngosen#663, ngosen/ngosen#681, ngosen/ngosen#686).

## [1.2.2-1] — 10/11/2026

Gõ Sen ở mọi app như bản fcitx5, kể cả app Electron, Chrome và terminal trên X11; biểu tượng và logo giống bản fcitx5;
cửa sổ cài đặt không còn cắt chữ. Dùng lõi Ngó Sen `ngosen-1.9.0-1`. Tải gói ở
[release ibus-ngosen-1.2.2-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.2.2-1).

### Thay đổi

- Biểu tượng bộ gõ và logo cửa sổ cài đặt giống bản fcitx5, bỏ chữ V gạch chân (#115).
- Gõ Sen ở mọi app như bản fcitx5, kể cả app Electron (VS Code, Discord…), Chrome và terminal trên X11: Ngó Sen không
  còn tự gạch chân ở những app này. App nào gõ sai thì bấm phím ` chọn Gạch chân cho riêng app đó. Tuỳ chọn trong cửa
  sổ cài đặt đổi tên thành "Gõ Sen" (#116).

### Sửa

- Cửa sổ cài đặt hiện đủ giá trị đang chọn, không còn cắt "Ctrl+Shift" thành "C…" hay "Unicode" thành
  "U…" ở một số cỡ cửa sổ (#114).

## [1.2.1-1] — 09/11/2026

Trên GNOME chỉ còn một nguồn nhập: Ngó Sen tự bỏ "Tiếng Anh (Mỹ)" trùng một lần và luôn gõ trên bàn phím kiểu Mỹ.
Ô địa chỉ Chrome và Chromium gõ thẳng khi Gõ Sen như bản fcitx5; cửa sổ cài đặt xếp các mục ở thanh bên trái; tab
Kiểm tra báo đúng hơn và dọn được những gì lệnh cài fcitx5 để lại; bản sao lưu ghi rõ bản nào tạo ra. Dùng lõi Ngó
Sen `ngosen-1.9.0-1`. Tải gói ở
[release ibus-ngosen-1.2.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.2.1-1).

### Thêm

- Trên GNOME, Ngó Sen tự bỏ nguồn nhập "Tiếng Anh (Mỹ)" một lần khi vừa được thêm, vì Ctrl+Shift đã chuyển sang
  tiếng Anh; mục "Kiểm tra" có nút "Chỉ dùng Ngó Sen" làm việc này sau đó (#106).

### Thay đổi

- Ngó Sen luôn gõ trên bàn phím kiểu Mỹ, như Telex và VNI cần; trước đây nó giữ bàn phím của nguồn nhập dùng
  ngay trước, có thể là bàn phím Đức hay Pháp (#106).

### Sửa

- Hướng dẫn cài bảo đăng xuất rồi đăng nhập lại thay cho `ibus restart`: sau lệnh đó GNOME không báo loại ô
  cho bộ gõ tới lần đăng nhập sau, nên ô địa chỉ và terminal có thể gõ sai (#107).
- Bản sao lưu ghi rõ do bản IBus tạo, để bản fcitx5 (từ lõi có ngosen/ngosen#648) khôi phục nó mà không xoá các
  app đã chọn riêng tiếng Việt hay tiếng Anh trong máy (#98).
- Khi Gõ Sen, ô địa chỉ của Chrome và Chromium gõ thẳng như bản fcitx5, không còn gạch chân; lõi vẫn kiểm
  phần trình duyệt tự điền trước khi xoá (#103).
- Tên các tab trong cửa sổ cài đặt không còn bị cắt ở cỡ cửa sổ mặc định: thanh tiêu đề bỏ chữ "Ngó Sen", tab
  "Kiểm tra máy" thành "Kiểm tra", và Giới thiệu chuyển vào menu ☰ thành hộp thoại "Giới thiệu Ngó Sen" (#95).
- Cửa sổ cài đặt xếp các mục ở thanh bên trái như Cài đặt của GNOME, tên mục không còn bị cắt khi thu hẹp
  cửa sổ; cửa sổ hẹp thì chỉ hiện một bên, có nút quay lại (#102).
- Tab Kiểm tra báo đúng hơn: fcitx5 đang giữ bộ gõ thì nói thẳng thế thay vì bảo chạy IBus; extension sửa
  lỗi GNOME 50.0–50.3 được kiểm cả khi chỉ vài app chọn Gõ Sen; nguồn nhập đang dùng không phải Ngó Sen thì nhắc
  phím đổi nguồn mà không tính là bước phải sửa; app X11 đi qua fcitx5 được gọi đúng tên; kết quả chép ra ghi số
  app chọn cách gõ riêng (#96).
- Chuyển từ bản fcitx5 sang: tab Kiểm tra tìm biến môi trường, mục tự chạy, biểu tượng ẩn và lựa chọn im-config mà
  lệnh cài fcitx5 để lại, kể cả khi fcitx5 đang giữ bộ gõ, và có nút xoá những tệp còn y nguyên (có Hoàn tác); tệp
  đã sửa tay thì chỉ ra đường dẫn. Hộp thoại "Chuyển sang bản fcitx5" bỏ câu hứa sai, nói rõ cách làm trên từng
  distro và có nút sao lưu trước; README thêm mục chuyển qua lại hai bản (#99).
- Mục 1.2.0-1 trong lịch sử gói deb và rpm ghi đúng thứ Hai 09/11/2026; rpmbuild hết cảnh báo ngày sai, và
  bộ kiểm phiên bản trước khi phát hành giờ bắt lỗi thứ sai (#93).
- Chữ cũ từ trước 1.2.0 được sửa: mô tả gói và trang AppStream nói Gõ Sen là mặc định và Ctrl+Shift đổi Anh/Việt,
  mẫu báo lỗi hỏi Gõ Sen hay gạch chân, Cứu chữ ghi rõ chỉ chạy ở phiên X11, từ điển trống ghi "Chưa có từ nào."
  thay vì "0 từ" (#97).

## [1.2.0-1] — 09/11/2026

Gõ Sen là mặc định và nhớ cách gõ chọn riêng cho từng app; nhấp Ctrl+Shift đổi Anh/Việt; thêm Cứu chữ, Cứu dấu,
gõ tắt khi tiếng Anh, sao lưu và khôi phục, tab Keymap, menu phím ` và tab "Kiểm tra máy" như bản fcitx5; trên
Wayland biết app đang gõ qua portal của GNOME. Dùng lõi Ngó Sen `ngosen-1.9.0-1`. Tải gói ở
[release ibus-ngosen-1.2.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.2.0-1).

### Thêm

- Nhấp Ctrl+Shift để đổi Anh/Việt như UniKey, ngay trong Ngó Sen: đổi cho mọi app cùng lúc, nhớ cả khi khởi động
  lại; thanh trên cùng hiện V hoặc E và menu có dòng "Tiếng Việt" có ✔ hoặc ✖ như các tuỳ chọn khác để bấm. Cửa
  sổ cài đặt cho đổi sang Shift+Alt hoặc tắt phím này; Super+Space vẫn đổi nguồn nhập như cũ. Ô mật khẩu luôn gõ
  tiếng Anh (#50, #61).
- Chọn "Phím khác…" trong cửa sổ cài đặt để tự bấm tổ hợp phím chuyển Anh/Việt; phím tắt GNOME đã dùng, phím
  đơn và Shift kèm một phím bị từ chối (#51).
- Sao lưu và khôi phục cài đặt, gõ tắt, bảng phím, từ điển và trạng thái Anh/Việt từ menu của cửa sổ cài đặt, cùng
  tệp JSON với bản fcitx5 nên chuyển qua lại được giữa hai bản. Khôi phục kiểm cả tệp trước khi ghi, báo trước những
  gì bản IBus không giữ được (chế độ emoji, tắt tiếng Việt theo app, phím chuyển chỉ một phím) và có nút Hoàn tác trả lại
  đúng như cũ; Ngó Sen đang chạy đổi Anh/Việt theo bản sao lưu ngay (#54).
- Cứu dấu: khi bật "Gõ Sen ở app cho phép", bấm chuột ngay sau một chữ rồi gõ phím dấu để sửa dấu chữ đó (chao,
  f → chào); Tab hay Esc trả lại phím vừa gõ. Bôi đen chữ rồi gõ phím dấu cũng được, nhưng chỉ ở app X11: app đi
  qua GNOME Shell gõ chữ trên vùng bôi đen bằng gạch chân (#52).
- Cứu chữ, bật sẵn như bản fcitx5: lỡ gõ tiếng Anh rồi bấm phím chuyển về tiếng Việt thì Ngó Sen gõ lại chữ vừa
  gõ có dấu (vieetj → việt); Tab hay Esc trả lại như cũ. Chữ không chắc là tiếng Việt thì chỉ hiện gợi ý, Enter
  hoặc bấm vào gợi ý để nhận. Hiện chỉ chạy trên phiên X11, nơi Ngó Sen thấy được cú bấm chuột dời con trỏ; trên
  Wayland và ở ô địa chỉ của trình duyệt thì chưa. Ai đã cài sẽ thấy tính năng này bật sau khi cập nhật; tắt được
  trong cửa sổ cài đặt (#76, #78).
- Menu phím ` nhớ Gõ Sen hay gạch chân riêng cho từng app như bản fcitx5, thay vì đổi cho mọi app cùng lúc; mục
  mới "Chế độ gõ mặc định" (phím r) bỏ lựa chọn riêng của app đó. App chưa nhận ra tên thì vẫn đổi cách gõ chung
  (#87).
- Sao lưu và khôi phục mang theo cả cách gõ chọn riêng cho từng app, cùng tệp với bản fcitx5; luật tắt tiếng Việt
  hay chọn emoji theo app vẫn được giữ lại cho bản fcitx5 (#88).
- Hai dấu cách thành ". " và -- thành "—", như bản fcitx5: bật trong cửa sổ cài đặt, mục "Gõ nhanh"; mặc định
  tắt (#77).
- Gõ tắt cả khi đang gõ tiếng Anh, như bản fcitx5: gõ "ko" rồi dấu cách vẫn ra "không"; bật trong cửa sổ cài đặt,
  mục gõ tắt; mặc định tắt. Ai đã cài bản trước cũng nhận lựa chọn của bản fcitx5 cho tuỳ chọn này và cho hai dấu
  cách, -- (#79).
- Cửa sổ cài đặt có tab "Kiểm tra máy": kiểm IBus, nguồn nhập và biến môi trường, sửa vài bước bằng một
  nút (chạy hay khởi động lại IBus, thêm Ngó Sen vào nguồn nhập), chép kết quả để gửi báo lỗi (#46).
- Tab "Kiểm tra máy" báo thêm hai bước trên GNOME: khi dùng Gõ Sen trên GNOME 50.0–50.3, extension sửa lỗi có đang
  chạy không, kèm nút bật; trên Wayland, máy có thiếu xdg-desktop-portal-gnome không, vì thiếu nó thì Ngó Sen không
  biết đang gõ trong app nào (#86).
- Cửa sổ cài đặt có tab "Keymap" để thêm, sửa, xoá phím của keymap tuỳ chỉnh (dùng với kiểu gõ Custom) và
  nạp sẵn bảng phím Telex, VNI, VIQR… như bản fcitx5; không cần sang bản fcitx5 để soạn nữa (#53).
- Bấm ` để mở menu chế độ gõ như bản fcitx5: 1 chọn Gõ Sen, q chọn gạch chân cho app đang dùng, e chọn tiếng Anh
  cho mọi app. Bấm ` hai lần để gõ ra `; lúc gõ tiếng Anh ` gõ như thường, kiểu gõ VIQR hay keymap tuỳ chỉnh dùng phím
  nào để bỏ dấu thì phím đó vẫn bỏ dấu. Cửa sổ cài đặt cho đổi phím mở menu sang Shift+~ như ibus-unikey hoặc
  tắt, và đổi phím của từng chế độ (#55).
- Bấm chuột vào một mục của menu ` để chọn chế độ, hoặc dùng mũi tên trên bảng menu; bản IBus cũng hiện được
  bảng chọn của Ngó Sen, để dành cho các tính năng sắp bật (#74).
- Trên Wayland, Ngó Sen biết app đang gõ qua GNOME Shell là app nào, đọc từ portal của GNOME như fcitx5 5.1.22,
  không cần extension; app Flatpak mang tên như khi cài thường. Nhờ vậy các luật riêng từng app của lõi chạy cả ở
  bản IBus: Alacritty không bị gửi ký tự DEL mà nó sẽ dán ra thành rác, ô tìm kiếm của GNOME không sửa dấu hay gõ
  lại chữ (#81).

### Thay đổi

- Ngó Sen gõ thẳng (Gõ Sen) theo mặc định như bản fcitx5, thay cho gạch chân, và tuỳ chọn hết ghi "thử nghiệm".
  Người dùng bản cũ được chuyển sang Gõ Sen một lần khi cập nhật; muốn gạch chân thì bấm ` rồi chọn gạch chân cho
  app đang dùng, hoặc tắt Gõ Sen trong cửa sổ cài đặt cho mọi app chưa chọn riêng (#89).
- Dùng lõi Ngó Sen `ngosen-1.9.0-1`: Cứu chữ hết xoá nhầm chữ khi bấm chuột sang chỗ khác ngay sau phím chuyển
  Anh/Việt (ngosen/ngosen#605), gõ tắt khi đang tiếng Anh hết chèn cụm chữ sau chữ tắt (ngosen/ngosen#604); #69.
- Lõi `ngosen-1.9.0-1`: trong terminal như Ptyxis và GNOME Terminal, Ngó Sen sửa chữ đã
  gõ bằng ký tự DEL gửi kèm chữ mới, terminal xoá bằng nó như khi bấm BackSpace (ngosen/ngosen#620; #80).
- Ở game SDL trong phiên X11, Ngó Sen xoá chữ bằng phím BackSpace bấm qua XTEST như bản fcitx5, thay vì commit
  chữ mới khi chưa xoá được chữ cũ; gói Debian và openSUSE thêm `libxcb-xtest` (#69).
- Ở ô đi qua GNOME Shell, khi gõ gạch chân hay đang tiếng Anh mà GNOME 50.0–50.3 chưa chạy extension, Ngó Sen
  xoá chữ đã gõ qua chữ quanh con trỏ thay vì chuyển phím BackSpace mà GNOME bỏ đi; cần cho Cứu chữ, hai lần
  cách thành ". " và gõ tắt khi tiếng Anh sắp có (#72).

### Sửa

- Gõ -- trong terminal hay ô địa chỉ vẫn giữ nguyên khi bật "Hai gạch nối thành gạch dài", nên "git push --force"
  không còn thành "git push —force" (ngosen/ngosen#625, #83).
- Gõ Sen hiện chữ ngay khi thêm dấu trong Ptyxis, GNOME Console và GNOME Terminal (ngosen/ngosen#630, #83).
- Đổi cài đặt khi đang gõ dở một chữ, từ menu hay cửa sổ cài đặt, không còn làm mất chữ đó: cài đặt mới áp dụng
  khi gõ xong chữ (#83).
- Nhận ra Firefox cài từ gói Fedora, Mullvad Browser và các bản Flatpak của Firefox trên GNOME, để chữ gõ trong
  ô địa chỉ không lẫn với autofill (ngosen/ngosen#634, lõi `ngosen-1.9.0-1`).

## [1.1.4-1] — 08/11/2026

Gõ Sen trên GNOME xoá chữ bằng phím BackSpace khi app báo chữ cũ, kèm extension cho GNOME 50.0–50.3; Gõ Sen
hết nuốt phím mũi tên, Home, End bấm ngay sau một chữ. Dùng lõi Ngó Sen `ngosen-1.8.1-1`. Tải gói ở
[release ibus-ngosen-1.1.4-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.1.4-1).

### Thay đổi

- Dùng lõi Ngó Sen `ngosen-1.8.1-1`: Gõ Sen hết nuốt hoặc đảo thứ tự phím mũi tên, Home, End bấm ngay sau một chữ
  (ngosen/ngosen#591), cùng các sửa của lõi cho Firefox và Chrome trên GNOME; cửa sổ cài đặt dùng font của hệ thống
  thay cho Xanh Mono; tuỳ chọn "Không phải đầu từ" đổi tên thành "Trong từ" như bản fcitx5 (#67).

### Sửa

- Gõ Sen trên GNOME: Firefox và các app báo được chữ quanh con trỏ nay gõ thẳng chính xác hơn, vì Ngó Sen xoá được bằng phím BackSpace khi bản chữ app báo đã cũ. GNOME 50.0–50.3 (như Ubuntu 26.04) làm mất phím này nên gói kèm một extension sửa lỗi, và Ngó Sen tự bật extension một lần sau khi đăng nhập lại; chưa chạy thì chữ gạch chân. Gói này nay không cài chung được với `fcitx5-ngosen` vì cả hai cài cùng extension (#64).

### Tài liệu

- Cài và gỡ nay bằng trình quản lý gói, từ release của repo này. `install.sh` của `ngosen/ngosen` không còn tuỳ chọn `--ibus`.
- Kho APT, pacman, zypper của Ngó Sen phát lại gói này từ lõi `ngosen-1.8.2-1` (ngosen/ngosen#598); README chỉ cách thêm kho để `apt upgrade`, `pacman -Syu`, `zypper up` tự lên version mới (#65).

## [1.1.3-1] — 01/11/2026

Gõ Sen chạy bằng lõi Ngó Sen và gõ thẳng cả ở app X11, kitty trên X11 gõ được tiếng Việt, menu nguồn nhập đóng
đều đặn sau mỗi lần bấm. Dùng lõi Ngó Sen `ngosen-1.7.5-1`. Tải gói ở
[release ibus-ngosen-1.1.3-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.1.3-1).

### Thay đổi

- "Gõ Sen ở app cho phép" giờ chạy bằng lõi Ngó Sen như bản fcitx5: mỗi chữ tự chọn gõ thẳng hay gạch chân,
  chữ đầu tiên trong ô còn trống của app chưa báo chữ trong ô vẫn gạch chân; lõi `ngosen-1.7.2-1` (#41).
- "Gõ Sen ở app cho phép" giờ gõ thẳng cả ở app X11 (GTK, Qt, Firefox, LibreOffice, terminal của GNOME, KDE,
  Xfce) và vẫn tự viết hoa đầu dòng ở đó, thay vì gạch chân mọi chữ; bấm chuột giữa chữ không xoá chữ khác.
  Chrome, app Electron, xterm, Alacritty và kitty vẫn gạch chân. Bấm chuột trong Alacritty và app XIM không còn làm mất chữ đang gạch chân (#44).
- Báo lỗi, báo lỗi cài đặt và đề xuất tính năng qua form có sẵn như kho fcitx5; nút "Báo lỗi" trong cửa sổ cài
  đặt mở trang chọn form (#45).

### Sửa

- kitty trên X11 gõ được tiếng Việt, không còn ra chữ thô như `vieejt`: gói đặt `GLFW_IM_MODULE=ibus` cho phiên
  đăng nhập (đã thử GNOME, Cinnamon và Xfce), có hiệu lực sau khi đăng nhập lại (#47).
- Gõ Sen trên GNOME: gõ hai phím dấu sát nhau (như w và f trong "nguowfi") không còn làm mất lần thêm dấu
  đầu và ra "ngời"; Ngó Sen chờ app hiện xong lần sửa trước, tối đa 20 ms (#56).
- Gõ Sen trên GNOME: chữ đầu tiên trong ô còn trống của app GTK, Firefox và LibreOffice không còn bị gạch chân
  mà gõ thẳng vào ô như các chữ sau (#56).
- Menu nguồn nhập trên GNOME: các tuỳ chọn bật/tắt là dòng có ✔ hoặc ✖ như menu khay của bản fcitx5, bấm vào là
  đổi và menu đóng lại lần nào cũng như nhau, thay vì công tắc lúc giữ menu lúc đóng (#57).

## [1.1.2-1] — 30/10/2026

Sửa màn hình giật khi đổi cửa sổ hay bấm phím Windows trên GNOME X11. Dùng lõi Ngó Sen `ngosen-1.7.0-1`. Tải
gói ở [release ibus-ngosen-1.1.2-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.1.2-1).

### Sửa

- Màn hình không còn giật 1–2 giây mỗi lần bấm phím Windows hay chuyển tab khi đang bật Ngó Sen: đổi ô
  không còn gửi lại menu nguồn nhập cho GNOME Shell khi menu không đổi (#28, #39).

## [1.1.1-1] — 29/10/2026

Sửa chữ lặp ở ô địa chỉ Chrome khi bật Gõ Sen, thêm mục "Lưu nhật ký gõ" để gửi kèm báo lỗi. Dùng lõi Ngó Sen
`ngosen-1.7.0-1`. Tải gói ở
[release ibus-ngosen-1.1.1-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.1.1-1).

### Thêm

- Mục "Lưu nhật ký gõ" trong menu nguồn nhập: lưu những gì vừa gõ vào `~/.local/state/ngosen/` để gửi kèm
  báo lỗi, chỉ tài khoản của mình đọc được; thông báo cho biết file nằm ở đâu (#35).

### Sửa

- Bật "Gõ Sen ở app cho phép", ô địa chỉ Chrome không còn ra chữ lặp như `vềề`: ô địa chỉ web gõ gạch chân
  (#35).

## [1.1.0-1] — 29/10/2026

Biểu tượng mới, Super+Space chạy đúng trên GNOME 46, Backspace mở lại chữ vừa gõ để sửa dấu; có gói
COPR và openSUSE. Dùng lõi Ngó Sen `ngosen-1.7.0-1`. Tải gói ở
[release ibus-ngosen-1.1.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.1.0-1).

### Thêm

- Bấm Backspace ngay sau chữ vừa gõ thì chữ đó mở lại dưới gạch chân để sửa: `việt`, Backspace, `s` ra
  `viết`. Cần app báo chữ quanh con trỏ (ngosen/ngosen#344).
- Cuối trang Gõ chữ có nhóm "Có ở bản fcitx5": những gì chỉ bản fcitx5 có, và dòng "Chuyển sang bản
  fcitx5" mở hộp thoại có lệnh cài cùng nút "Chép lệnh". Cửa sổ không tự chạy lệnh (#25).
- Fedora: mỗi version phát hành được dựng trên kho COPR `nguyenphi/ngosen`, cài bằng
  `sudo dnf copr enable nguyenphi/ngosen` rồi `sudo dnf install ibus-ngosen`, và `dnf upgrade` tự lên version mới (#26).
- Có package cho openSUSE Tumbleweed (x86_64), cài từ repo zypper chung với bản fcitx5 (#27).

### Thay đổi

- Tuỳ chọn "Gõ Sen ở app cho phép" nay ghi "(thử nghiệm)" trong menu và cửa sổ cài đặt, vì chữ có thể sai ở vài
  app; tuỳ chọn vẫn mặc định tắt (#31).
- Biểu tượng mới: chữ V ngó sen có gạch chân, dễ phân biệt với bản fcitx5 trong menu nguồn nhập và
  lưới ứng dụng (#29).

### Sửa

- Super+Space trên GNOME 46 chuyển được sang nguồn nhập khác, không còn gõ ra dấu cách (#30).

## [1.0.0-1] — 27/10/2026

Bản đầu tiên của Ngó Sen cho GNOME, dùng lõi Ngó Sen `ngosen-1.6.1-1`. Tải gói ở
[release ibus-ngosen-1.0.0-1](https://github.com/ngosen/ibus-ngosen/releases/tag/ibus-ngosen-1.0.0-1).

### Thêm

- Bộ gõ IBus "Tiếng Việt (Ngó Sen)": gõ gạch chân, chữ được chốt khi gõ cách, dấu câu, Enter, nhấp Ctrl hay
  bấm chuột ra chỗ khác; ô mật khẩu nhận đúng phím đã gõ, và chữ gõ trong ô riêng tư không bị ghi vào
  log (#2).
- Cài đặt trong `~/.config/ngosen/`: kiểu gõ, bảng mã, gõ tắt, bảng phím riêng, từ điển riêng. Lần chạy
  đầu chép cài đặt từ Ngó Sen cho fcitx5 nếu có; sửa file thì có hiệu lực từ chữ gõ tiếp theo, chữ đang
  gõ không mất (#3).
- Cửa sổ cài đặt, mở từ Cài đặt › Bàn phím › "Tiếng Việt (Ngó Sen)" hoặc từ danh sách app: kiểu gõ, cách
  bỏ dấu, gõ tắt, ô gõ thử; lưu ngay khi đổi, có nút Hoàn tác (#5).
- Gói cài cho Debian 13, Ubuntu 24.04 trở lên, Fedora 43 và 44, Arch Linux (cả máy ARM trừ Arch), và mã
  nguồn kèm sẵn lõi Ngó Sen. Gói Debian tự kéo theo mô-đun IBus cho app GTK, kể cả trên MX Linux vốn không
  cài gói khuyên dùng (#6, #8).
- Menu nhanh trong menu nguồn nhập của GNOME (thanh trên cùng), giống menu khay của bản fcitx5: đổi Telex/VNI,
  bảng mã, bật tắt kiểm tra chính tả, gõ tắt, tự viết hoa, tự khôi phục từ gõ sai, từ điển tuỳ chỉnh, và mở cửa
  sổ cài đặt (#9).
- Tuỳ chọn "Gõ Sen ở app cho phép" (mặc định tắt): chữ hiện thẳng vào ô, không gạch chân, khi app trên GNOME
  Wayland báo được chữ quanh con trỏ (app GTK, Qt, Firefox, Chrome, LibreOffice). Terminal, game và app chạy
  qua X11 hoặc XWayland (kể cả trên Cinnamon, Xfce) vẫn gạch chân (#10, #19).
- Trang "Từ điển" trong cửa sổ cài đặt: thêm, tìm và xoá từ trong từ điển riêng, lưu ngay, có Hoàn tác; sửa
  từ điển thì bộ gõ dùng ngay từ chữ tiếp theo (#11).
