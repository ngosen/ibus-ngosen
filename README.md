<div align="center">

<img src="https://raw.githubusercontent.com/ngosen/ngosen/main/data/icons/hicolor/scalable/apps/io.github.ngosen.NgoSen.Settings.svg" alt="Logo Ngó Sen" width="128">

# Ngó Sen bản IBus

**Bộ gõ tiếng Việt chạy trên IBus, không cần cài fcitx5.**

[![Release](https://img.shields.io/github/v/release/ngosen/ibus-ngosen?label=version&color=1f6e5c)](https://github.com/ngosen/ibus-ngosen/releases/latest)
[![License](https://img.shields.io/badge/license-GPL--3.0--or--later-1f6e5c)](LICENSE)
[![IBus · GNOME · KDE Plasma · Cinnamon · Xfce](https://img.shields.io/badge/IBus%20%C2%B7%20GNOME%20%C2%B7%20KDE%20Plasma%20%C2%B7%20Cinnamon%20%C2%B7%20Xfce-c9a96e)](#cai-dat)
[![Stars](https://img.shields.io/github/stars/ngosen/ibus-ngosen?style=flat&label=stars&color=c9a96e)](#luot-sao)

[Cài đặt](#cai-dat) · [Tính năng](#tinh-nang) · [Khắc phục sự cố](#khac-phuc-su-co) · [Windows](https://github.com/ngosen/wingosen) · [CHANGELOG](CHANGELOG.md) · [Báo lỗi](https://github.com/ngosen/ibus-ngosen/issues)

</div>

---

Ngó Sen bản IBus chạy trực tiếp trên IBus có sẵn của GNOME (cùng Cinnamon, Xfce, KDE Plasma khi dùng IBus), không cần cài fcitx5. Bản này dùng chung lõi gõ với [bản fcitx5](https://github.com/ngosen/ngosen) nên tính năng gần như tương đương — trên các distro dùng GNOME mặc định (Ubuntu, Fedora Workstation), đây là lựa chọn gọn nhẹ nhất. Tính năng mới sẽ cập nhật chậm hơn bản fcitx5 một chút. Riêng trên GNOME, cài xong là gõ được ngay.

> Dùng Windows? Xem bản dành cho Windows tại [wingosen](https://github.com/ngosen/wingosen).

Cửa sổ cài đặt theo giao diện sáng/tối của máy, lưu thay đổi ngay và có nút Hoàn tác.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/screenshots/settings-dark.png">
    <img alt="Cửa sổ cài đặt Ngó Sen trên GNOME, trang Gõ chữ" src="docs/screenshots/settings-light.png" width="720">
  </picture>
</p>

## Mục lục

- [✨ Tính năng nổi bật](#tinh-nang)
- [📦 Cài đặt](#cai-dat)
- [🛠️ Thiết lập sau khi cài đặt](#thiet-lap)
- [🔄 Chuyển qua lại với bản fcitx5](#chuyen-ban)
- [🔍 Khắc phục sự cố thường gặp](#khac-phuc-su-co)
- [🗑️ Gỡ cài đặt](#go-cai-dat)
- [🏗️ Dựng từ mã nguồn](#dung-tu-ma-nguon)
- [🏛️ Nguồn gốc & ghi công](#nguon-goc)
- [English](#english)
- [⭐ Lượt sao](#luot-sao)

<a id="tinh-nang"></a>

## ✨ Tính năng nổi bật

- **Gõ thẳng không gạch chân (Gõ Sen):** bật mặc định ở mọi app như bản fcitx5, chữ vào thẳng ô gõ.
- **Menu chế độ riêng cho từng app:** bấm `` ` `` để mở menu cạnh con trỏ, chọn **Gõ Sen (1)**, **Gạch chân (q)** hoặc **Tắt (e)** riêng cho app đang dùng; Ngó Sen sẽ tự nhớ lựa chọn đó. Gặp app gõ sai thì chuyển app sang Gạch chân và báo lỗi giúp nhé. Menu còn bật được **Teencode (t)**, **Vim mode (v)** và **Ký hiệu LaTeX (l)** cho từng app; ba mục này ẩn sẵn khi mới cài, muốn hiện thì bật ở **Nâng cao › Chế độ và menu `` ` ``**. Chế độ mặc định đổi được sang Gạch chân trong cài đặt.
- **Phím chuyển Anh/Việt riêng (`Ctrl + Shift`):** nhấn để đổi Anh/Việt như UniKey (biểu tượng hiện chữ `V` hoặc `E`). Mặc định đổi mọi app cùng lúc (trừ app đã Tắt trong menu `` ` ``); có thể chỉnh sang "Từng app", đổi thành `Shift + Alt`, hoặc tắt đi. Muốn đổi cả khi chưa bấm vào ô nhập (như `Alt + Z` của UniKey), gán lệnh `ibus-ngosen-toggle` vào phím tắt tự chọn của desktop. `Super + Space` vẫn đổi nguồn nhập như bình thường của GNOME.
- **Cứu chữ:** quên bật tiếng Việt mà gõ `vieetj`? Chuyển sang tiếng Việt, Cứu chữ sẽ sửa thành `việt`; nhấn `Tab` hoặc `Esc` để lấy lại chữ gốc.
- **Cứu dấu:** ở chế độ Gõ Sen, bấm chuột ngay sau một từ rồi gõ phím dấu thanh để thêm, đổi hoặc bỏ dấu. Trên app X11, có thể bôi đen chữ rồi gõ phím dấu.
- **Vim mode riêng cho từng app:** bật/tắt nhanh trong menu `` ` `` (tiện cho nvim và các app dùng phím Vim).
- **Tắt tiếng Việt cho một chương trình trong terminal:** trong `nvim`, gõ vài phím rồi bấm `` ` `` và chọn **Tắt tiếng Việt trong nvim (p)**. Từ đó `nvim` nhận phím đúng như bạn gõ, còn dấu nhắc lệnh và chương trình khác trong cùng cửa sổ vẫn gõ tiếng Việt. Muốn bật lại, ở `nvim` bấm phím chuyển Anh/Việt rồi chọn **Gõ lại tiếng Việt trong nvim**. Ngó Sen không nhận ra chương trình chạy qua SSH.
- **Cài đặt gõ cho từng app:** trong trang **Theo từng app**, bạn chọn riêng chế độ gõ, kiểu gõ, bảng mã, Teencode, Vim mode và ký hiệu LaTeX cho mỗi app. Menu **V** trên thanh trên cùng ghi rõ khi app đang dùng có kiểu gõ hoặc bảng mã riêng, và có mục **Chỉnh riêng cho app này…** để mở thẳng phần của app đó.
- **Lệnh và đường dẫn:** từ bắt đầu bằng `/` được giữ nguyên (`/cost`, `cd /usr/share`).
- **Chuyển mã:** bôi đen chữ bảng mã cũ (TCVN3, VNI…) rồi bấm phím tắt để đổi sang Unicode hoặc bảng mã khác ngay tại chỗ (có thể đổi hoa/thường và bỏ dấu). Cấu hình và ô dán chuyển trực tiếp nằm ở trang **Chuyển mã**. Hoạt động trong app GTK và Firefox; LibreOffice thì chỉ trên X11.
- **Gõ tắt, từ điển & bảng phím riêng:** hỗ trợ gõ tắt ký hiệu (`>=` → `≥`) hoặc trộn chữ (`g.h` → `GitHub`). Mỗi từ gõ tắt có mục **Dùng khi** để chọn bung khi **Gõ tiếng Việt**, **Gõ tiếng Anh** hay **Cả hai**. Trang **Gõ nhanh** nhập/xuất được tệp của UniKey, EVKey và ibus-bamboo. Chỉnh `ngosen.conf`, bảng gõ tắt hay bảng phím đều có hiệu lực ngay ở chữ tiếp theo.
- **Trang "Kiểm tra máy":** kiểm tra IBus, nguồn nhập và biến môi trường; có nút sửa nhanh một số lỗi và chép kết quả để gửi kèm báo lỗi.
- **Sao lưu và khôi phục:** dùng chung dữ liệu sao lưu (thiết lập, gõ tắt, từ điển, tuỳ chọn kèm chữ đã học) với bản fcitx5.
- **Nhật ký gõ:** nếu gõ sai, chọn **Lưu nhật ký gõ** trong menu nguồn nhập để lưu vào `~/.local/state/ngosen/` (chỉ tài khoản của bạn đọc được) rồi gửi kèm báo lỗi.
- **Gõ thừa phím & nhận diện tiếng Anh:** gõ thừa phím vẫn giữ dấu (`dduowjcd` → `đượcd`, bấm Space bỏ phím thừa thành `được`; `côngty` → `công ty`; `nhưg` → `nhưng`); Backspace ngay sau đó khôi phục chữ gốc. Từ tiếng Anh như `rose`, `case` giữ nguyên.

Hai điểm nhỏ chỉ bản fcitx5 có: Cứu dấu trên chữ bôi đen ở mọi app (bản IBus chỉ hỗ trợ app X11) và Chuyển mã trong LibreOffice trên GNOME Wayland. Nếu cần hai tính năng này, hãy dùng [bản fcitx5](https://github.com/ngosen/ngosen).

Chi tiết từng version ở [CHANGELOG.md](CHANGELOG.md).

<a id="cai-dat"></a>
<a id="cài"></a>

## 📦 Cài đặt

Cách nhanh nhất là chạy lệnh cài tự động (không cần `sudo`, lệnh tự hỏi mật khẩu khi cần):

```bash
curl -fsSL https://raw.githubusercontent.com/ngosen/ngosen/main/install.sh | bash -s -- --ibus
```

Lệnh nhận ra distro và cài package của bản này. Trước khi đổi gì, lệnh liệt kê những việc sẽ làm và chờ bạn đồng ý.
Ngoài việc cài package:

- Trên Debian, Ubuntu, Linux Mint, lệnh thêm kho APT của Ngó Sen để `apt upgrade` tự lên version mới (bỏ qua bằng
  `--no-repo`). Distro khác muốn tự cập nhật thì thêm kho như ở [Cài qua kho phần mềm](#cai-qua-kho).
- Trên GNOME, lệnh thêm "Tiếng Việt (Ngó Sen)" vào nguồn nhập của tài khoản đang chạy lệnh. Trên Xfce, Cinnamon,
  MATE dùng X11 ở máy có `im-config` (Debian, Ubuntu, Linux Mint), lệnh đặt IBus và Ngó Sen làm bộ gõ. Desktop khác,
  như KDE Plasma, thì làm [bước thiết lập](#thiet-lap) sau khi cài.
- Nếu máy đang có bản fcitx5, trên Debian, Ubuntu và Fedora lệnh thay nó bằng bản này; trên Arch và openSUSE, gỡ
  `fcitx5-ngosen` trước rồi mới chạy lệnh.

Cài xong, đăng xuất rồi đăng nhập lại.

### Cài bằng tay

Tải package đúng distro và kiến trúc từ [release mới nhất](https://github.com/ngosen/ibus-ngosen/releases/latest), rồi cài bằng trình quản lý gói, trong thư mục vừa tải về:

```bash
sudo apt install ./ibus-ngosen_*.deb         # Debian, Kali, Ubuntu, Linux Mint
sudo dnf install ./ibus-ngosen-*.rpm         # Fedora
sudo pacman -U ./ibus-ngosen-*.pkg.tar.zst   # Arch, CachyOS
sudo zypper install ./ibus-ngosen-*.rpm      # openSUSE Tumbleweed
```

Có package cho Debian 13, Kali, Ubuntu 24.04 trở lên, Fedora 43, 44 và 45, Arch, CachyOS và openSUSE Tumbleweed. Linux Mint 22 dùng package của Ubuntu 24.04. Có package ARM 64-bit cho Debian, Ubuntu và Fedora; Arch và openSUSE chỉ có x86_64. Không có package cho Debian 12 và Ubuntu 22.04.

Hai bản không chạy cùng lúc trong một tài khoản; nếu đang dùng [bản fcitx5](https://github.com/ngosen/ngosen), xem [Chuyển qua lại với bản fcitx5](#chuyen-ban).

<a id="cai-qua-kho"></a>

### Cài qua kho phần mềm

Trên Fedora, có thể cài từ kho COPR để `dnf upgrade` tự lên version mới:

```bash
sudo dnf copr enable nguyenphi/ngosen
sudo dnf install ibus-ngosen
```

Trên Debian, Ubuntu, Arch và openSUSE, có thể cài từ kho APT, pacman, zypper của Ngó Sen để `apt upgrade`, `pacman -Syu`, `zypper up` tự lên version mới: thêm kho theo [hướng dẫn của bản fcitx5](https://github.com/ngosen/ngosen#cập-nhật-bằng-trình-quản-lý-gói), rồi cài `ibus-ngosen` thay cho `fcitx5-ngosen`.

Trên Arch và các distro dựa trên Arch, còn có thể cài từ AUR: `ibus-ngosen-bin` tải gói dựng sẵn, `ibus-ngosen` tự build trên máy, `ibus-ngosen-git` build mã mới nhất trên nhánh `next`, có thể còn lỗi (cập nhật bằng `yay -Syu --devel`):

```bash
yay -S ibus-ngosen-bin
```

Trên NixOS, thêm flake của kho này vào cấu hình:

```nix
# flake.nix
inputs.ibus-ngosen.url = "github:ngosen/ibus-ngosen";

# configuration.nix, nhận inputs qua specialArgs
i18n.inputMethod = {
  enable = true;
  type = "ibus";
  ibus.engines = [ inputs.ibus-ngosen.packages.${pkgs.stdenv.hostPlatform.system}.default ];
};
```

Để máy tải bản build sẵn thay vì tự build mỗi lần cập nhật, thêm vào `configuration.nix`:

```nix
nix.settings = {
  substituters = [ "https://ngosen.cachix.org" ];
  trusted-public-keys = [ "ngosen.cachix.org-1:Jw9PFe+fgcd9L3cXu4CiaN1Vk0ifrrApj+1pXcl/AzU=" ];
};
```

Chạy `sudo nixos-rebuild switch` một lần với phần này trước, rồi mới thêm hoặc cập nhật Ngó Sen. Đừng đặt `inputs.ibus-ngosen.inputs.nixpkgs.follows`, vì khi đó máy vẫn phải tự build. Bản fcitx5 dùng chung kho này.

<a id="thiet-lap"></a>

## 🛠️ Thiết lập sau khi cài đặt

### Trên GNOME

1. Đăng xuất rồi đăng nhập lại, để IBus thấy bộ gõ vừa cài.
2. Mở **Settings** → **Keyboard** → **Input Sources** (hoặc **Cài đặt** › **Bàn phím** › **Nguồn nhập**), thêm "Tiếng Việt (Ngó Sen)". Cài bằng lệnh cài thì nguồn nhập này đã được thêm.

Lần đầu gõ bằng Ngó Sen, nó tự bỏ nguồn nhập "Tiếng Anh (Mỹ)" vì `Ctrl + Shift` đã chuyển sang tiếng Anh, nên chỉ còn một nguồn nhập. Việc này chỉ làm một lần: thêm lại "Tiếng Anh (Mỹ)" thì nó được giữ, và bàn phím của ngôn ngữ khác không bị đụng tới. Nếu lúc đó phím `Ctrl + Shift` đang tắt thì Ngó Sen không bỏ nguồn nào, kể cả khi bật phím lại sau này. Mục "Kiểm tra" trong cửa sổ cài đặt có nút "Chỉ dùng Ngó Sen" để bỏ nó sau. Ngó Sen luôn gõ trên bàn phím kiểu Mỹ, kể cả khi đang ở tiếng Anh bằng `Ctrl + Shift`.

### Trên desktop khác GNOME (Cinnamon, Xfce, KDE Plasma)

1. Chạy `im-config -n ibus` nếu máy có `im-config`. Trên KDE Plasma Wayland, vào **Thiết lập hệ thống** › **Bàn phím** › **Bàn phím ảo**, chọn "IBus Wayland".
2. Mở IBus Preferences bằng lệnh `ibus-setup`, thêm "Tiếng Việt (Ngó Sen)", hoặc bấm "Thêm Ngó Sen" ở mục "Kiểm tra máy" trong cửa sổ cài đặt. Cinnamon giữ phím Super cho menu nên `Super + Space` không tới được IBus; đặt phím chuyển khác như `Ctrl + Space` ở tab General.
3. Đăng xuất rồi đăng nhập lại.

Mở cửa sổ cài đặt bằng cách tìm "Ngó Sen" trong danh sách app, hoặc trên GNOME từ **Cài đặt** › **Bàn phím** › **"Tiếng Việt (Ngó Sen)"**. Đổi gì lưu ngay; nút Hoàn tác trên thông báo ở đáy đưa cài đặt về như trước lần đổi đó.

<a id="chuyen-ban"></a>
<a id="chuyển-qua-lại-với-bản-fcitx5"></a>

## 🔄 Chuyển qua lại với bản fcitx5

- **Từ bản fcitx5 sang bản này:** gỡ bản fcitx5 bằng `install.sh --uninstall` như hướng dẫn của nó, rồi cài bản này. Nếu đã gỡ bằng trình quản lý gói, lệnh cài fcitx5 có thể còn để lại biến môi trường hay mục tự chạy làm app vẫn đi qua fcitx5: mở tab "Kiểm tra" trong cửa sổ cài đặt, bấm "Xoá" ở bước "Tài khoản này còn cài đặt của bản fcitx5" rồi đăng xuất và đăng nhập lại. Nút chỉ xoá những tệp còn y nguyên như lệnh cài đã ghi; tệp đã sửa tay thì bước kế bên chỉ ra đường dẫn để tự sửa.
- **Từ bản này sang bản fcitx5:** trong cửa sổ cài đặt, mục "Có ở bản fcitx5" ở trang Giới thiệu có lệnh cài để chép. Trên Debian, Ubuntu và Fedora lệnh tự thay bản này; trên openSUSE và Arch, chép lệnh, gỡ `ibus-ngosen` (hoặc `ibus-ngosen-bin` nếu cài gói đó từ AUR) rồi mới chạy.
- **Đồng bộ cài đặt:** cài đặt chỉ được chép một lần, lúc bản này chạy lần đầu trên máy đã có bản fcitx5 (kiểu gõ, gõ tắt, bảng phím riêng và từ điển riêng được chép sang, từ điển vào `~/.local/share/ngosen/`; file của fcitx5 giữ nguyên). Sau đó hai bản không đồng bộ với nhau; muốn mang thay đổi sang bản kia thì sao lưu ở bản này rồi khôi phục ở bản kia. Trước khi khôi phục một bản sao lưu của bản này vào bản fcitx5, hãy sao lưu cài đặt của bản fcitx5: bản fcitx5 cũ hơn [ngosen/ngosen#648](https://github.com/ngosen/ngosen/pull/648) xoá các app đã chọn riêng tiếng Việt hay tiếng Anh.

<a id="khac-phuc-su-co"></a>

## 🔍 Khắc phục sự cố thường gặp

### GNOME 50.0–50.3 làm mất phím

GNOME 50.0–50.3 (như Ubuntu 26.04) làm mất phím Ngó Sen gửi tới app, nên gói kèm một extension sửa lỗi này: đăng nhập lại một lần là Ngó Sen tự bật extension, chưa chạy thì chữ vẫn gạch chân.

### Không gõ được tiếng Việt

Mở mục "Kiểm tra máy" trong cửa sổ cài đặt: nó kiểm tra IBus, nguồn nhập và biến môi trường, sửa được vài bước bằng một nút bấm, và chép kết quả để gửi kèm báo lỗi.
Tab Kiểm tra đọc biến bộ gõ (`GTK_IM_MODULE`, `QT_IM_MODULE`, `XMODIFIERS`) từ bộ gõ desktop đã chạy lúc đăng nhập. Trên Xfce, Cinnamon, KDE Plasma và các desktop khác GNOME, tab báo thiếu nếu chưa có trong danh sách IBus và có nút "Thêm Ngó Sen" (sau khi bấm, đăng xuất rồi đăng nhập lại nếu menu chưa có Ngó Sen). Trên KDE Plasma Wayland, khi IBus không chạy, tab chỉ tới Bàn phím ảo.

### Gõ ra chữ sai hoặc lỗi bộ gõ

- **Lưu nhật ký gõ:** chọn "Lưu nhật ký gõ" trong menu nguồn nhập ngay sau khi gõ sai: những gì vừa gõ được lưu vào `~/.local/state/ngosen/`, chỉ tài khoản của bạn đọc được. Đọc lại file rồi gửi kèm báo lỗi.
- **Log của engine:** nằm trong journal (`journalctl -t ibus-engine-ngosen`). Muốn có cả log gỡ lỗi thì chạy ibus-daemon với `NGOSEN_DEBUG=1`; chữ gõ trong ô mật khẩu không bao giờ được ghi.

### Cấu hình và thiết lập

Cài đặt nằm trong `~/.config/ngosen/`, cùng định dạng và tên khoá với `ngosen.conf` của Ngó Sen đầy đủ. Sửa `ngosen.conf`, bảng gõ tắt hay bảng phím thì có hiệu lực từ chữ gõ tiếp theo. Vài cài đặt ít dùng không có trong cửa sổ cài đặt mà chỉ sửa trong `ngosen.conf`: `ModernStyle` (bỏ dấu kiểu mới `oà`, `uý`), `FreeMarking` (gõ dấu ở cuối chữ), `CapitalizeMacro` (gõ tắt chữ hoa), `RawWordAfterSlash` (giữ nguyên chữ bắt đầu bằng `/`), `EnableMacroInOffMode` (gõ tắt cả khi đang gõ tiếng Anh) và `GuessInTerminals` (Đoán dấu và Sửa lỗi trượt phím cả trong terminal), ví dụ `ModernStyle=False`. Muốn về mặc định thì chọn **Đưa về mặc định…** trong menu ở góc trên cửa sổ cài đặt; xoá `ngosen.conf` chỉ đưa các cài đặt về mặc định, gõ tắt và các danh sách khác vẫn giữ.

### Báo lỗi

Báo lỗi tại [Issues](https://github.com/ngosen/ibus-ngosen/issues).

<a id="go-cai-dat"></a>
<a id="gỡ"></a>

## 🗑️ Gỡ cài đặt

Nếu đã cài bằng lệnh cài, gỡ bằng chính lệnh đó; nó gỡ package, bỏ nguồn nhập và kho Ngó Sen mà lệnh cài đã thêm.
Bản fcitx5 mà lệnh cài đã thay không được cài lại.

```bash
curl -fsSL https://raw.githubusercontent.com/ngosen/ngosen/main/install.sh | bash -s -- --uninstall
```

Nếu cài bằng tay, bỏ "Tiếng Việt (Ngó Sen)" khỏi nguồn nhập hoặc khỏi IBus Preferences, rồi gỡ bằng trình quản lý gói:

```bash
sudo apt remove ibus-ngosen      # Debian, Kali, Ubuntu, Linux Mint
sudo dnf remove ibus-ngosen      # Fedora
sudo pacman -R ibus-ngosen       # Arch, CachyOS; gói AUR dựng sẵn là ibus-ngosen-bin
sudo zypper remove ibus-ngosen   # openSUSE Tumbleweed
```

Gỡ xong, đăng xuất rồi đăng nhập lại. Cài đặt trong `~/.config/ngosen/` được giữ lại.

<a id="dung-tu-ma-nguon"></a>
<a id="dựng-từ-mã-nguồn"></a>

## 🏗️ Dựng từ mã nguồn

Cần IBus ≥ 1.5.27 (gói `libibus-1.0-dev` hoặc `ibus-devel`), CMake, trình dịch C++17, Rust ≥ 1.88, Python 3 và `msgfmt` (gói `gettext`). Cửa sổ cài đặt chạy bằng Python với GTK 4 và libadwaita ≥ 1.5 (`python3-gi`, `gir1.2-adw-1` hoặc `libadwaita`).
Test engine chạy một ibus-daemon riêng, cần thêm `ibus`, `dbus-run-session`, Xvfb, libXtst và `python3-gi` có IBus; bỏ test này bằng `-DNGOSEN_IBUS_DAEMON_TESTS=OFF`. Test cửa sổ cài đặt cần `xvfb-run`, thiếu thì được bỏ qua.

```bash
git clone --recurse-submodules https://github.com/ngosen/ibus-ngosen.git
cd ibus-ngosen
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build -j"$(nproc)"
ctest --test-dir build
sudo cmake --install build
```

Sau đó đăng xuất rồi đăng nhập lại, và thêm "Tiếng Việt (Ngó Sen)" vào nguồn nhập như ở [Thiết lập sau khi cài đặt](#thiet-lap) (trên GNOME: Cài đặt › Bàn phím › Nguồn nhập).

<a id="nguon-goc"></a>
<a id="nguồn-gốc"></a>

## 🏛️ Nguồn gốc & ghi công

- Logic gõ là lõi của [Ngó Sen](https://github.com/ngosen/ngosen), gắn vào repo này làm submodule `ngosen`.
- Ngó Sen dựa trên mã của [fcitx5-lotus](https://github.com/LotusInputMethod/fcitx5-lotus) và [VMK](https://github.com/thanhpy2009/VMK). Giấy phép **GPL-3.0-or-later**.

<a id="english"></a>

## English

Ngó Sen for IBus (`ibus-ngosen`) is a Vietnamese input method for IBus, the input method GNOME comes with; it also runs on Cinnamon, Xfce and KDE Plasma set up with IBus, and needs no fcitx5. It shares the typing core of [Ngó Sen for fcitx5](https://github.com/ngosen/ngosen), so both currently have the same features; pick whichever you prefer. On a distro that uses IBus by default, such as those shipping GNOME (Ubuntu, Fedora Workstation), the IBus edition is the simple choice. New features reach the IBus edition a little later. It is licensed under GPL-3.0-or-later. An AI coding agent writes the code, then the maintainer measures and uses it daily.

Key features include:
- Gõ Sen (direct typing without underline) by default, with Preedit or Off configurable per app via the `` ` `` menu.
- Per-application English/Vietnamese switching with `Ctrl + Shift`.
- Cứu chữ (restoring mistyped words) and Cứu dấu (quick tone correction).
- In-place charset conversion (TCVN3, VNI to Unicode).
- Per-app Vim mode, macros, custom keymaps, and typing logs.

To install, run `curl -fsSL https://raw.githubusercontent.com/ngosen/ngosen/main/install.sh | bash -s -- --ibus`. It installs this edition's package, adds the Ngó Sen APT repository on Debian and Ubuntu, and adds the input source on GNOME; `--uninstall` removes what it added. Or download the package for your distribution from the [latest release](https://github.com/ngosen/ibus-ngosen/releases/latest) and install it using your package manager (`apt`, `dnf`, `pacman`, or `zypper`), or install from software repositories (COPR for Fedora, AUR for Arch via `yay -S ibus-ngosen`). Either way, log out and log back in. If the input source was not added for you, add "Tiếng Việt (Ngó Sen)": on GNOME under Settings → Keyboard → Input Sources; on Cinnamon, Xfce and KDE Plasma see [the setup section](#thiet-lap).

The rest of this page is in Vietnamese.

<a id="luot-sao"></a>

## ⭐ Lượt sao

<a href="https://www.star-history.com/#ngosen/ibus-ngosen&amp;Date">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=ngosen/ibus-ngosen&amp;type=Date&amp;theme=dark">
    <img alt="Biểu đồ lượt sao GitHub của bản IBus theo thời gian" src="https://api.star-history.com/svg?repos=ngosen/ibus-ngosen&amp;type=Date" width="600">
  </picture>
</a>
