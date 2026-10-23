# LancaTrip — Bab 3: Pelaksanaan dan Pengujian

## 3.1 Skop dan status bukti

Dokumen ini disediakan berdasarkan kod sumber dan pemerhatian pada sistem yang sedang berjalan. Status bukti dibezakan seperti berikut:

- **Disahkan melalui kod**: dikenal pasti secara terus daripada fail, route atau fungsi dalam projek.
- **Disahkan melalui larian sebenar**: halaman atau aliran telah dibuka dan diperiksa pada 18 Oktober 2026 menggunakan pelayan Flask tempatan dan pelayar Chromium tanpa kepala.
- **Belum disahkan / tidak tersedia**: kod atau konfigurasi wujud, tetapi kejayaan fungsi luaran atau aliran penuh belum dibuktikan dalam larian semasa.

Larian sebenar menggunakan satu senario yang sama:

| Input | Nilai |
|---|---|
| Destinasi | Pulau Pinang |
| Bandar berlepas | Kuala Lumpur |
| Tempoh | 2 hari |
| Tarikh bertolak | 2026-11-01 |
| Gaya perjalanan | Budaya |
| Keperluan makanan | Tiada alahan; halal tidak diwajibkan |

Pelayan yang digunakan ialah Flask pada `http://127.0.0.1:5000`. URL dalam dokumen ini ialah URL tempatan dan mungkin berubah jika itinerary dijana semula. Larian bukti menghasilkan itinerary ID `426` dan pilihan `426,427,428,429,430`.

## 3.2 Bukti antara muka sebenar

Semua fail PNG berikut berada dalam folder [`evidence/bab3_screenshots`](evidence/bab3_screenshots). Antara muka asal dikekalkan dalam Bahasa Melayu. Tiada kata laluan, API key atau data peribadi dipaparkan.

| Urutan | Nama halaman / operasi | Fail PNG | Fungsi yang ditunjukkan |
|---:|---|---|---|
| 1 | Dialog Interaction — skrin awal | [`01_dialog_initial.png`](evidence/bab3_screenshots/01_dialog_initial.png) | Sistem memulakan dialog dengan soalan destinasi dan menyediakan medan teks `Hantar`. |
| 2 | Dialog Interaction — selepas destinasi | [`02_dialog_destination.png`](evidence/bab3_screenshots/02_dialog_destination.png) | Input `Pulau Pinang` diterima dan sistem bergerak kepada maklumat berlepas. |
| 3 | Dialog Interaction — pemilihan gaya | [`03_dialog_style_picker.png`](evidence/bab3_screenshots/03_dialog_style_picker.png) | Selepas tempoh dan tarikh dimasukkan, gaya perjalanan dipilih melalui kad pilihan tetap. |
| 4 | Ringkasan dan pengesahan keperluan | [`04_requirements_confirmation.png`](evidence/bab3_screenshots/04_requirements_confirmation.png) | Ringkasan destinasi, tempoh, tarikh, gaya, bandar berlepas dan keperluan makanan dipaparkan sebelum jana itinerari. |
| 5 | Pilihan itinerary dengan pengangkutan dan penginapan | [`05_itinerary_options_transport_accommodation.png`](evidence/bab3_screenshots/05_itinerary_options_transport_accommodation.png) | Beberapa cadangan perjalanan dipaparkan bersama tarikan utama, pengangkutan, anggaran makanan dan penginapan. |
| 6 | Pilihan itinerary — halaman penuh | [`06_itinerary_options_full.png`](evidence/bab3_screenshots/06_itinerary_options_full.png) | Versi penuh halaman pilihan untuk menunjukkan susunan beberapa kad cadangan. |
| 7 | Itinerary — bahagian atas | [`07_itinerary_top.png`](evidence/bab3_screenshots/07_itinerary_top.png) | Tajuk destinasi, tempoh, tarikh perjalanan, peta laluan dan ringkasan perjalanan. |
| 8 | Itinerary — jadual harian | [`08_itinerary_days.png`](evidence/bab3_screenshots/08_itinerary_days.png) | Aktiviti Hari 1 disusun mengikut masa seperti `Pagi`, `Tengah hari` dan `Malam`, termasuk tempat makan dan tarikan. |
| 9 | Itinerary — bahagian bawah | [`09_itinerary_lower_summary.png`](evidence/bab3_screenshots/09_itinerary_lower_summary.png) | Sambungan kandungan itinerary yang panjang, termasuk Hari 2 dan ringkasan akhir. |
| 10 | Pengangkutan — pilihan / tempahan | [`10_transport_options.png`](evidence/bab3_screenshots/10_transport_options.png) | Pilihan Bas, KTM dan ETS, stesen, anggaran tambang, butang `Pilih` dan pautan `Tempah tiket`. |

