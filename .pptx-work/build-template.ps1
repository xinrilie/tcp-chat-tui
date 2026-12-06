$ErrorActionPreference='Stop'
$src='D:\Downloads\sales_templates_IT Software Sales Proposal Slides.pptx'
$out='D:\Project\Pemjar\chat_system\dist\Demo_Chat_TCP_Ujian.pptx'
$render='D:\Project\Pemjar\chat_system\.pptx-work\rendered-final'
New-Item -ItemType Directory -Force -Path (Split-Path $out),$render | Out-Null
$ppt=$null; $pres=$null
function C([string]$h){$v=$h.TrimStart('#');return [int]([Convert]::ToInt32($v.Substring(0,2),16)+([Convert]::ToInt32($v.Substring(2,2),16)-shl 8)+([Convert]::ToInt32($v.Substring(4,2),16)-shl 16))}
function Rect($s,[single]$x,[single]$y,[single]$w,[single]$h,[string]$fill,[bool]$round=$false){$t=if($round){5}else{1};$a=$s.Shapes.AddShape($t,$x,$y,$w,$h);$a.Fill.Solid();$a.Fill.ForeColor.RGB=C $fill;$a.Line.Visible=0;return $a}
function Txt($s,[string]$v,[single]$x,[single]$y,[single]$w,[single]$h,[single]$size,[string]$color='#F9F6FF',[bool]$bold=$false,[string]$align='left'){$a=$s.Shapes.AddTextbox(1,$x,$y,$w,$h);$a.Fill.Visible=0;$a.Line.Visible=0;$a.TextFrame.MarginLeft=0;$a.TextFrame.MarginRight=0;$a.TextFrame.MarginTop=0;$a.TextFrame.MarginBottom=0;$a.TextFrame.WordWrap=-1;$r=$a.TextFrame.TextRange;$r.Text=$v;$r.Font.Name='Aptos';$r.Font.Size=$size;$r.Font.Bold=$bold;$r.Font.Color.RGB=C $color;if($align -eq 'center'){$r.ParagraphFormat.Alignment=2};return $a}
function Base($s,[string]$title,[int]$n,[string]$source){$s.FollowMasterBackground=0;$s.Background.Fill.Solid();$s.Background.Fill.ForeColor.RGB=C '#1B0D39';Rect $s 0 0 12 810 '#A477FF' | Out-Null;Txt $s 'CHAT SYSTEM  /  DEMO PROJECT UJIAN' 54 27 900 21 12 '#CBB9F4' $true|Out-Null;Txt $s $title 54 68 1325 57 32 '#F9F6FF' $true|Out-Null;Rect $s 54 139 1330 2 '#563B82'|Out-Null;Txt $s ('SOURCE  '+$source) 54 769 1190 22 11 '#B8A6D8'|Out-Null;Txt $s ('{0:D2}' -f $n) 1340 767 44 25 12 '#A477FF' $true 'right'|Out-Null}
function Panel($s,[string]$head,[string]$body,[single]$x,[single]$y,[single]$w,[single]$h,[single]$size=18,[string]$fill='#2B1950'){Rect $s $x $y $w $h $fill $true|Out-Null;Txt $s $head ($x+22) ($y+16) ($w-44) 27 14 '#A477FF' $true|Out-Null;Txt $s $body ($x+22) ($y+53) ($w-44) ($h-67) $size '#F9F6FF'|Out-Null}
try{
$ppt=New-Object -ComObject PowerPoint.Application;$ppt.WindowState=2
$pres=$ppt.Presentations.Open($src,$false,$true,$false)
$W=[single]$pres.PageSetup.SlideWidth;$H=[single]$pres.PageSetup.SlideHeight
for($i=$pres.Slides.Count;$i -ge 1;$i--){$pres.Slides.Item($i).Delete()}
$add={param($idx)$pres.Slides.Add($idx,12)}
# 1
$s=&$add 1;$s.FollowMasterBackground=0;$s.Background.Fill.Solid();$s.Background.Fill.ForeColor.RGB=C '#1B0D39';Rect $s 0 0 26 $H '#A477FF'|Out-Null;Rect $s 944 0 496 $H '#241247'|Out-Null;Rect $s 1010 117 292 8 '#A477FF'|Out-Null
Txt $s 'DEMO PROJECT UJIAN' 84 106 650 35 17 '#A477FF' $true|Out-Null;Txt $s 'Chat System' 84 183 795 80 54|Out-Null;Txt $s 'berbasis TCP' 84 264 795 80 54|Out-Null;Txt $s 'Demo fungsi, source code, dan output uji' 86 378 790 38 22 '#D5C8EA'|Out-Null
Txt $s 'Ariel' 86 526 280 26 14 '#A477FF' $true|Out-Null;Txt $s 'Hai Bowo' 86 561 340 39 25|Out-Null;Txt $s 'Bowo' 492 526 280 26 14 '#A477FF' $true|Out-Null;Txt $s 'Heiii antek antek asing' 492 561 400 39 23|Out-Null
Txt $s 'TCP socket  /  multi-client  /  room  /  DM  /  file transfer' 86 711 820 27 15 '#B8A6D8'|Out-Null;Txt $s '10 SLIDE TEKNIS' 1010 662 350 30 18 '#F9F6FF' $true|Out-Null
# 2
$s=&$add 2;Base $s 'Demo mencakup alur chat TCP dan transfer file' 2 'README.md'
Panel $s 'FUNGSI UTAMA' "Login username
Chat room dan direct message
Transfer file melalui server
History lokal per room" 54 184 626 474 22
Panel $s 'ALUR YANG DIBAHAS' "01  Arsitektur dan login
02  Framing pesan TCP
03  select dan epoll
04  Room chat dan DM
05  File offer dan accept
06  Chunk, file kosong, dan parsial
07  Backpressure
08  Uji fungsi" 710 184 674 474 19
Txt $s 'Cakupan demo: TCP dan multiplexing. UDP, ICMP, HTTP, FTP, dan IPC tidak dibahas.' 76 689 1280 38 16 '#D5C8EA'|Out-Null
# 3
$s=&$add 3;Base $s 'Server menerima koneksi dan merutekan pesan' 3 'server/main.py · ChatServer.start, _accept_connection'
Panel $s 'FUNGSI' 'Event loop menerima client baru, lalu memasukkan socket ke daftar koneksi aktif.' 54 184 420 204 20
Panel $s 'SOURCE' "server_socket = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
self.server_socket.bind((self.host, self.port))
self.server_socket.listen()

client_socket, address = sock.accept()" 54 411 420 253 17 '#241247'
Rect $s 526 219 242 112 '#2B1950' $true|Out-Null;Txt $s 'ARIEL' 547 239 200 23 14 '#A477FF' $true 'center'|Out-Null;Txt $s 'TCP client' 547 274 200 34 21 '#F9F6FF' $false 'center'|Out-Null
Rect $s 850 201 280 148 '#33205D' $true|Out-Null;Txt $s 'CHAT SERVER' 874 224 232 26 16 '#A477FF' $true 'center'|Out-Null;Txt $s 'accept + route' 874 270 232 36 21 '#F9F6FF' $false 'center'|Out-Null
Rect $s 1210 219 190 112 '#2B1950' $true|Out-Null;Txt $s 'BOWO' 1227 239 156 23 14 '#A477FF' $true 'center'|Out-Null;Txt $s 'TCP client' 1227 274 156 34 21 '#F9F6FF' $false 'center'|Out-Null
$l=$s.Shapes.AddLine(768,275,850,275);$l.Line.ForeColor.RGB=C '#A477FF';$l.Line.Weight=3;$l.Line.EndArrowheadStyle=2;$l=$s.Shapes.AddLine(1130,275,1210,275);$l.Line.ForeColor.RGB=C '#A477FF';$l.Line.Weight=3;$l.Line.EndArrowheadStyle=2
Panel $s 'OUTPUT SERVER' "Using select (cross-platform)
Server started on 127.0.0.1:18888
PASS: Ariel dan Bowo login" 526 420 874 200 19 '#241247'
# 4
$s=&$add 4;Base $s 'Prefix 4 byte menjaga batas pesan di TCP' 4 'shared/protocol.py · Message.to_bytes, FrameDecoder.feed'
Txt $s 'Panjang JSON' 78 192 270 33 20 '#F9F6FF' $true|Out-Null;Rect $s 78 239 194 102 '#33205D' $true|Out-Null;Txt $s '4 BYTE' 96 267 158 30 18 '#A477FF' $true 'center'|Out-Null
Rect $s 300 239 1056 102 '#2B1950' $true|Out-Null;Txt $s 'JSON BODY  |  sender  |  type  |  room  |  payload' 324 267 1010 36 22 '#F9F6FF' $true 'center'|Out-Null
Panel $s 'SOURCE' "json_bytes = self.to_json().encode('utf-8')
length = len(json_bytes)
return length.to_bytes(4, 'big') + json_bytes" 78 393 616 252 20 '#241247'
Panel $s 'OUTPUT DECODE' "recv 1: header + sebagian body
recv 2: sisa body

Hasil: decoder mengeluarkan 1 pesan utuh" 738 393 618 252 19
# 5
$s=&$add 5;Base $s 'select dan epoll menunggu socket siap' 5 'server/core/multiplexer.py · poll, handle_events'
Panel $s 'WINDOWS · select' "readable, writable, exceptional = select.select(
    read_list, write_list, list(self._read_fds), timeout
)

