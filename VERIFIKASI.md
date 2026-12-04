# VERIFIKASI - fUSD Watch v0.1.0

Catatan verifikasi build, 4 Desember 2026. Semua angka di sini berasal dari
pengecekan live langsung (tool ini sendiri, riset dashboard pagi, dan riset
X/GitHub yang diteruskan). Tidak ada angka yang dikarang.

## 1. Pengecekan live oleh tool ini (4 Des 2026)

Sumber: https://www.freedomdollar.com/en/how-it-works (server-rendered HTML,
angka terbukti ada di HTML mentah, bukan hasil render JS).

| Waktu fetch (UTC) | Dashboard updated | Circulating | Minted | Held | Reserves USD | ZANO | Harga ZANO | Coverage tampil | Coverage hitung ulang |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 09:52:28 | 12/04/2026, 8:31:32 AM | 5,600,000 (rounded) | 12,000,000 | 6,407,898 | $4,196,079.01 | 1,584,621.98 | $2.65 | 0.75x | 0.7493x |
| 09:53:21 | 12/04/2026, 9:52:30 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,188,171.75 | 1,584,627.98 | $2.64 | 0.75x | 0.7490x |
| 09:53:27 | 12/04/2026, 9:52:30 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,188,171.75 | 1,584,627.98 | $2.64 | 0.75x | 0.7490x |
| 09:53:39 | 12/04/2026, 9:52:30 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,188,171.75 | 1,584,627.98 | $2.64 | 0.75x | 0.7490x |
| 09:58:30 | 12/04/2026, 9:53:41 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,180,248.61 | 1,584,627.98 | $2.64 | 0.75x | 0.7475x |
| 09:59:41 | 12/04/2026, 9:58:32 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,148,561.29 | 1,584,629.98 | $2.62 | 0.74x | 0.7419x |
| 10:04:21 | 12/04/2026, 9:59:42 AM | 5,592,014 (derived) | 12,000,000 | 6,407,986 | $4,151,730.55 | 1,584,629.98 | $2.62 | 0.74x | 0.7424x |

Catatan:

- Baris pertama memakai circulating rounded "5.6M" (sebelum perbaikan derive);
  baris berikutnya memakai circulating derived = minted - held (12.000.000 -
  6.407.986 = 5.592.014), yang cocok dengan angka riset pagi 5.592.101,82
  dalam selisih 88 fUSD (pembulatan tampilan held).
- Coverage hitung ulang selalu dalam 0,003 dari angka tampil dashboard.
- Break-even ZANO price di semua run: $3,53. Shortfall terakhir: $1.411.765,39.
- Data bergerak antar run (harga $2,65 ke $2,64; reserves turun sekitar $16
  ribu dalam 6 menit), sesuai ekspektasi data live.

## 2. Perbandingan dengan riset independen pagi (4 Des 2026 ~05:21 UTC)

Riset dashboard pagi: circulating 5.592.101,82; minted 12M; reserves
$4.232.501,27 (= $2,67 x 1.584.610,98 ZANO); coverage 0,76x; swap quote
1 USDT = 0,9980 fUSD.

Tool sore ini: coverage 0,75x; harga $2,64; reserves $4,18M; circulating
5.592.014. Pergerakan konsisten (harga ZANO turun $2,67 ke $2,64, reserves
USD ikut turun, ZANO reserves naik tipis 1.584.610,98 ke 1.584.627,98
kemungkinan dari staking). Tidak ada lonjakan yang tidak bisa dijelaskan.

Riset X/GitHub terpisah (~09:54 UTC): dashboard stamp 12/4/2026, 9:51:15 AM;
reserves $4.186.587,13 ("$2,642 x 1.584.627,98 ZANO"); coverage 0,75x; swap
quote 100 USDT menjadi 99,6645 fUSD. Cocok dengan run tool 09:53-09:58 UTC
(selisih harga $2,642 vs $2,64 hanya pembulatan tampilan).

## 3. Cross-check harga (4 Des 2026 ~09:58 UTC)

- CoinGecko ZANO: $2,60 vs dashboard $2,64 (selisih -1,44 persen, dalam
  batas 2 persen).