### Nota tentang halaman penginapan

LancaTrip **tidak mempunyai route halaman penginapan yang berasingan** dalam kod semasa. Maklumat penginapan dipaparkan sebagai seksyen `Penginapan` dalam halaman pilihan itinerary dan halaman itinerary. Oleh itu, bukti penginapan ditunjukkan dalam [`05_itinerary_options_transport_accommodation.png`](evidence/bab3_screenshots/05_itinerary_options_transport_accommodation.png), bukan melalui tangkapan halaman hotel khusus.

## 3.3 Aliran pengguna sebenar

Urutan larian yang disahkan adalah seperti berikut:

1. Pengguna membuka `/ai-dialog`.
2. Antara muka memaparkan sapaan `Hai! Ke manakah anda ingin melancong?`.
3. Pengguna memasukkan destinasi, contohnya `Pulau Pinang`.
4. Sistem meminta bandar berlepas, contohnya `Kuala Lumpur`.
5. Sistem meminta tempoh, contohnya `2 hari` atau `2 hari 1 malam`.
6. Sistem meminta tarikh bertolak melalui input tarikh. Tarikh pulang dijangka dikira daripada tarikh bertolak dan tempoh.
7. Sistem memaparkan pilihan gaya perjalanan. Dalam larian ini, `Budaya` dipilih.
8. Sistem memaparkan pemilih keperluan makanan: halal dan alahan makanan. Dalam larian ini, `Tiada alahan` dipilih dan halal tidak diwajibkan.
9. Sistem memaparkan `Sahkan keperluan perjalanan anda`.
10. Pengguna menekan `Teruskan ke itinerari`.
11. Sistem menjana beberapa pilihan itinerary dan membuka `/itinerary-options?ids=...`.
12. Pengguna boleh melihat ringkasan pengangkutan dan penginapan, kemudian menekan `Lihat Itinerari`.
13. Sistem membuka `/itinerary/<id>` dan memaparkan itinerary harian lengkap.
14. Jika pengguna mahu, halaman itinerary menyediakan `Jana semula` dan `Sahkan itinerari`. Route pengesahan membawa pengguna ke `/itinerary/<id>/final`.

### Soalan tetap dan kandungan dinamik

**Disahkan melalui kod:** urutan asas pada `static/js/ai_dialog.js` adalah destinasi → bandar berlepas → tempoh → tarikh bertolak → gaya → keperluan makanan → ringkasan. Label seperti `Dari mana anda akan bertolak?`, `Pilih tarikh bertolak anda.` dan `Adakah anda mempunyai alahan makanan atau memerlukan makanan halal?` ditetapkan dalam JavaScript.

**Disahkan melalui kod:** pemilihan gaya dan keperluan makanan menggunakan picker tetap dalam antara muka, bukan teks bebas AI. Sistem juga mempunyai sokongan untuk input tertentu dalam susunan yang tidak sempurna, contohnya tempoh yang dimasukkan semasa sistem meminta bandar berlepas.

**Disahkan melalui kod:** route `/ai-dialog/message` memanggil `continue_dialog()` dalam `services/ai_dialog_service.py`. Fungsi ini boleh menggunakan Gemini atau OpenRouter, bergantung kepada pemboleh ubah persekitaran, tetapi ia juga mempunyai parser tempatan untuk destinasi, tempoh dan bandar berlepas.

**Disahkan melalui larian sebenar:** dalam senario tangkapan, `POST /ai-dialog/message` pulang dengan status 200 dan aliran berjaya sampai ke ringkasan serta jana itinerary. Namun, larian ini tidak membuktikan bahawa model luaran menjawab setiap soalan, kerana parser tempatan dan picker tetap boleh menyelesaikan sebahagian besar medan.

### Cara mengubah atau mengesahkan maklumat

