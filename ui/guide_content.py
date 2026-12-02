"""Isi Panduan Penggunaan per halaman (data murni). Kunci = nama halaman di ui/nav.py, ditambah "Login"."""

GUIDES = {
    "Login": dict(
        purpose="Pintu masuk aplikasi. Dari sini Anda masuk dengan akun yang sudah ada atau mendaftar sebagai member baru.",
        steps=[
            "Buka tab **Masuk**, isi email dan password, lalu klik **Masuk**.",
            "Untuk demonstrasi, jika tombol **Masuk sebagai Pa Andi** tampil, klik sekali saja. Anda langsung masuk sebagai Admin tanpa mengetik apa pun.",
            "Belum punya akun? Buka tab **Daftar**, isi nama, email, dan password (minimal 8 karakter), lalu klik **Daftar** dan masuk.",
        ],
        details=[
            ("Admin dan Member", "**Member** hanya melihat Paket & Pembayaran, QR Saya, dan Notifikasi. **Admin** melihat semua halaman, termasuk Dashboard, Kasir, Kelola Member, gate, dan alert."),
            ("Tombol Pa Andi", "Hanya muncul bila diaktifkan lewat `DEMO_LOGIN_ENABLED=true` di file `.env`. Jika tidak tampil, email Pa Andi tetap terisi otomatis; Anda cukup mengetik password."),
        ],
        notes=["Pendaftaran selalu membuat akun **Member**. Akun Admin hanya bisa dibuat dari konfigurasi `.env`, skrip admin, atau oleh admin lain."],
    ),
    "Dashboard": dict(
        purpose="Ringkasan kondisi gym: omzet, member aktif, kunjungan, jam ramai, kelompok member, dan risiko berhenti berlangganan.",
        steps=[
            "Baca empat kartu di atas: **Omzet total**, **Omzet hari ini**, **Member aktif**, dan **Kunjungan hari ini**.",
            "Buka tab **Ringkasan Omzet** untuk melihat grafik pendapatan per hari.",
            "Buka tab **Jam Tersibuk** untuk mengetahui kapan gym paling ramai.",
            "Buka tab **Segmentasi Member** untuk melihat kelompok member hasil K-Means.",
            "Buka tab **Prediksi Churn** untuk melihat model dan daftar member At-Risk.",
        ],
        details=[
            ("Kartu KPI", "Omzet dihitung dari transaksi berstatus lunas. Member aktif adalah member dengan masa aktif belum habis. Kunjungan hanya menghitung scan gate yang diterima."),
            ("Grafik omzet harian", "Setiap batang adalah total pembayaran lunas pada satu tanggal."),
            ("Jam tersibuk", "Peta warna hari x jam. Semakin terang, semakin banyak kunjungan. Pakai untuk mengatur jadwal staf atau kelas."),
            ("K-Means", "Mengelompokkan member otomatis berdasarkan frekuensi datang (30 hari), hari sejak kunjungan terakhir, dan lama menjadi member. Nama kelompok (Rajin, Sedang, Jarang, Tidak Aktif) ditentukan dari rata-rata frekuensi."),
            ("Churn dan At-Risk", "Churn berarti member berhenti (masa aktif habis tanpa perpanjangan). Model memberi skor kemungkinan berhenti pada member aktif; skor 60% atau lebih ditandai **At-Risk**. Model hanya tampil bila datanya cukup."),
        ],
        notes=["Bila ada data sintetis, dashboard menampilkan label peringatan. Data sintetis hanya untuk demonstrasi, **bukan data asli Malibu Gym**, dan metrik modelnya tidak boleh dianggap hasil nyata."],
    ),
    "Kasir": dict(
        purpose="Mengonfirmasi pembayaran pesanan yang dibuat member. Pembayaran dilakukan di kasir, lalu dicatat di sini.",
        steps=[
            "Lihat daftar **pesanan pending** dan pilih satu pesanan.",
            "Periksa rincian: nama member, paket, nominal, metode bayar, dan perkiraan masa aktif baru.",
            "Pastikan uang sudah diterima, lalu klik **Konfirmasi pembayaran**.",
        ],
        details=[
            ("Dampak konfirmasi", "Status berubah menjadi lunas, masa aktif member diperpanjang sesuai paket (dihitung dari masa aktif terakhir bila belum habis), dan QR Code diterbitkan bila member belum punya."),
            ("Hanya sekali", "Pesanan yang sudah dikonfirmasi tidak bisa dikonfirmasi lagi, sehingga masa aktif tidak bertambah dua kali."),
        ],
        notes=["Pembayaran adalah **simulasi**. Tidak ada payment gateway atau mesin EDC sungguhan yang terhubung."],
    ),
    "Kelola Member": dict(
        purpose="Mengelola akun: mengaktifkan paket secara langsung, mereset password, dan mengubah peran.",
        steps=[
            "Cari akun lewat kolom pencarian, lalu pilih akun pada **Pilih akun**.",
            "Tab **Aktifkan paket**: pilih paket dan metode bayar, lalu klik **Aktifkan sekarang**.",
            "Tab **Reset password**: isi password baru (minimal 8 karakter), lalu klik **Reset password**.",
            "Tab **Ubah peran**: pilih Member atau Admin, lalu klik **Simpan peran**.",
        ],
        details=[
            ("Tindakan yang tidak diperbolehkan", "Admin tidak bisa mengubah peran akunnya sendiri (agar tidak terkunci) dan tidak perlu diaktifkan paketnya karena masa aktifnya tanpa batas. Pengguna non-admin ditolak oleh sistem walau mencoba memanggil fungsi ini."),
            ("Aktifkan paket", "Sekali jalan: pesanan dibuat dan langsung dikonfirmasi lunas, masa aktif bertambah, QR terbit."),
        ],
        notes=["Akun sintetis tidak ditampilkan di daftar ini."],
    ),
    "Smart Access Gate": dict(
        purpose="Simulasi gerbang masuk gym. Sistem memeriksa QR member dan memutuskan diizinkan atau ditolak.",
        steps=[
            "Tab **Token manual**: tempel token dari halaman QR Saya, lalu klik **Periksa token**.",
            "Atau tab **Kamera**: arahkan QR ke kamera, ambil foto, lalu klik **Periksa foto QR**.",
            "Lihat hasilnya pada kartu hijau (diterima) atau merah (ditolak).",
        ],
        details=[
            ("Diterima", "QR dikenal dan masa aktif belum habis. Kunjungan dicatat untuk statistik."),
            ("Ditolak", "QR tidak dikenal, masa aktif sudah habis, atau terdeteksi scan ganda. Penolakan dicatat sebagai alert."),
            ("Scan ganda", "QR yang sama dipindai lagi dalam 10 menit setelah kunjungan berhasil. Ini indikasi QR dipakai bergantian orang lain."),
        ],
        notes=["Gate adalah **simulasi** dan tidak terhubung ke palang atau perangkat fisik. Kamera butuh izin browser; jika gagal, gunakan token manual."],
    ),
    "Alert Keamanan": dict(
        purpose="Menampilkan riwayat kejadian mencurigakan yang tercatat oleh Smart Access Gate.",
        steps=[
            "Lihat ringkasan jumlah alert per jenis di bagian atas.",
            "Baca tabel riwayat; kejadian terbaru ada di paling atas.",
            "Gunakan kolom **Waktu** dan **Pesan** untuk menelusuri siapa dan kapan.",
        ],
        details=[
            ("Jenis peringatan", "**QR tidak valid** (token tidak dikenal), **QR kedaluwarsa** (masa aktif habis), dan **Scan ganda** (QR dipakai ulang kurang dari 10 menit)."),
        ],
        notes=["Alert muncul setelah ada pemindaian di Smart Access Gate. Halaman ini hanya menampilkan 50 kejadian terakhir."],
    ),
    "Data & Notifikasi": dict(
        purpose="Menyiapkan data demonstrasi dan mencatat notifikasi untuk member berisiko berhenti (At-Risk).",
        steps=[
            "Isi jumlah member sintetis, centang konfirmasi, lalu klik **Buat data sintetis**. Proses hanya berjalan saat tombol diklik.",
            "Buka **Dashboard** untuk melihat hasil analisis dari data tersebut.",
            "Pada bagian notifikasi, lihat jumlah member At-Risk, lalu klik **Catat notifikasi** untuk menyimpannya.",
        ],
        details=[
            ("Tujuan data sintetis", "Database baru biasanya masih kosong, sehingga K-Means dan prediksi churn belum bisa berjalan. Data sintetis membuat analisis dapat diperagakan."),
        ],
        notes=[
            "Data sintetis adalah **data simulasi, bukan data asli Malibu Gym**, dan akunnya tidak bisa dipakai login.",
            "Notifikasi hanya **dicatat di dalam aplikasi**. Tidak ada pesan yang dikirim lewat WhatsApp atau email.",
        ],
    ),
    "Paket & Pembayaran": dict(
        purpose="Memilih paket membership, membuat pesanan, dan melihat riwayat transaksi.",
        steps=[
            "Bandingkan paket pada kartu harga di bagian atas.",
            "Pilih **Paket** dan **Metode pembayaran** pada formulir.",
            "Klik **Buat pesanan**; pesanan berstatus *Menunggu kasir*.",
            "Datang ke kasir dan bayar. Admin akan mengonfirmasi pembayaran Anda.",
            "Setelah dikonfirmasi, status menjadi *Lunas*, masa aktif bertambah, dan QR terbit. Cek di tabel **Riwayat transaksi**.",
        ],
        details=[],
        notes=["Pembayaran adalah **simulasi**: tidak ada uang yang diproses lewat aplikasi ini. Metode dipilih hanya untuk pencatatan di kasir."],
    ),
    "QR Saya": dict(
        purpose="Menampilkan QR Code pribadi sebagai tiket masuk gym selama membership aktif.",
        steps=[
            "Pastikan status membership **Aktif**.",
            "Tunjukkan QR ini ke Smart Access Gate saat masuk.",
            "Cek tanggal **Aktif sampai** untuk mengetahui kapan perlu perpanjang.",
        ],
        details=[
            ("Mengapa QR tidak muncul", "QR terbit hanya setelah pembayaran pertama dikonfirmasi kasir. Jika belum, buat pesanan di Paket & Pembayaran lalu bayar di kasir."),
            ("Mengapa QR kedaluwarsa", "Masa aktif sudah lewat. Perpanjang paket; masa aktif baru dihitung dan QR dapat dipakai lagi."),
        ],
        notes=["Jangan membagikan QR ke orang lain. Memindai QR yang sama berulang dalam 10 menit akan ditolak dan dicatat sebagai alert."],
    ),
    "Notifikasi": dict(
        purpose="Menampilkan pesan dari pengelola gym, misalnya pengingat masa aktif akan berakhir.",
        steps=[
            "Buka halaman ini secara berkala.",
            "Baca pesan dari yang terbaru (paling atas).",
            "Lakukan tindakan yang disarankan, misalnya memperpanjang paket di Paket & Pembayaran.",
        ],
        details=[],
        notes=["Notifikasi hanya tampil **di dalam aplikasi**. Belum ada pengiriman lewat WhatsApp atau email."],
    ),
}
