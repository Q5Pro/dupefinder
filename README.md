# 🗂️ Dupefinder

İçerik hash'ine (SHA-256) göre yinelenen (duplicate) dosyaları bulan bir
komut satırı aracı. Dosya adı farklı olsa bile içerik aynıysa tespit
eder — fotoğraf arşivlerini, indirilenler klasörünü veya yedekleri
temizlemek için ideal.

## Özellikler

- 🔍 İçerik tabanlı tespit (dosya adına bakmaz, gerçek içeriğe bakar)
- ⚡ Önce dosya boyutuna göre ön-eleme yaparak hash hesaplamayı hızlandırır
- 📁 Birden fazla klasörü ve alt klasörleri tarayabilir
- 🗑️ Yinelenenleri otomatik silme (en eskisi/ilk bulunan korunur)
- 📦 Veya yinelenenleri ayrı bir klasöre taşıma
- 🛡️ `--dry-run` ile önce ne silineceğini görme

## Kurulum

Sadece Python standart kütüphanesi kullanılır, kurulum gerekmez.

## Kullanım

```bash
# Sadece raporla, hiçbir şey değiştirme
python3 dupefinder.py /yol/klasor

# Alt klasörleri de dahil et
python3 dupefinder.py /yol/klasor --recursive

# Önce ne silineceğini gör (güvenli)
python3 dupefinder.py /yol/klasor --recursive --delete --dry-run

# Gerçekten sil (en eski kopya korunur)
python3 dupefinder.py /yol/klasor --recursive --delete

# Silmek istemiyorsan, ayrı bir klasöre taşı
python3 dupefinder.py /yol/klasor --move /yol/yinelenen_yedek

# Küçük dosyaları (örn. ikonlar) atla
python3 dupefinder.py /yol/klasor --min-size 10240
```

| Parametre | Açıklama |
|---|---|
| `paths` | Taranacak bir veya daha fazla klasör |
| `--recursive`, `-r` | Alt klasörleri de tara |
| `--min-size` | Bu boyuttan (byte) küçük dosyaları atla |
| `--delete` | Yinelenenleri sil |
| `--move KLASOR` | Yinelenenleri belirtilen klasöre taşı |
| `--dry-run` | `--delete` ile: sadece önizleme göster, silme |

## Nasıl çalışır?

1. Tüm dosyalar önce **boyutlarına** göre gruplanır (hızlı, çünkü
   `os.path.getsize` disk okumadan çalışır).
2. Sadece aynı boyutta birden fazla dosya bulunan gruplar için **SHA-256
   hash** hesaplanır (64KB'lik parçalar halinde okunur, böylece büyük
   dosyalar bellek sorunu yaratmaz).
3. Aynı hash'e sahip dosyalar gerçek yinelenenler olarak raporlanır.
4. Silme/taşıma sırasında her grupta **en eski değişiklik tarihine**
   sahip dosya korunur, diğerleri işleme tabi tutulur.

## Lisans

MIT


---

> Made in [discord.gg/codeshare](https://discord.gg/codeshare) · [astra-dev.com.tr](https://astra-dev.com.tr)