Ringkasan hanya mempunyai butang `Teruskan ke itinerari`; tiada butang edit medan individu yang berasingan pada ringkasan. Jika input perlu diubah, pengguna perlu kembali atau membuka semula perancang perjalanan. Pada halaman itinerary, `Jana semula` menghasilkan rekod itinerary baharu dengan varian susunan lain, manakala `Kemas kini keperluan perjalanan` membawa pengguna kembali ke perancang.

### Kedudukan pengangkutan dan penginapan

Pengangkutan dan penginapan muncul **selepas itinerary dijana**, pada halaman pilihan itinerary. Halaman pengangkutan khusus `/itinerary/<id>/flights` boleh dibuka daripada itinerary atau melalui sambungan terus. Dalam larian ini, halaman itu boleh dibuka dengan status 200. Ia bukan langkah wajib untuk melihat itinerary; pengguna boleh terus ke itinerary.

Penginapan juga bukan langkah wajib dan bukan halaman berasingan. Sistem memaparkan nama hotel, bilangan malam, julat harga anggaran dan pautan carian pada kad itinerary.

### Tempahan dan pembayaran

LancaTrip tidak memproses tempahan atau pembayaran dalam sistem. Butang `Tempah tiket` membuka laman luar seperti laman carian bas, KTM/ETS, atau pautan penerbangan yang disediakan oleh provider. Pautan Agoda, Booking.com dan Airbnb juga merupakan pautan carian luar. Harga yang dipaparkan untuk pengangkutan atau penginapan adalah semasa jika provider memulangkan data, atau anggaran/fallback apabila data langsung tidak tersedia. Pembayaran dan pengesahan akhir mesti dibuat di laman penyedia.

## 3.4 Pelaksanaan bahagian belakang

### Teknologi dan penyimpanan data

**Disahkan melalui kod:** projek menggunakan Flask, Jinja templates, Flask-SQLAlchemy, Flask-Login, Flask-Babel, SQLite dan ReportLab untuk muat turun PDF. Konfigurasi utama berada dalam [`config.py`](config.py), manakala database produksi ialah `database/travel.db`.

Model utama ialah:

- `TourismPlace` dalam `models/place.py` untuk tarikan pelancongan;
- `Accommodation` dalam `models/accommodation.py` untuk data penginapan;
- `Itinerary` dan `ItineraryDetail` dalam `models/itinerary.py`;
- `User` dan `Admin` untuk akaun;
- `RestaurantDietaryEvidence` untuk bukti status makanan dan diet.

Semakan database pada 18 Oktober 2026 mendapati 461 rekod `TourismPlace` aktif, 63 rekod `Accommodation` aktif dan 19 destinasi aktif. Nilai ini ialah keadaan database semasa semakan dan boleh berubah selepas seeding/import.

### Pemindahan data dialog ke halaman seterusnya

1. `static/js/ai_dialog.js` menyimpan mesej sementara dalam array JavaScript `conversation`.
2. Setiap mesej yang memerlukan pemprosesan dihantar sebagai JSON ke `/ai-dialog/message`.
3. Selepas picker lengkap, objek `requirements` mengandungi destinasi, tempoh, tarikh, gaya, bandar berlepas dan keperluan makanan.
4. Butang pengesahan menghantar objek tersebut ke `/ai-dialog/generate`.
5. `routes/user_routes.py:148-222` memanggil `validate_selection()` dan `generate_diverse_itineraries()`.
6. Selepas itinerary dijana, pilihan seperti tarikh, bandar berlepas, gaya, diet dan bajet pengangkutan disimpan dalam `Itinerary.preferences_json`.
7. ID itinerary dihantar dalam `redirect_url`, contohnya `/itinerary-options?ids=426,427,428,429,430`.

Perbualan dialog mentah tidak disimpan sebagai rekod chat khusus dalam database. Data berstruktur yang diperlukan untuk itinerary disimpan dalam `preferences_json` bersama rekod itinerary.

### Cara itinerary dijana

Jawapan yang paling tepat untuk implementasi semasa ialah **database + rules, dengan AI hanya pada lapisan dialog; bukan AI yang menulis itinerary akhir secara bebas**.