Server baca/tulis saat socket siap." 54 190 640 390 20
Panel $s 'LINUX · epoll' "for fd, mask in self._selector.poll(timeout):
    if mask & select.EPOLLIN:
        events.append((fd, 'read'))

epoll memantau event socket agar
server dapat memantau banyak koneksi." 744 190 640 390 20
Rect $s 54 615 1330 74 '#33205D' $true|Out-Null;Txt $s 'OUTPUT DI WINDOWS' 76 631 280 25 14 '#A477FF' $true|Out-Null;Txt $s 'Using select (cross-platform)' 76 660 720 31 21 '#F9F6FF' $true|Out-Null
# 6
$s=&$add 6;Base $s 'Room dan DM memilih penerima yang berbeda' 6 'server/main.py · _broadcast_room, _deliver_private'
Panel $s 'FUNGSI' 'Pesan room dikirim ke anggota room. DM mencari satu client berdasarkan username.' 54 184 1330 120 21
Panel $s 'SOURCE · ROOM' "_broadcast_room(sender, room, message)
Penerima: anggota room selain pengirim." 54 331 640 163 18 '#241247'
Panel $s 'SOURCE · DM' "recipient = self._find_client(to_user)
Kirim hanya ke target yang online." 744 331 640 163 18 '#241247'
Panel $s 'OUTPUT CHAT' "[13:18] #general <Ariel> Hai Bowo
[13:18] #general <Bowo> Heiii antek antek asing
[DM from Bowo] DM demo" 54 520 1330 164 20
# 7
$s=&$add 7;Base $s 'Transfer file dimulai setelah penerima setuju' 7 'client/main.py · _start_file_send, _on_file_offer'
$labels=@(@('01','FILE_OFFER','Ariel mengirim offer'),@('02','FILE_ACCEPT','Bowo memilih Save'),@('03','FILE_CHUNK','Server meneruskan data'));$xs=@(54,520,986)
for($i=0;$i -lt 3;$i++){Rect $s $xs[$i] 202 400 130 '#2B1950' $true|Out-Null;Txt $s $labels[$i][0] ($xs[$i]+21) 219 70 28 16 '#A477FF' $true|Out-Null;Txt $s $labels[$i][1] ($xs[$i]+21) 258 360 30 20 '#F9F6FF' $true|Out-Null;Txt $s $labels[$i][2] ($xs[$i]+21) 302 360 30 16 '#D5C8EA'|Out-Null;if($i -lt 2){$l=$s.Shapes.AddLine(($xs[$i]+400),267,($xs[$i]+466),267);$l.Line.ForeColor.RGB=C '#A477FF';$l.Line.Weight=3;$l.Line.EndArrowheadStyle=2}}
Panel $s 'SOURCE' 'create_file_offer(username, to_user, filename, size, file_id)' 54 388 1330 98 18
Panel $s 'OUTPUT' 'Ariel offers data.bin (4 bytes)  |  Bowo accepts  |  transfer starts' 54 507 1330 120 19 '#241247'
# 8
$s=&$add 8;Base $s 'Penerima menyimpan file setelah ukuran lengkap' 8 'client/main.py · _send_file, _on_file_chunk'
Panel $s 'PENGIRIM · potongan 8 KB' "while sent < transfer['size']:
    chunk = handle.read(FILE_CHUNK_SIZE)
    sent += len(chunk)
    await self.send_queue.put(create_file_chunk(...))" 54 186 640 257 18 '#241247'
