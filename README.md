# Debate Timer (KPU HMTC 2027)

Floating, **always-on-top** debate timer yang ringan dan dirancang khusus untuk moderator debat serta **OBS Studio** (*Window Capture* / *Browser Source*).  
Tersedia untuk **Windows**, **Linux (Ubuntu/GNOME)**, dan **Web/OBS Browser Source**.

## Fitur Utama
- **Always on Top** — tetap mengambang di atas slide presentasi atau aplikasi lain.
- **Semi-transparan & Bisa Digeser / Di-resize** — seret badan jendela untuk memindahkan, seret sudut/tepi untuk mengubah ukuran.
- **Mode Bersih Saat Berjalan** — ketika klik **Start**, seluruh menu preset & tombol bawah otomatis tersembunyi, menyisakan angka countdown besar + tombol kecil **⏸**.
- **Mode Mini (Pill)** — klik tombol **`—`** untuk memperkecil timer menjadi pil mini yang tetap terlihat di layar.
- **Overtime Minus (`-00:01`, `-00:02`, ...)** — saat waktu habis (`00:00`), timer terus berjalan ke angka minus berwarna **merah**.
- **Peringatan Warna & Audio**:
  - Sisa ≤ 30 detik: angka berubah **kuning**.
  - Hitung mundur 3 detik terakhir (`3, 2, 1`): suara *beep* ("tut tut tut").
  - Waktu habis (`00:00`): nada alarm berulang selama **~3 detik**, lalu diam sementara timer tetap menghitung *overtime*.
- **Preset & Custom Waktu** — default preset `5m`, `10m`, `15m`, `30m`, `40m`, plus input menit & detik bebas.
- **Shortcut Keyboard**:
  - `Spasi` → Start / Pause
  - `R` → Reset
  - **Klik Kanan** → Menu cepat (*Always on Top*, *Mode Mini/Penuh*, *Reset*, *Tutup*)

---

## Cara Pakai

### 1. Windows (10 / 11) — Tanpa Install Library Tambahan
Pastikan **Python 3** sudah terinstall (centang *"Add Python to PATH"* saat instalasi).
- Cukup double-click **`run_windows.bat`**.
- Atau lewat terminal/CMD:
  ```bat
  python windows\debate_timer.py
  ```
- *(Opsional)* Ingin dibagikan sebagai file `.exe` tunggal ke teman yang tidak punya Python? Double-click **`build_windows_exe.bat`**, hasilnya ada di `dist\DebateTimer.exe`.

### 2. Linux (Ubuntu / GNOME)
```bash
./run_linux.sh
```
Untuk menambahkan shortcut ke menu aplikasi:
```bash
./install_linux_desktop.sh
```
*(Catatan: versi Linux memakai `GDK_BACKEND=x11` agar `Always on Top` bekerja penuh di sesi Wayland.)*

### 3. Web / OBS Browser Source (Semua OS)
Buka `web/index.html` langsung di browser, atau tambahkan di **OBS Studio → Sources → Browser**:
- Centang **Local file** → pilih `web/index.html`.
- Tambahkan parameter `?transparent=1` untuk background transparan penuh (contoh: `file:///.../web/index.html?transparent=1&title=Debat`).

---

## Menggunakan di OBS Studio (Window Capture)
1. Buka aplikasi **Debate Timer**.
2. Di OBS Studio, tambahkan source **Window Capture**.
3. Pilih jendela **`KPU HMTC 2027`**.
4. Posisikan di sudut scene proyektor sesuai kebutuhan.

---

## Kustomisasi Judul & Preset
Ubah konstanta di bagian atas file `windows/debate_timer.py` atau `linux/debate_timer.py`:
```python
APP_TITLE = "KPU HMTC 2027"
PRESET_MINUTES = (5, 10, 15, 30, 40)
DEFAULT_MINUTES = 5
```

---

## Lisensi
[MIT License](LICENSE)