- `generate_itinerary()` mendapatkan tempat aktif bagi destinasi, memilih tempat yang sesuai dan memanggil `arrange_places()` untuk menyusun hari, slot masa dan urutan.
- `generate_diverse_itineraries()` menghasilkan beberapa pilihan berdasarkan jumlah data destinasi, gaya yang dipilih dan varian susunan.
- Kombinasi tarikan yang sama ditapis supaya kad pilihan tidak mengulang itinerary yang sama.
- Koordinat digunakan sebagai tie-breaker untuk menjadikan susunan lokasi lebih munasabah secara geografi.
- `itinerary_schedule_by_day()` menggabungkan tarikan dan rancangan makanan mengikut slot masa.

Fungsi utama boleh dirujuk dalam [`services/itinerary_service.py`](services/itinerary_service.py): `generate_itinerary()` sekitar baris 1099, `generate_diverse_itineraries()` sekitar baris 1732 dan `itinerary_schedule_by_day()` sekitar baris 1153.

### Kesan input terhadap output

| Input | Kesan sebenar |
|---|---|
| Destinasi | Dinormalisasi menggunakan alias dalam `services/query_service.py`, divalidasi terhadap destinasi aktif, kemudian digunakan untuk query `TourismPlace` dan `Accommodation`. |
| Tempoh | Dihadkan kepada 1–14 hari; menentukan bilangan hari itinerary, jumlah tempat yang diperlukan dan bilangan malam penginapan (`duration - 1`). |
| Tarikh bertolak | Mesti selepas tarikh semasa; tarikh pulang dijangka dikira pada UI dan disimpan dalam preferences. Tarikh digunakan untuk carian/paparan pengangkutan, bukan untuk memilih tarikan berdasarkan musim. |
| Bandar berlepas | Digunakan untuk membina laluan dan stesen pengangkutan serta carian penerbangan. Ia tidak memilih tempat pelancongan. |
| Gaya perjalanan | Dipetakan kepada kategori seperti `Heritage`, `Museum`, `Nature`, `Food`, `Shopping` atau `Theme Park`, dan digunakan sebagai `style_focus` semasa pemilihan tempat. |
| Diet / alahan | Digunakan terutamanya untuk `food_plan_for_destination()` dan pemilihan atau penandaan tempat makanan. Ia bukan prompt AI untuk menulis keseluruhan itinerary. |

### Sumber data pelancongan

Data tarikan datang daripada SQLite dan diisi melalui seed/import projek. Kod seeding berada dalam `seed.py`; data tambahan berada dalam `data/malaysia_additional_attractions.py`, manakala data rujukan lain termasuk fail Excel dan batch import OSM. `get_active_places()` hanya menggunakan rekod yang berstatus `active`. Pentadbir mempunyai route untuk menambah, mengedit dan menandakan tempat sebagai `inactive` melalui `routes/admin_routes.py`.

### Perkhidmatan luar dan status sambungan

| Perkhidmatan | Bukti kod / konfigurasi | Status larian semasa |
|---|---|---|
| Gemini | `services/ai_dialog_service.py`, pemboleh ubah `GEMINI_API_KEY` dan `GEMINI_MODEL` | Disokong oleh kod; key Gemini tidak ditetapkan dalam `.env` semasa. Tidak disahkan sebagai provider yang digunakan dalam tangkapan. |
| OpenRouter | `services/ai_dialog_service.py`, `AI_PROVIDER=openrouter`, model `openrouter/free` | Konfigurasi key wujud, tetapi kejayaan panggilan model tidak disahkan dalam senario ini kerana parser tempatan boleh mengelakkan provider untuk input berstruktur. |
| Travelpayouts | `services/travelpayouts_graphql_adapter.py` dan `services/travelpayouts_booking_service.py` | Provider dikonfigurasikan dan route pengangkutan berjaya dibuka, tetapi halaman sebenar memaparkan `Tiada harga penerbangan tersedia pada 2026-11-01`; tawaran live yang berjaya tidak disahkan. |
| Bus API | `get_live_bus_options()` dalam `services/itinerary_service.py` | Tidak dikonfigurasikan dalam `.env`; sistem menggunakan cadangan tambang terbina dalam. |
| Google Maps | `static/js/route_animation.js`, `GOOGLE_MAPS_API_KEY` | Peta dan marker laluan kelihatan dalam tangkapan itinerary, jadi peta berjaya dipaparkan dalam larian ini. |
| Agoda / Booking.com / Airbnb | Dibina dalam `get_accommodation_recommendations()` | Pautan carian dibina dan dipaparkan; harga/ketersediaan live hotel tidak diambil oleh LancaTrip. |

