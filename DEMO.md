# Panduan Demo

Skrip demo untuk presentasi ke dosen. Total sekitar 5 menit.

## Persiapan

```powershell
cd D:\Project\Pemjar\chat_system
pip install -r requirements.txt
```

Buka 3 terminal:

| Terminal | Isi |
|---|---|
| 1 | server |
| 2 | client alice |
| 3 | client bob |

Kalau mau demo beda komputer, catat IP server (`ipconfig`) dan pastikan port 8888 diizinkan firewall.

## Urutan demo

### 1. Arsitektur (20 detik)

Sebutkan:

- Server TCP satu proses, banyak client.
- Multiplexing `select` (Windows) / `epoll` (Linux).
- Client terminal pakai Textual.
- Protokol: JSON dengan prefix 4 byte panjang.

### 2. Jalankan server

```powershell
python server/main.py
```

Tunjuk dua baris log:

```
Using select (cross-platform)
Server started on 0.0.0.0:8888
```

Jelaskan: satu socket listener, semua koneksi ditangani di loop yang sama.

### 3. Dua client login

Terminal 2:

```powershell
python client/main.py
```

Username `alice`. Terminal 3: username `bob`.

Tunjuk sidebar: daftar user bertambah, dan client otomatis masuk `#general`.

### 4. Room

Di alice:

```
/create #tugas
halo dari alice
```

Di bob:

```
/join #tugas
halo juga
```

Tunjuk panel `Rooms:` di kiri, room aktif ditandai `>`.

Sebutkan: join room baru otomatis keluar dari room lama, jadi hanya ada satu room aktif.

### 5. DM

Di alice:

```
/msg @bob ini pesan pribadi
```

Jelaskan: DM hanya sampai ke bob dan muncul di layar pengirim dengan jam. Pesan biasa tanpa `/msg` dikirim ke room aktif.

### 5b. History (opsional, 20 detik)

Tutup client alice, buka lagi dengan username sama, lalu:

```
/history
```

Yang tampil: 20 baris terakhir `#general` dari `~/.chatapp/history/general.txt`. Jelaskan: `open(..., "a")` saat menulis, `readlines()` saat membaca — bagian operasi file materi 4.

### 6. Client putus

Tutup jendela bob (`Alt+F4`).

Yang harus terlihat di alice:

```
[User left: bob]
```

Lalu kirim pesan lagi dari alice. Server tetap jalan, tidak ada error. Ini perbaikan dari bug `dictionary changed size during iteration`.

### 7. Kirim file

Siapkan file kecil, misal `D:\demo.txt`. Di alice:

```
/file @bob D:\demo.txt
```

Di bob muncul dialog:

```
alice wants to send demo.txt (12 bytes). Save it?
```

Klik **Save**, tunggu `[Saved ...]`.

Jelaskan alurnya:

1. `FILE_OFFER` → server teruskan.
2. Penerima setuju → `FILE_ACCEPT`.
3. Pengirim kirim potongan 8 KB (`FILE_CHUNK`, base64).
4. File ditulis sebagai `.part`, lalu di-rename setelah selesai.

Tunjukkan file tersimpan:

```powershell
Get-FileHash C:\Users\HP\Downloads\Chatapp\demo.txt
```

Opsional — penerima keluar di tengah transfer: buka file besar (mis. 40 MB), bob klik Save, lalu bob `/quit` saat `[Receiving ...]` masih jalan. Alice cuma dapat satu baris:

```
[File send aborted: bob is gone]
```

Server otomatis balas `FILE_END ok=false` ke pengirim, jadi tidak ada banjir error.

### 8. Kode inti (30 detik)

Buka dua bagian:

- `shared/protocol.py` bagian `FrameDecoder.feed` — jelaskan kenapa TCP butuh penanda batas pesan.
- `server/core/multiplexer.py` — jelaskan read dan write interest dipisah.

## Pertanyaan yang mungkin muncul

| Pertanyaan | Jawaban |
|---|---|
| Kenapa `select`, bukan thread? | Satu proses, tanpa thread per client, lebih hemat memori. Materi 7. |
| Kenapa 4 byte di depan pesan? | TCP adalah byte stream; 4 byte menyatakan panjang JSON berikutnya. |
| Kenapa non-blocking? | Client lambat tidak boleh memblokir client lain. Sisa data masuk `out_buffer`. |
| Kalau penerima lambat, apa yang terjadi? | Backpressure, bukan putus. Kalau `out_buffer` penerima lewat 256 KB, server berhenti **membaca** pengirim (TCP alami memperlambat). Begitu turun di bawah 64 KB, baca dilanjut. Hard cap 4 MB tetap ada sebagai jaring pengaman terakhir. |
| Kenapa client lambat tidak langsung diputus? | Dulu diputus (bug: file 47 MB gagal di tengah). Sekarang pengirim yang dihentikan, bukan penerima. |
| Kalau penerima quit di tengah transfer? | Server balas `FILE_END ok=false` ke pengirim, loop kirim berhenti, satu baris `[File send aborted: ...]`. Bukan ribuan error. |
| Kenapa base64 untuk file? | JSON hanya teks; base64 mengubah byte menjadi ASCII. |
| Berapa batas client? | `select` dibatasi FD_SETSIZE (512). Kode memakai `min(MAX_CLIENTS, SELECT_MAX_CLIENTS)`. Di Linux `epoll` tidak kena batas itu. |
| Apa yang terjadi kalau client putus? | `_disconnect_client` melepas socket, menghapus dari room, dan mengirim `USER_LEFT`. Iterasi memakai salinan list supaya aman. |
| Ada autentikasi atau enkripsi? | Tidak ada. Login hanya username, data dikirim plaintext. Fokus project di mekanisme TCP dan multiplexing. |
| Kenapa tidak ada UDP? | Di luar cakupan. Arsitektur yang dipakai TCP supaya urutan dan keandalan terjamin untuk chat dan file. |
| Bagaimana integritas file dicek? | Belum ada checksum di aplikasi. Verifikasi manual dengan `Get-FileHash`. |
| Apakah pesan tersimpan? | Client menyimpan history per room di `~/.chatapp/history/<room>.txt`; `/history` menampilkan 20 terakhir. Server tidak menyimpan apa pun. |
| Bisakah ikut beberapa room sekaligus? | Tidak. Satu room aktif; join room baru otomatis keluar dari room lama. |
| Kenapa pakai SQLite/database? | Tidak pakai. State user dan room hanya di memori, hilang saat server berhenti. |

## Kalau ada masalah saat demo

| Gejala | Penyebab | Tindakan |
|---|---|---|
| `Connection failed` | server belum jalan / IP salah | cek terminal server, cek `--host` |
| `Username already taken` | sesi lama belum dilepas | pakai username lain, atau tunggu 90 detik |
| Client tidak bisa connect dari komputer lain | firewall | izinkan Python di jaringan privat, atau buka port 8888 |
| Dialog file tidak muncul | file lebih dari 50 MB atau offer invalid | pakai file kecil |
| `Address already in use` | server lama masih hidup | tutup terminal server lama |
| `[File send aborted: X is gone]` | penerima keluar di tengah transfer | normal — tawarkan ulang file |
| Banjir `Error: User not found` | — | tidak seharusnya terjadi; kalau muncul, catat sebagai bug |

## Setelah demo

Tutup semua client, lalu server dengan `Ctrl+C`.

## Yang jangan diklaim

- Jangan bilang ada enkripsi atau autentikasi.
- Jangan bilang server menyimpan pesan; history hanya ada di sisi client.
- Jangan bilang mendukung UDP.
- Jangan bilang file diverifikasi checksum otomatis.
