# Proje notları (Claude için)

Bu depo MoneyPrinterTurbo'nun bir kopyası. Amaç: **3–10 yaş çocuklar için Türkçe,
sinematik, bölümlü bir YouTube dizisi** üretmek. Yalnızca **ücretsiz** araçlar
kullanılır. Kullanıcıyla Türkçe konuş, teknik terimleri sade anlat.

## Şu ana kadar yapılanlar (`sinematik-dizi` dalı)

- `episodes/*.json`: bölüm dosyaları (dizi adı, bölüm adı, anlatıcı sesi,
  Pixabay arama terimleri, Türkçe metin). Rehber: `episodes/README.md`.
- `scripts/make_episode.py`: bölüm dosyasından video üretir (cli.py → Pixabay
  görüntüleri, Edge TTS Türkçe ses `tr-TR-EmelNeural-Female`, altyazı, müzik),
  sonra `scripts/cinematic.py` ile film görünümü ekler.
- `scripts/cinematic.py`: ffmpeg ile renk ayarı, gren, vinyet, 2.39:1 kadraj,
  altın renkli açılış jeneriği ve kapanış kartı (tek geçiş).
- `app/services/material.py`: `pixabay_video_type` ayarı (`film` = gerçek çekim).
- `.github/workflows/bolum-uret.yml`: GitHub Actions'ta bölüm üretir, videoyu
  artifact olarak yükler. Secret: `PIXABAY_API_KEY`.
- İlk bölüm ("Ormanın Kızıl Kuyruğu, 1. Bölüm: Tilkinin Bir Günü") başarıyla üretildi.

## Kullanıcının kararı ve sıradaki iş

Kullanıcı **gerçek çekim stok görüntüleri istemiyor**. Konu ve akış iyi; ama
görüntüler **yapay zekâyla bizim tarafımızdan üretilmeli** (sinematik).

Planlanan yol:
1. **Kaggle ücretsiz GPU** (haftada ~30 saat, T4×2 veya P100) GitHub Actions'tan
   Kaggle API ile çalıştırılacak. Secrets: `KAGGLE_USERNAME`, `KAGGLE_KEY`.
2. Her sahne için görsel tarifi (İngilizce prompt) → görsel modeli (FLUX/SDXL)
   ile sahne görseli → görselden video modeli (Wan 2.2 veya LTX, düşük VRAM
   ayarıyla) ile ~5 sn klip.
3. Karakter tutarlılığı için önce bir karakter referans görseli üret, sahneleri
   ondan türet.
4. Klipler mevcut akışa (Türkçe anlatım, altyazı, müzik, `cinematic.py`) girer.
5. Daha hızlı yedek yol: sabit görseller + kamera hareketi (yaklaşma/kaydırma).

**İlk adım:** tek sahnelik test (1 görsel + 1 klip), kalite ve süre ölçümü.
Henüz netleşmeyenler: tarz (gerçekçi film mi, Pixar tarzı 3D mi), Kaggle
secret'larının eklenip eklenmediği.

## Kurallar

- Ana dala (`main`) dokunma; `sinematik-dizi` dalında çalış.
- Anahtarları asla koda yazma; GitHub Secrets veya yerelde `config.toml`
  (git'e girmez) kullan.
- Yeni bir skill eklendiğinde, kullanıcının masaüstündeki
  "Claude Kısayollar.txt" dosyasına açma/kapama komutlarını açıklamasıyla yaz.
