# MagerLess

MagerLess adalah aplikasi belajar mandiri berbasis Python dengan antarmuka CustomTkinter dan mode CLI. Struktur class, folder modular, serta nama method utama dari proyek awal tetap dipertahankan. Perbaikan difokuskan pada akses fitur belajar, validasi Focus Mode, integrasi bank soal API, progres, dan tampilan GUI.

## Menjalankan aplikasi

1. Gunakan Python 3.10–3.13 (direkomendasikan 3.13).
2. Buka terminal pada folder `MagerLess`.
3. Install dependensi dengan `pip install -r requirements.txt`.
4. Jalankan GUI dengan `python run_gui.py`.
5. Jalankan versi terminal dengan `python main.py`.

## Fitur GUI

- Register, login, dan pengaturan profil pengguna.
- Dashboard ungu gelap dengan ringkasan waktu belajar, level, dan pintasan fitur.
- Focus Mode dengan mata pelajaran, durasi, pause/resume, refleksi berkala, dan penyimpanan waktu tervalidasi.
- Navigasi internal dikunci selama Focus Mode aktif. Jika jendela kehilangan fokus, timer dijeda dan pengguna perlu menekan Resume setelah kembali.
- Study Progress dengan level, persentase kemajuan, rata-rata nilai quiz, rekomendasi kesulitan, dan riwayat sesi.
- Quick Notes pribadi.
- Flashcard pribadi, termasuk membuat kartu, melihat jawaban, dan menandai kartu yang dikuasai. Flashcard dapat diakses sejak awal.
- Quiz dari Open Trivia Database, hasil tersimpan, tingkat kesulitan direkomendasikan berdasarkan rata-rata lima quiz terakhir, dan halaman riwayat quiz. Quiz dapat diakses sejak awal.
- Community untuk membuat pertanyaan, menjawab pertanyaan, dan membagikan catatan.
- AI Study Companion berbasis aturan sederhana.

## Integrasi bank soal API

Quiz mengambil soal secara otomatis dari Open Trivia Database sehingga pengguna tidak perlu memasukkan pertanyaan satu per satu. Kategori yang didukung antara lain General Knowledge, Mathematics, Science, Computers, Geography, dan History. Topik Python, Database, AI, dan Teknologi dipetakan ke kategori Computers, sehingga API tidak menjamin seluruh pertanyaan benar-benar spesifik pada subtopik tersebut. Soal API berbahasa Inggris.

Jika kategori dengan tingkat kesulitan yang diminta tidak memiliki cukup soal, aplikasi mencoba tingkat yang lebih mudah. Jika koneksi gagal atau API tidak menyediakan soal, aplikasi menampilkan pemberitahuan dan tidak membuat soal palsu.

## Catatan keamanan dan batasan

- Aplikasi tidak mengunci sistem operasi atau mencegah pengguna membuka aplikasi lain. Hal tersebut memerlukan izin dan mekanisme khusus sistem operasi. Sebagai pengganti yang aman, MagerLess mengunci navigasi internal saat sesi aktif dan menjeda timer ketika jendela kehilangan fokus.
- Refleksi diminta setiap lima menit. Hanya waktu yang tervalidasi melalui refleksi yang masuk ke total waktu belajar. Pengguna tetap perlu mengerjakan aktivitas belajar secara jujur; aplikasi desktop tidak dapat membuktikan perhatian seseorang secara sempurna.
- Focus Music sudah menyertakan file audio lokal (`.mp3`) di folder `magerless_app/assets/music/`, yaitu `fire.mp3`, `lofi.mp3`, `piano.mp3`, dan `rainy.mp3`.
- Community menyimpan data lokal pada komputer yang sama, belum menjadi forum online lintas perangkat.
- Password akun baru disimpan menggunakan PBKDF2. Password akun lama yang masih tersimpan dalam format awal akan diubah ke hash saat login berhasil.

## Penyimpanan data

Data pengguna dan aktivitas disimpan pada folder `magerless_data` di dalam folder proyek. Jangan menghapus folder tersebut jika ingin mempertahankan data belajar.


Catatan kompatibilitas GUI: aplikasi menggunakan tema bawaan lengkap CustomTkinter sebagai fondasi agar tidak terjadi KeyError pada konfigurasi font. Identitas visual ungu tetap diterapkan pada komponen GUI melalui pengaturan warna masing-masing widget.


## Redesign lavender + study cat

Versi revisi ini memakai tampilan light lavender dengan komponen rounded, kartu putih/lilac, tema kustom `magerless_app/purple_theme.json`, serta ilustrasi maskot (`study_cat.png`, `progress_mascot.png`, dan `quiz_mascot.png`) di folder `magerless_app/assets/`. Dashboard dan Focus Mode mendapat tata letak baru; menu Study Checklist menyediakan daftar misi interaktif yang tersimpan per pengguna di `magerless_data/study_checklist.json`. Fitur Community juga menyimpan catatan gambar yang dibagikan di folder `magerless_data/shared_notes/`.

Fitur inti sebelumnya (akun, API soal, quiz, chatbot, progress, notes, flashcard, community, serta validasi Focus Mode) tetap dipertahankan.


## Mengaktifkan Quiz & Flashcard AI (Gemini)

Soal Quiz dan kartu Flashcard dibuat otomatis oleh Google Gemini sesuai
mata pelajaran dan jenjang pendidikan di profil pengguna.

1. Buat API key gratis di https://aistudio.google.com/apikey .
2. Salin `.env.example` menjadi `.env`.
3. Isi `GEMINI_API_KEY` di `.env`. Jangan unggah atau bagikan file `.env`.
4. Jalankan ulang MagerLess.

Jika AI gagal (internet mati, batas gratis habis), Quiz otomatis memakai
bank soal Open Trivia Database sebagai cadangan. Tier gratis punya batas
request per menit/hari yang bisa berubah; cek di Google AI Studio.
Jika muncul error "model tidak ditemukan", ganti `GEMINI_MODEL` di `.env`
dengan nama model terbaru yang tersedia di AI Studio.

## Keamanan API key

- `.env` berisi rahasia dan sudah diabaikan oleh `.gitignore`.
- Jangan membuat zip manual dari folder proyek. Jalankan
  `python buat_zip_aman.py` agar `.env` tidak ikut terkirim.
- Jika key pernah terkirim/bocor, hapus (revoke) key lama di dashboard
  penyedia, lalu buat key baru.

## Mengaktifkan AI Companion (Groq)

1. Buat API key di https://console.groq.com/ .
2. Salin `.env.example` menjadi file bernama `.env` di folder utama project (sejajar dengan `main.py` dan `requirements.txt`).
3. Isi `GROQ_API_KEY` di `.env` dengan API key milikmu. Jangan unggah atau bagikan file `.env`.
4. Install dependency:
   ```bash
   pip install -r requirements.txt
   ```
5. Jalankan aplikasi seperti biasa:
   ```bash
   python run_gui.py
   ```

AI Companion menggunakan Groq API melalui koneksi internet. Pemanggilan API berjalan di background thread agar jendela CustomTkinter tidak freeze. Riwayat percakapan disimpan sementara selama aplikasi berjalan. Penggunaan API mengikuti batas dan ketentuan akun Groq.

Untuk mengganti model, ubah `GROQ_MODEL` di `.env` ke model yang tersedia pada akun/dokumentasi Groq.