- Freedom Swap API (`/api/rates`): zanoPrice $2,60; fUSD buy/sell 1,002 /
  0,998 vs USD; emergencyStop false; ZANO swaps disabled.
  Endpoint ini TIDAK memuat circulating/minted/reserves/coverage, jadi tidak
  bisa menggantikan dashboard; dipakai sebagai cross-check peg dan harga saja.
- Freedom Swap API `/api/application-data`: data operasi bridge (pending
  transfers), bukan data coverage.

## 4. Orisinalitas (riset 4 Des 2026)

- Pencarian web + GitHub (11 query) + X: TIDAK ADA community-built fUSD
  coverage tracker dengan riwayat/alert. Satu-satunya tempat yang menampilkan
  coverage ratio live adalah dashboard resmi itu sendiri (snapshot saja).
- Pharos (pharos.watch/stablecoin/fusd-freedom-dollar): review risiko
  statis, snapshot cadangan, review terakhir 29 Okt 2026; data self-reported,
  tanpa live tracking, riwayat, atau alert. Dicantumkan di README sebagai
  referensi yang sudah ada, bukan diklaim tidak ada.
- freedomdollar/market-making-node (Java, update 2 Des 2026): bot
  market-making penjaga peg, bukan tracker coverage.
- Zano Pay Link (kmlgzl/zano-pay-link): generator payment link dan QR untuk
  ZANO/fUSD/CA, bukan coverage tracker. Dicantumkan di README sebagai tool
  terkait.
- Zano Explorer, ZanoStats, Zano MCP: tidak ada metrik coverage fUSD.
- beehive-nature/beehive-nature `docs/fusd-peg-monitor.md` (ditemukan via
  GitHub Code Search login, 4 Des 2026): runbook manual mingguan untuk
  memantau collateral ratio yang sama plus likuiditas exit, untuk gating
  risiko escrow. Dokumen prosedur, bukan tool (tanpa kode, otomatisasi,
  atau alert). Dicantumkan di README sebagai related work; justru
  mengonfirmasi kebutuhan akan pemantauan angka ini, yang diotomatisasi
  fUSD Watch.
- Verifikasi GitHub Code Search login SELESAI 4 Des 2026 (parent, via
  connector GitHub): query asset ID `86143388bd056a8f` menghasilkan 26
  hasil, semuanya konstanta asset ID, dokumen governance, config, explorer,
  market-making-node, dan file data Pharos, bukan tracker coverage.
  Query `fusd coverage ratio` menghasilkan 65.536 hasil (batas atas,
  mayoritas noise); satu yang relevan adalah runbook beehive-nature di atas.
  Tidak ada code tracker coverage yang ditemukan.

## 5. Pengujian

- `python3 -m unittest discover -s tests`: 14 test, semua lolos.
  Termasuk parser test terhadap salinan asli halaman dashboard
  (tests/fixtures/how-it-works-2026-12-04.html, diambil 4 Des 2026 09:52 UTC)
  dan test kegagalan fetch (mock URLError).
- Instalasi terverifikasi: `python3 -m venv`, `pip install -e . --no-deps`,
  `fusd-watch --version` dan `fusd-watch check` jalan dan memberi output
  yang sama dengan run `PYTHONPATH=src python3 -m fusd_watch`.
- Semua perintah terverifikasi live: check, history, alert (exit 2 saat
  CRITICAL, sesuai desain), report (HTML + grafik SVG), cross-check.
- Ruff/pytest TIDAK tersedia di VM dan TIDAK diinstal (sesuai VALKYRA-NOTES);
  gaya kode dipatuhi manual, panjang baris maks 120, tanpa em dash di file
  mana pun (dicek dengan grep).

## 6. Kekurangan yang diketahui

- Data dashboard bersifat self-reported; v0.1.0 belum memverifikasi on-chain.
  Jalur verifikasi independen sudah didokumentasikan (halaman verify-reserves
  dengan view-only tracking seed + tabel transparansi; `get_asset_info` untuk
  supply) dan direncanakan untuk versi berikutnya.
- Riwayat saat ini hanya 4 snapshot dalam 6 menit (build day). Tren mingguan
  baru bermakna setelah cron berjalan beberapa hari.
- Parser bergantung pada layout HTML dashboard; bila layout berubah, tool
  gagal dengan pesan jelas (bukan angka basi).
- Harga ZANO di output CLI dibulatkan 2 desimal ($2,64); nilai presisi penuh
  tersimpan di history.jsonl.
