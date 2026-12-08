---
title: "Judul Dokumen"
subtitle: "Satu kalimat yang menjelaskan isi dokumen"
author: "Nama tim atau penulis"
date: "<tanggal, mis. 1 Oktober 2026>"
lang: id-ID
# Rujukan kode saat dokumen ditulis, agar ketahuan kapan dokumen perlu diperbarui.
commit: "<git rev-parse --short HEAD>"
# Sampul DOCX (opsional; baris yang kosong tidak ditampilkan):
organization: ""
prepared_for: ""
version: "1.0"
status: "Draf"
reviewer: ""
---

# Ringkasan Singkat

Tiga sampai lima kalimat untuk pembaca yang hanya punya waktu satu menit.
Jelaskan apa ini, untuk apa, dan hal terpenting yang perlu diketahui.

# Untuk Siapa Dokumen Ini

Sebutkan pembacanya (misalnya: pimpinan, tim bisnis, mitra) dan apa yang bisa
mereka lakukan setelah membacanya.

# Gambaran Besar

Ceritakan sistemnya seperti menjelaskan kepada rekan baru. Boleh memakai
perumpamaan sehari-hari, misalnya: *"Halaman ini seperti papan informasi di
lobi kantor. Siapa pun bisa melihat, tetapi tidak ada yang bisa mengubah isinya
dari sana."*

Jika membantu pembaca, sertakan diagram Mermaid lanskap kiri-ke-kanan berpanah
ortogonal atau bagan pohon folder berikon.

# Cara Kerjanya

Uraikan langkah demi langkah, dari sudut pandang pengguna.

1. Pengguna membuka halaman …
2. Sistem mengambil data dari …
3. Hasilnya ditampilkan dalam bentuk …

# Dari Mana Datanya

| Informasi yang tampil | Sumber data | Seberapa sering diperbarui |
|---|---|---|
| Contoh: jumlah pesanan hari ini | Sistem pemesanan | Setiap kali halaman dibuka |

# Apa Artinya bagi Bisnis

Hubungkan fitur dengan manfaat nyata: keputusan apa yang terbantu, risiko apa
yang berkurang, pekerjaan apa yang jadi lebih cepat.

# Batasan dan Hal yang Perlu Diperhatikan

- Hal yang belum bisa dilakukan sistem.
- Kondisi yang bisa membuat data tidak tampil atau terlambat.
- Hal yang masih *(perlu konfirmasi tim teknis)*.

# Istilah Penting

| Istilah | Artinya dalam bahasa sehari-hari |
|---|---|
| API | Jalur tempat aplikasi meminta data ke sistem lain, seperti loket pelayanan. |

# Lampiran Teknis

*Bagian ini untuk tim teknis. Pembaca bisnis boleh melewatinya.*

- Rujukan berkas: `path/ke/berkas` (baris …)
- Catatan teknis lain yang mendukung isi dokumen.

Tulis potongan kode sumber, perintah CLI, dan cuplikan konfigurasi atau payload di
bagian ini dengan blok kode berlabel bahasa:

```bash
# Contoh perintah CLI atau potongan kode terkait topik
```