### Pengendalian input tidak sah dan kegagalan servis

**Disahkan melalui kod dan ujian:**

- destinasi yang tidak terdapat dalam database aktif ditolak;
- tempoh kosong, bukan nombor atau di luar 1–14 hari ditolak;
- bandar berlepas yang kelihatan seperti tarikh atau nombor tempoh ditolak;
- tarikh bertolak mesti dalam format `YYYY-MM-DD` dan selepas tarikh semasa;
- dialog memulangkan `AIDialogError` dan mesej mesra Bahasa Melayu seperti `Sila lengkapkan destinasi, tempoh perjalanan dan gaya perjalanan anda.`;
- jika penjanaan dinamik gagal, route cuba fallback melalui `generate_itinerary()` dengan varian lain;
- jika tiada pilihan berjaya, route memulangkan status 422;
- kegagalan API bas atau penerbangan ditangkap dan sistem boleh kembali kepada tambang anggaran atau mesej tiada harga;
- halaman penginapan kembali kepada set hotel terbina dalam apabila tiada rekod database yang sepadan.

## 3.5 Reka bentuk bahasa

### Istilah dan prompt Bahasa Melayu yang benar-benar digunakan

Contoh daripada `static/js/ai_dialog.js` dan templates:

- `Hai! Ke manakah anda ingin melancong?`
- `Dari mana anda akan bertolak?`
- `Berapa hari dan malam anda ingin melancong?`
- `Pilih tarikh bertolak anda.`
- `Gaya pelancongan anda adalah? Sila pilih satu atau lebih.`
- `Adakah anda mempunyai alahan makanan atau memerlukan makanan halal?`
- `Sahkan keperluan perjalanan anda`
- `Teruskan ke itinerari`
- `Pilih pengangkutan anda`
- `Pengangkutan tempatan yang disyorkan`
- `Penginapan`
- `Lihat Itinerari`
- `Jana semula`
- `Sahkan itinerari`
- `Tempah tiket`

### Status bahasa semasa

**Disahkan melalui kod:** `app.py` menetapkan `session["language"] = "ms"` sebelum setiap request. Template asas menggunakan `lang="ms"`, dan UI utama yang dirakam adalah Bahasa Melayu.

**Disahkan melalui larian sebenar:** skrin tangkapan menggunakan Bahasa Melayu, tetapi masih terdapat istilah atau nama luar seperti `Google Reviews`, nama hotel, nama tempat dan nama provider tempahan. Template juga mengandungi fallback Bahasa Inggeris seperti `Choose your transport`, `Flight Option` dan `Book tickets` apabila keadaan bahasa bukan `ms`. Oleh itu, sistem semasa lebih tepat digambarkan sebagai **UI Melayu dengan beberapa label atau data campuran**, bukan terjemahan Melayu yang sempurna pada semua kemungkinan laluan.

## 3.6 Pengujian dan bukti keputusan

### Pengujian fungsi terpilih

Perintah yang dijalankan:

```bash
./.venv/bin/python -m pytest -q \
  tests/test_ai_dialog_service.py \
  tests/test_itinerary_service.py \
  tests/test_route_animation_validation.py \
  tests/test_dietary_filtering.py
```

Keputusan sebenar pada 18 Oktober 2026: **54 passed, 10 warnings**. Warnings tersebut termasuk deprecation warning daripada dependency SQLAlchemy; ia bukan keputusan `passed` tambahan.

### Pengujian penuh yang dijalankan

Perintah:

```bash
./.venv/bin/python -m pytest -q -rs
```

Keputusan sebenar: **138 passed, 11 failed, 6 skipped, 63 warnings**.

Enam test Travelpayouts live sengaja skipped kerana memerlukan `RUN_LIVE_API_TESTS=1`. Ia tidak boleh ditulis sebagai lulus.

Kegagalan yang direkodkan:

- `tests/test_auth_service.py::test_admin_credentials_are_rejected_with_clear_message`: setup test bertembung dengan unique email admin.
- `tests/test_flightapi_booking_service.py::test_transportation_booking_route_passes_flightapi_results`: test menerima `response.location` dalam bentuk bytes dan gagal ketika membina request seterusnya.
- Lima test berkaitan route lama `/query` menerima 404 kerana route `/query` tidak didaftarkan dalam aplikasi semasa.
- Dua test i18n yang menguji `/query` juga menerima 404.
- Dua test saved itinerary menerima 404 pada `/saved/<id>/delete`; route tersebut tidak wujud dalam `routes/user_routes.py` semasa.

