# Template Dokumen

Folder ini berisi template yang dipakai skill `sastrakara`. Berkas ini disalin
sekali saat dokumen pertama dibuat dan boleh Anda ubah.

| Berkas | Fungsinya |
|---|---|
| `document-skeleton.md` | Template **isi**: urutan bagian yang diikuti setiap dokumen. |
| `reference.docx` | Template **tampilan** Word: huruf, warna judul, tabel, dan nomor halaman. |
| `reference.pptx` | Template **tampilan** slide: warna, huruf, slide judul, dan bilah di slide isi. |

## Mengganti dengan template perusahaan

1. Buka template perusahaan di Word dan ubah gaya bawaannya (*Styles*): `Title`,
   `Subtitle`, `Heading 1–3`, `Body Text`, `First Paragraph`, `Compact`, `Table`,
   serta header dan footer.
2. Simpan sebagai `reference.docx` dan timpa berkas di folder ini.
3. Buat ulang DOCX yang belum pernah diedit manual dengan `md-to-docx.sh <berkas.md> --force`.

Halaman sampul khusus (logo, kotak judul) tidak ikut terbawa lewat `reference.docx`.

## Template slide

Tiga tampilan siap pakai ada di folder `assets/slide-themes/` milik skill: `blue`, `sage`, `teal`, dan `coral`.
Salin salah satunya menimpa `reference.pptx` di sini untuk berganti.

Untuk tampilan slide sendiri, buka `reference.pptx` di PowerPoint, ubah slide master dan layout
Title Slide (warna, huruf, logo), simpan dengan nama yang sama, lalu bangun ulang dengan
`md-to-pptx.sh <nama>.slides.md --force`.
