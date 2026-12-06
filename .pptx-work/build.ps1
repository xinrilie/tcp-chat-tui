$ErrorActionPreference = 'Stop'

$project = 'D:\Project\Pemjar\chat_system'
$outDir = Join-Path $project 'dist'
$renderDir = Join-Path $project '.pptx-work\rendered'
$output = Join-Path $outDir 'Demo_Chat_TCP_Ujian.pptx'
$font = 'Aptos'

New-Item -ItemType Directory -Force -Path $outDir, $renderDir | Out-Null
if (Test-Path -LiteralPath $output) { Remove-Item -LiteralPath $output }

function C([string]$hex) {
    $v = $hex.TrimStart('#')
    $r = [Convert]::ToInt32($v.Substring(0, 2), 16)
    $g = [Convert]::ToInt32($v.Substring(2, 2), 16)
    $b = [Convert]::ToInt32($v.Substring(4, 2), 16)
    return [int]($r + ($g -shl 8) + ($b -shl 16))
}

function Box($slide, [single]$x, [single]$y, [single]$w, [single]$h, [string]$fill, [bool]$rounded = $true) {
    $kind = if ($rounded) { 5 } else { 1 }
    $s = $slide.Shapes.AddShape($kind, $x, $y, $w, $h)
    $s.Fill.Solid()
    $s.Fill.ForeColor.RGB = C $fill
    $s.Line.Visible = 0
    return $s
}

function Txt($slide, [string]$text, [single]$x, [single]$y, [single]$w, [single]$h,
             [single]$size = 18, [string]$color = '#F1F5F9', [bool]$bold = $false,
             [string]$align = 'left') {
    $s = $slide.Shapes.AddTextbox(1, $x, $y, $w, $h)
    $s.Fill.Visible = 0
    $s.Line.Visible = 0
    $s.TextFrame.MarginLeft = 0
    $s.TextFrame.MarginRight = 0
    $s.TextFrame.MarginTop = 0
    $s.TextFrame.MarginBottom = 0
    $s.TextFrame.WordWrap = -1
    $r = $s.TextFrame.TextRange
    $r.Text = $text
    $r.Font.Name = $font
    $r.Font.Size = $size
    $r.Font.Bold = $bold
    $r.Font.Color.RGB = C $color
    if ($align -eq 'center') { $r.ParagraphFormat.Alignment = 2 }
    return $s
}

function Panel($slide, [string]$heading, [string]$body, [single]$x, [single]$y,
               [single]$w, [single]$h, [string]$bodyColor = '#E2E8F0',
               [single]$bodySize = 17) {
    Box $slide $x $y $w $h '#111C2E' $true | Out-Null
    Txt $slide $heading ($x + 18) ($y + 14) ($w - 36) 25 14 '#22D3EE' $true | Out-Null
    Txt $slide $body ($x + 18) ($y + 48) ($w - 36) ($h - 58) $bodySize $bodyColor $false | Out-Null
}

function NewSlide($pres, [string]$title, [string]$subtitle, [int]$number, [string]$source = '') {
    $slide = $pres.Slides.Add($pres.Slides.Count + 1, 12)
    $slide.FollowMasterBackground = 0
    $slide.Background.Fill.Solid()
    $slide.Background.Fill.ForeColor.RGB = C '#0B1220'
    Txt $slide $title 52 32 856 52 30 '#F8FAFC' $true | Out-Null
    Txt $slide $subtitle 54 88 850 34 16 '#94A3B8' $false | Out-Null
    Box $slide 54 127 852 1 '#263449' $false | Out-Null
    if ($source) { Txt $slide "SOURCE  $source" 54 510 760 18 9 '#64748B' $false | Out-Null }
    Txt $slide ('{0:D2}' -f $number) 858 505 48 20 10 '#64748B' $true 'center' | Out-Null
    return $slide
}

