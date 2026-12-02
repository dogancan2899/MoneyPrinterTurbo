# Bölümler

Her bölüm bir JSON dosyasıdır. Yeni bölüm eklemek için `bolum-01.json` dosyasını
kopyalayın ve alanları değiştirin:

- `series`: dizi adı (açılış jeneriğinde)
- `episode`: örn. `"2. Bölüm"`
- `title`: bölüm adı
- `voice`: anlatıcı sesi (`tr-TR-EmelNeural-Female` veya `tr-TR-AhmetNeural-Male`)
- `voice_rate`: konuşma hızı (1.0 normal)
- `terms`: Pixabay'de aranacak görüntüler, İngilizce ve hikâye sırasıyla
- `script`: Türkçe anlatım metni; paragraflar boş satırla ayrılır

Üretmek için GitHub'da **Actions → Bölüm üret → Run workflow** ile dosya yolunu
girin. `sinematik-dizi` dalına `episodes/` altında yapılan her değişiklik de
akışı otomatik başlatır. Video, çalışmanın **Artifacts** bölümünden indirilir.
