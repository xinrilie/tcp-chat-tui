# tcp-chat-tui

Chat multi-user lewat TCP dengan client berbasis terminal (Textual). Satu server menangani banyak client sekaligus memakai `select` di Windows dan `epoll` di Linux.

![TUI](docs/screenshot.svg)

## Fitur

- Login username, daftar user online
- Pesan publik, room, dan DM
- File transfer antar user lewat server (maks 50 MB)
- Timestamp lokal pada setiap pesan
- Panel daftar user dan daftar room di sidebar
- Reconnect otomatis saat koneksi putus
- Framing 4 byte big-endian, socket non-blocking

## Kebutuhan

- Python 3.10+
- Windows, Linux, atau macOS
- Untuk Linux, `epoll` dipakai otomatis

## Instalasi

```bash
git clone https://github.com/xinrilie/tcp-chat-tui.git
cd tcp-chat-tui
pip install -r requirements.txt
```

## Menjalankan

Server (default `0.0.0.0:8888`, bisa diakses dari LAN):

```bash
python server/main.py
python server/main.py --host 0.0.0.0 --port 8888
```

Client (default `127.0.0.1:8888`):

```bash
python client/main.py
python client/main.py --host 192.168.1.10 --port 8888
```

Buka server di satu terminal, lalu satu client di terminal lain untuk setiap user.

### Dari komputer lain

1. Cari IP server: `ipconfig` (Windows) atau `ip a` (Linux).
2. Pastikan kedua komputer di jaringan yang sama.
3. Izinkan port 8888 di firewall server bila diminta.
4. Jalankan client dengan `--host <IP server>`.

## Command

Ketik langsung di kolom input.

| Command | Fungsi |
|---|---|
| `/help` | Daftar command |
| `/users` | Daftar user online |
| `/rooms` | Daftar room |
| `/join #room` | Masuk room |
| `/leave` | Keluar dari room aktif |
| `/create #room` | Buat room baru lalu masuk |
| `/msg @user pesan` | Kirim DM |
| `/me aksi` | Action message di room aktif |
| `/file @user path` | Kirim file |

Setelah login, client otomatis masuk room `general`. Teks biasa dikirim ke room aktif; setelah `/leave`, teks biasa dikirim ke semua client.

## File transfer

```bash
/file @bob D:\laporan.pdf
```

- File dikirim lewat server, bukan peer-to-peer. Server tidak menyimpan file.
- Maksimum 50 MB per file, dikirim per 8 KB.
- Penerima mendapat dialog Save/Reject sebelum file disimpan.
- Lokasi simpan default: `~/Downloads/Chatapp` (`C:\Users\<nama>\Downloads\Chatapp`).
- Ganti lokasi dengan environment variable:

```bash
# Windows PowerShell
$env:CHAT_DOWNLOAD_DIR = "D:\ChatApp\Downloads"
python client/main.py

# permanen
setx CHAT_DOWNLOAD_DIR "D:\ChatApp\Downloads"
```

File ditulis sebagai `.part` dan baru diganti ke nama asli setelah transfer selesai. Tunggu pesan `[Saved ...]` sebelum membuka file.

## Struktur

```
chat_system/
├── client/main.py            # TUI Textual, koneksi, file transfer
├── server/
│   ├── main.py               # accept, routing, room, relay file
│   ├── core/multiplexer.py   # select / epoll
│   └── models/client.py      # state per koneksi
├── shared/
│   ├── config.py             # port, batas ukuran, path
│   └── protocol.py           # Message, FrameDecoder, factory
├── tests/
└── requirements.txt
```

## Kaitan dengan materi

| Materi | Topik | Implementasi |
|---|---|---|
| 3 | Socket TCP | `server/main.py`, `client/main.py` |
| 4 | Operasi file | `/file`, simpan ke `Downloads/Chatapp` |
| 5 | Class dan objek | `ChatServer`, `Client`, `FrameDecoder` |
| 6 | Multi-client | banyak client dalam satu proses |
| 7 | `select` / `epoll` | `server/core/multiplexer.py` |

UDP, ICMP, HTTP, FTP, dan IPC tidak termasuk dalam project ini.

## Batasan yang diketahui

- Username, nama room, dan isi pesan belum dibatasi panjangnya.
- Percakapan tidak disimpan ke file; history hilang saat client ditutup.
- Transfer yang sedang berjalan tidak dibatalkan saat reconnect.
- `/me` tidak memeriksa keanggotaan room.
- Timeout client 90 detik; koneksi mati baru terdeteksi saat itu.
- Nama room yang mengandung koma akan terpotong di panel room.