Panel $s 'PENERIMA · validasi ukuran' "transfer['remaining'] -= len(chunk)
remaining == 0: simpan file
is_last sebelum lengkap: hapus .part" 744 186 640 257 18
Panel $s 'HASIL UJI TRANSFER' "PASS  File biasa tersimpan
PASS  File kosong 0 byte tersimpan
PASS  File parsial dibuang dan .part dihapus" 54 481 1330 183 20
# 9
$s=&$add 9;Base $s 'Backpressure menahan pengirim saat penerima lambat' 9 'server/main.py · _throttle, _resume_for · shared/config.py'
$steps=@(@('OUT_BUFFER > 256 KB','Jeda baca dari pengirim'),@('BUFFER DRAIN','Penerima lambat membaca'),@('OUT_BUFFER < 64 KB','Baca pengirim dilanjutkan'));$xs=@(54,520,986)
for($i=0;$i -lt 3;$i++){Rect $s $xs[$i] 225 400 147 '#2B1950' $true|Out-Null;Txt $s $steps[$i][0] ($xs[$i]+18) 248 364 32 18 '#A477FF' $true 'center'|Out-Null;Txt $s $steps[$i][1] ($xs[$i]+18) 300 364 44 19 '#F9F6FF' $false 'center'|Out-Null;if($i -lt 2){$l=$s.Shapes.AddLine(($xs[$i]+400),298,($xs[$i]+466),298);$l.Line.ForeColor.RGB=C '#A477FF';$l.Line.Weight=2;$l.Line.EndArrowheadStyle=2}}
Panel $s 'OUTPUT UJI' "test_slow_recipient_pauses_sender_then_resumes: PASS
MAX_OUT_BUFFER = 4 MB hard cap" 54 434 1330 171 20
# 10
$s=&$add 10;Base $s 'Demo utama lulus pada dua client' 10 'pytest tests/ · terminal integration check'
Panel $s 'URUTAN DEMO' "1. Jalankan server
2. Login Ariel dan Bowo
3. Kirim pesan di #general
4. Tunjukkan DM dan transfer file" 54 184 640 340 21
Panel $s 'HASIL VERIFIKASI' "25 passed in 2.91s