$ppt = $null
$pres = $null
try {
    $ppt = New-Object -ComObject PowerPoint.Application
    $ppt.WindowState = 2
    $pres = $ppt.Presentations.Add()
    $pres.PageSetup.SlideSize = 16

    # 1. Cover
    $s = $pres.Slides.Add(1, 12)
    $s.FollowMasterBackground = 0
    $s.Background.Fill.Solid()
    $s.Background.Fill.ForeColor.RGB = C '#0B1220'
    Box $s 0 0 18 540 '#22D3EE' $false | Out-Null
    Txt $s 'DEMO PROJECT UJIAN' 62 62 500 26 13 '#22D3EE' $true | Out-Null
    Txt $s 'Chat System\nberbasis TCP' 62 120 760 115 42 '#F8FAFC' $true | Out-Null
    Txt $s 'Source, alur, dan output uji' 64 252 680 35 21 '#CBD5E1' $false | Out-Null
    Box $s 64 335 830 116 '#111C2E' $true | Out-Null
    Txt $s 'ARIEL' 88 354 170 22 12 '#22D3EE' $true | Out-Null
    Txt $s 'Hai Bowo' 88 382 340 28 22 '#F8FAFC' $false | Out-Null
    Txt $s 'BOWO' 480 354 170 22 12 '#A3E635' $true | Out-Null
    Txt $s 'Heiii antek antek asing' 480 382 390 28 20 '#F8FAFC' $false | Out-Null
    Txt $s 'Demo multi-client • room • DM • file transfer' 64 472 830 24 14 '#64748B' $false | Out-Null

    # 2. Scope and feature overview
    $s = NewSlide $pres 'Proyek ini mendemokan chat TCP multi-client' 'Fitur yang terlihat saat demo dan batas cakupannya' 2 'README.md'
    Panel $s 'FITUR' "Login username`nRoom chat dan DM`nTransfer file via server`nHistory lokal per room" 54 153 405 254 '#E2E8F0' 18 | Out-Null
    Panel $s 'CAKUPAN' "Fokus: TCP, socket, file, class, dan multiplexing`n`nTidak mencakup UDP, ICMP, HTTP, FTP, atau IPC" 482 153 424 254 '#E2E8F0' 17 | Out-Null
    Txt $s 'Contoh chat' 72 426 160 22 13 '#94A3B8' $true | Out-Null
    Txt $s 'Ariel: Hai Bowo     Bowo: Heiii antek antek asing' 72 454 800 30 18 '#A3E635' $true | Out-Null

    # 3. Server and client architecture
    $s = NewSlide $pres 'Satu server melayani banyak client' 'Server menerima socket lalu memproses event yang siap' 3 'server/main.py · ChatServer.start, _accept_connection'
    Box $s 80 193 205 98 '#15263C' $true | Out-Null
    Txt $s 'CLIENT ARIEL' 97 209 170 22 13 '#22D3EE' $true 'center' | Out-Null
    Txt $s 'TCP socket' 97 242 170 26 19 '#F8FAFC' $false 'center' | Out-Null
    Box $s 377 174 220 138 '#172B37' $true | Out-Null
    Txt $s 'CHAT SERVER' 396 194 180 25 14 '#A3E635' $true 'center' | Out-Null
    Txt $s 'accept + route' 396 231 180 28 19 '#F8FAFC' $false 'center' | Out-Null
    Txt $s 'event loop' 396 265 180 23 14 '#94A3B8' $false 'center' | Out-Null
    Box $s 690 193 205 98 '#15263C' $true | Out-Null
    Txt $s 'CLIENT BOWO' 707 209 170 22 13 '#22D3EE' $true 'center' | Out-Null
    Txt $s 'TCP socket' 707 242 170 26 19 '#F8FAFC' $false 'center' | Out-Null
    $l = $s.Shapes.AddLine(285, 242, 377, 242); $l.Line.ForeColor.RGB = C '#22D3EE'; $l.Line.Weight = 2; $l.Line.EndArrowheadStyle = 2
    $l = $s.Shapes.AddLine(597, 242, 690, 242); $l.Line.ForeColor.RGB = C '#22D3EE'; $l.Line.Weight = 2; $l.Line.EndArrowheadStyle = 2
    Panel $s 'OUTPUT SERVER' "Using select (cross-platform)`nServer started on 127.0.0.1:18888`nPASS: Ariel and Bowo login" 80 355 815 102 '#F1F5F9' 16 | Out-Null

    # 4. TCP framing
    $s = NewSlide $pres 'Prefix 4 byte memisahkan pesan di TCP' 'TCP adalah byte stream, jadi satu recv tidak selalu sama dengan satu pesan' 4 'shared/protocol.py · Message.to_bytes, FrameDecoder.feed'
    Box $s 82 177 172 81 '#15263C' $true | Out-Null
    Txt $s '4 BYTE' 99 193 138 22 13 '#22D3EE' $true 'center' | Out-Null
    Txt $s 'panjang JSON' 97 222 142 24 15 '#F8FAFC' $false 'center' | Out-Null
    Box $s 270 177 560 81 '#172B37' $true | Out-Null
    Txt $s 'JSON MESSAGE BODY' 292 201 516 32 20 '#A3E635' $true 'center' | Out-Null
    Txt $s 'sender • type • room • payload' 292 233 516 20 12 '#94A3B8' $false 'center' | Out-Null
    Panel $s 'SOURCE' "length = len(json_bytes)`nreturn length.to_bytes(4, 'big') + json_bytes`n`nDecoder menunggu frame lengkap, lalu mengeluarkan payload." 54 302 430 166 '#E2E8F0' 15 | Out-Null
    Panel $s 'OUTPUT DECODE' "recv terpecah: header + sebagian body`nrecv berikutnya: sisa body`nHasil: 1 pesan lengkap" 506 302 400 166 '#F1F5F9' 16 | Out-Null

    # 5. Multiplexer
    $s = NewSlide $pres 'select dan epoll menunggu socket siap' 'Read dan write dipantau sesuai kebutuhan' 5 'server/core/multiplexer.py · poll, handle_events'
    Panel $s 'WINDOWS' "select.select(read, write, error, timeout)`n`nMengirim saat socket bisa ditulis; membaca saat data siap." 54 161 406 196 '#E2E8F0' 15 | Out-Null
    Panel $s 'LINUX' "select.epoll().poll(timeout)`n`nServer mendaftarkan event baca/tulis pada socket." 500 161 406 196 '#E2E8F0' 15 | Out-Null
    Box $s 54 384 852 81 '#15263C' $true | Out-Null
    Txt $s 'HASIL DI WINDOWS' 74 400 190 20 12 '#22D3EE' $true | Out-Null
    Txt $s 'Using select (cross-platform)' 74 428 790 25 20 '#A3E635' $true | Out-Null

    # 6. Rooms and DMs
    $s = NewSlide $pres 'Room chat dan DM punya penerima berbeda' 'Room membatasi pesan ke anggota; DM dikirim ke satu username' 6 'server/main.py · _broadcast_room, _deliver_private'
    Panel $s 'ROOM CHAT' "_broadcast_room(client, room, message)`nPenerima: member room selain pengirim." 54 159 408 116 '#E2E8F0' 15 | Out-Null
    Panel $s 'DIRECT MESSAGE' "_find_client(to_user)`nPenerima: satu client yang sedang online." 498 159 408 116 '#E2E8F0' 15 | Out-Null
    Box $s 54 302 852 166 '#111C2E' $true | Out-Null
    Txt $s 'OUTPUT CHAT' 74 318 170 21 12 '#22D3EE' $true | Out-Null
    Txt $s '[13:18] #general <Ariel> Hai Bowo' 74 350 790 27 17 '#F8FAFC' $false | Out-Null
    Txt $s '[13:18] #general <Bowo> Heiii antek antek asing' 74 382 790 27 17 '#F8FAFC' $false | Out-Null
    Txt $s '[DM from Bowo] DM demo' 74 418 790 25 16 '#A3E635' $false | Out-Null

    # 7. File transfer handshake
    $s = NewSlide $pres 'Transfer file dimulai setelah penerima setuju' 'Offer membawa nama file dan ukuran, lalu penerima memilih Save atau Reject' 7 'client/main.py · _start_file_send, _on_file_offer'
    $labels = @(@('1', 'FILE_OFFER', 'Ariel kirim offer'), @('2', 'FILE_ACCEPT', 'Bowo pilih Save'), @('3', 'FILE_CHUNK', 'Pengiriman dimulai'))
    $xs = @(70, 365, 660)
    for ($i=0; $i -lt 3; $i++) {
        Box $s $xs[$i] 190 220 108 '#15263C' $true | Out-Null
        Txt $s $labels[$i][0] ($xs[$i] + 17) 207 32 28 19 '#A3E635' $true 'center' | Out-Null
        Txt $s $labels[$i][1] ($xs[$i] + 53) 207 150 25 14 '#22D3EE' $true | Out-Null
        Txt $s $labels[$i][2] ($xs[$i] + 17) 248 190 32 15 '#F8FAFC' $false 'center' | Out-Null
    }
    Panel $s 'SOURCE' "create_file_offer(username, to_user, filename, size, file_id)`nPenerima menyimpan file sementara sebagai .part." 70 338 810 114 '#E2E8F0' 16 | Out-Null
    Txt $s 'OUTPUT: Ariel offers data.bin (4 bytes)  →  Bowo accepts' 75 465 800 22 14 '#A3E635' $true | Out-Null

    # 8. Chunk transfer and validation
    $s = NewSlide $pres 'Penerima hanya menyimpan file yang utuh' 'File dikirim per potongan 8 KB; ukuran aktual dibandingkan dengan ukuran offer' 8 'client/main.py · _send_file, _on_file_chunk'
    Panel $s 'PENGIRIM' "while sent < transfer['size']:`n    chunk = handle.read(FILE_CHUNK_SIZE)`n    queue(FILE_CHUNK)" 54 159 416 142 '#E2E8F0' 14 | Out-Null
    Panel $s 'PENERIMA' "remaining -= len(chunk)`nremaining == 0: simpan file`nis_last terlalu awal: hapus .part" 498 159 408 142 '#E2E8F0' 14 | Out-Null
    Box $s 54 330 852 138 '#111C2E' $true | Out-Null
    Txt $s 'HASIL UJI TRANSFER' 74 346 240 22 12 '#22D3EE' $true | Out-Null
    Txt $s 'PASS: file biasa tersimpan' 74 380 360 22 16 '#A3E635' $true | Out-Null
    Txt $s 'PASS: file kosong 0 byte tersimpan' 480 380 390 22 16 '#A3E635' $true | Out-Null
    Txt $s 'PASS: file parsial dibuang, .part dihapus' 74 415 720 24 16 '#FBBF24' $true | Out-Null

    # 9. Backpressure
    $s = NewSlide $pres 'Backpressure menahan pengirim saat penerima lambat' 'Server menjeda baca dari pengirim sampai buffer penerima turun' 9 'server/main.py · _throttle, _resume_for · shared/config.py'
    Box $s 72 184 245 100 '#15263C' $true | Out-Null
    Txt $s 'OUT_BUFFER > 256 KB' 90 205 210 22 14 '#FBBF24' $true 'center' | Out-Null
    Txt $s 'pause sender read' 90 240 210 22 17 '#F8FAFC' $false 'center' | Out-Null
    Box $s 366 184 229 100 '#172B37' $true | Out-Null
    Txt $s 'BUFFER DRAIN' 385 205 190 22 14 '#22D3EE' $true 'center' | Out-Null
    Txt $s 'slow recipient reads' 385 240 190 22 15 '#F8FAFC' $false 'center' | Out-Null
    Box $s 644 184 245 100 '#15263C' $true | Out-Null
    Txt $s 'OUT_BUFFER < 64 KB' 662 205 210 22 14 '#A3E635' $true 'center' | Out-Null
    Txt $s 'resume sender read' 662 240 210 22 17 '#F8FAFC' $false 'center' | Out-Null
    $l = $s.Shapes.AddLine(317, 234, 366, 234); $l.Line.ForeColor.RGB = C '#64748B'; $l.Line.Weight = 2; $l.Line.EndArrowheadStyle = 2
    $l = $s.Shapes.AddLine(595, 234, 644, 234); $l.Line.ForeColor.RGB = C '#64748B'; $l.Line.Weight = 2; $l.Line.EndArrowheadStyle = 2
    Panel $s 'OUTPUT TEST' "test_slow_recipient_pauses_sender_then_resumes: PASS`nMAX_OUT_BUFFER = 4 MB hard cap" 72 333 817 104 '#E2E8F0' 15 | Out-Null

    # 10. Demo checklist and test result
    $s = NewSlide $pres 'Demo utama lulus di dua client' 'Mulai dari koneksi, lanjutkan ke chat, lalu tunjukkan transfer file' 10 'pytest tests/ · terminal integration check'
    Panel $s 'URUTAN DEMO' "1. Jalankan server`n2. Login Ariel dan Bowo`n3. Kirim pesan di #general`n4. Tunjukkan DM dan transfer file" 54 159 408 194 '#E2E8F0' 16 | Out-Null
    Panel $s 'HASIL VERIFIKASI' "25 passed in 2.91s`n`n5 alur terminal PASS:`nlogin, room/DM, file biasa, file kosong, file parsial" 498 159 408 194 '#F1F5F9' 16 | Out-Null
    Box $s 54 384 852 83 '#15263C' $true | Out-Null
    Txt $s 'DEMO SCOPE' 74 400 150 20 12 '#22D3EE' $true | Out-Null
    Txt $s 'Chat TCP dan multiplexing; tanpa autentikasi akun atau enkripsi.' 74 428 800 24 16 '#CBD5E1' $false | Out-Null

    $pres.SaveAs($output, 24)
    for ($i = 1; $i -le $pres.Slides.Count; $i++) {
        $png = Join-Path $renderDir ('slide-{0:D2}.png' -f $i)
        $pres.Slides.Item($i).Export($png, 'PNG', 1600, 900)
    }
    Write-Output "PPTX=$output"
    Write-Output "SLIDES=$($pres.Slides.Count)"
    Write-Output "RENDERED=$renderDir"
}
finally {
    if ($pres) { $pres.Close(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($pres) }
    if ($ppt) { $ppt.Quit(); [void][Runtime.InteropServices.Marshal]::ReleaseComObject($ppt) }
    [GC]::Collect()
    [GC]::WaitForPendingFinalizers()
}