Ringkasan kategori sebenar ialah 1 kegagalan setup auth, 1 kegagalan test flightapi, 7 kegagalan route `/query` atau ujian berkaitan query, dan 2 kegagalan route delete saved itinerary.

### Pengujian larian end-to-end

Dalam larian sebenar menggunakan Chromium, route berikut berjaya dipanggil:

| Request | Status |
|---|---:|
| `GET /ai-dialog` | 200 |
| `POST /ai-dialog/message` | 200 |
| `POST /ai-dialog/generate` | 200 |
| `GET /itinerary-options?ids=426,427,428,429,430` | 200 |
| `GET /itinerary/426` | 200 |
| `GET /itinerary/426/flights` | 200 |

Ini membuktikan aliran perancangan semasa daripada dialog sehingga itinerary boleh digunakan dengan senario tersebut. Ia tidak membuktikan semua provider live, semua route lama atau semua ciri akaun.

## 3.7 Isu diketahui dan fungsi belum selesai

### Isu yang disahkan

1. `auth_bp` didefinisikan dalam `routes/auth_routes.py`, tetapi `app.py` hanya mendaftarkan `user_bp` dan `admin_bp`. Oleh itu, `/login` dan `/signup` pulang 404 dalam larian semasa walaupun fail template dan fungsi auth wujud.
2. Route `/query` yang masih dirujuk oleh beberapa test dan fail terjemahan tidak wujud dalam route semasa. Aliran sebenar kini menggunakan `/ai-dialog`.
3. Route `/saved/<id>/delete` tidak wujud walaupun template `saved_itineraries.html` merujuknya.
4. Penginapan hanya berupa cadangan dan pautan carian, bukan tempahan atau inventory live.
5. Travelpayouts dikonfigurasikan tetapi larian semasa tidak menerima harga penerbangan untuk tarikh contoh.
6. Harga tarikan, waktu operasi dan harga makanan tertentu ditanda sebagai anggaran atau perlu disemak dengan operator rasmi; ia bukan jaminan tempahan.
7. Beberapa label dan data paparan masih bercampur Bahasa Melayu dan Inggeris.

### Belum disahkan

- kejayaan sebenar pembayaran atau tempahan melalui mana-mana provider;
- kestabilan harga live untuk semua destinasi dan tarikh;
- larian penuh dengan Gemini sebenar;
- liputan end-to-end untuk login pengguna, signup, dashboard dan saved itineraries;
- ujian Travelpayouts live, kerana test tersebut sengaja memerlukan opt-in.

## 3.8 Rujukan fail utama

- [`app.py`](app.py): penciptaan Flask app, konfigurasi, pendaftaran blueprint semasa dan pemaksaan bahasa Melayu.
- [`routes/user_routes.py`](routes/user_routes.py): route dialog, jana itinerary, pilihan itinerary, pengangkutan, itinerary, pengesahan dan regenerasi.
- [`routes/auth_routes.py`](routes/auth_routes.py): definisi signup/login/logout yang wujud tetapi belum didaftarkan oleh `app.py` semasa.
- [`services/ai_dialog_service.py`](services/ai_dialog_service.py): parser dialog, provider AI, normalisasi dan validasi.
- [`services/query_service.py`](services/query_service.py): alias destinasi, extraction tempoh dan validasi query asas.
- [`services/itinerary_service.py`](services/itinerary_service.py): pemilihan tempat, susunan hari, makanan, pengangkutan, penerbangan dan penginapan.
- [`static/js/ai_dialog.js`](static/js/ai_dialog.js): urutan interaksi dialog dan picker gaya/diet.
- [`templates/ai_dialog.html`](templates/ai_dialog.html): layout dialog dan ringkasan pengesahan.
- [`templates/itinerary_options.html`](templates/itinerary_options.html): kad pilihan itinerary, pengangkutan dan penginapan.
- [`templates/itinerary.html`](templates/itinerary.html): peta, itinerary harian, kos dan pengesahan.
- [`templates/flight_options.html`](templates/flight_options.html): pilihan pengangkutan dan pautan tempahan.
- [`tests/`](tests/): test unit dan route yang digunakan untuk bukti pengujian di atas.