5 alur terminal PASS:
login, room/DM, file biasa, file kosong, file parsial" 744 184 640 340 20
Rect $s 54 565 1330 103 '#33205D' $true|Out-Null;Txt $s 'BATAS DEMO' 78 583 230 27 14 '#A477FF' $true|Out-Null;Txt $s 'Fokus project: chat TCP dan multiplexing. Demo tidak mencakup autentikasi akun atau enkripsi.' 78 623 1260 30 18|Out-Null
if(Test-Path $out){Remove-Item -LiteralPath $out};$pres.SaveAs($out,24)
for($i=1;$i -le $pres.Slides.Count;$i++){$pres.Slides.Item($i).Export((Join-Path $render ('slide-{0:D2}.png' -f $i)),'PNG',1600,900)}
Write-Output "PPTX=$out";Write-Output "SLIDES=$($pres.Slides.Count)";Write-Output "SIZE=$W x $H";Write-Output "RENDERED=$render"
}catch{Write-Error ($_|Out-String);throw}finally{if($pres){try{$pres.Close()}catch{};try{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($pres)}catch{}};if($ppt){try{$ppt.Quit()}catch{};try{[void][Runtime.InteropServices.Marshal]::ReleaseComObject($ppt)}catch{}};[GC]::Collect();[GC]::WaitForPendingFinalizers()}







