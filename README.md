# Mini CDN Design and Performance Analysis (Mini CDN Tasarımı ve Performans Analizi)

Bu proje, bir içerik dağıtım ağı (CDN - Content Delivery Network) mimarisini ve performans avantajlarını simüle etmek, farklı önbellek tahliye algoritmalarını (FIFO, LRU, Popularity Cache) ve yük dengeleme (Load Balancing) stratejilerini deneysel olarak karşılaştırmak amacıyla geliştirilmiştir.

---

## 🏗️ Sistem Mimarisi

Simülasyon, gerçekçi bir CDN topolojisini taklit edecek şekilde 5 ana bileşenden oluşur:

```
                  ┌───────────────┐
                  │    Client     │ (Trafik Üretici)
                  └───────┬───────┘
                          │ (Port: 8000)
                  ┌───────▼───────┐
                  │ Load Balancer │ (Round Robin / Least Loaded)
                  └───────┬───────┘
             ┌────────────┴────────────┐
             ▼ (Port: 5001)            ▼ (Port: 5002)
     ┌───────────────┐         ┌───────────────┐
     │ Edge Server 1 │         │ Edge Server 2 │ (Önbellek - 10ms Gecikme)
     └───────┬───────┘         └───────┬───────┘
             └────────────┬────────────┘
                          │ (Port: 5050)
                  ┌───────▼───────┐
                  │ Origin Server │ (Ana Sunucu - 200ms Gecikme)
                  └───────────────┘
```

---

## 📁 Proje Dosya Yapısı

* **`origin_server.py`**: Ana içerikleri barındıran sunucudur. Uzaktaki bir veri merkezini simüle etmek için her isteğe $200\text{ ms}$ yapay gecikme ekler.
* **`edge_server.py`**: Önbelleğe alma yeteneğine sahip CDN sunucusudur. Kullanıcıya yakınlığı simüle etmek için $10\text{ ms}$ gecikme ekler. Belleğinde dosya yoksa (Cache Miss) dosyayı Origin'den çekip önbelleğe kaydeder.
* **`load_balancer.py`**: Gelen kullanıcı isteklerini aktif yük dengeleme stratejisine göre Edge 1 ve Edge 2 sunucularına dağıtır.
* **`client.py`**: Gerçekçi bir trafik profili (Zipf/Pareto popülerlik dağılımı) kullanarak paralel istekler gönderir ve sistemlerin performansını (Gecikme süresi, istek hızı, hit oranı) ölçüp `results/` altına kaydeder.
* **`cache/`**: Önbellek algoritmalarını içerir:
  * `fifo_cache.py`: İlk giren ilk çıkar (First-In-First-Out) kuralına göre eski verileri siler.
  * `lru_cache.py`: En uzun süredir erişilmeyen veriyi (Least Recently Used) siler.
  * `popularity_cache.py`: İstek frekanslarını takip ederek popüler olmayan dosyaları önbelleğe almayan akıllı bir algoritma (Admission Control) uygular.
* **`analysis/plotter.py`**: Test sonuçlarını okuyarak karşılaştırmalı grafikler üretir.
* **`dashboard/`**: Flask tabanlı canlı izleme paneli (Port: 8080).

---

## 🚀 Kurulum ve Çalıştırma

### 1. Gereksinimlerin Yüklenmesi
Proje dizininde bir sanal ortam oluşturup gerekli kütüphaneleri yükleyin:

```bash
# Sanal ortam oluşturma
python3 -m venv venv

# Sanal ortamı aktif etme
source venv/bin/activate

# Kütüphaneleri yükleme
pip install -r requirements.txt
```

### 2. Sunucuları Başlatma
Projenin çalışabilmesi için terminal pencerelerinde aşağıdaki komutları çalıştırarak tüm sunucuları ayağa kaldırın:

```bash
# 1. Terminal: Origin Sunucusu
python3 origin_server.py

# 2. Terminal: Edge 1 Sunucusu (Port 5001)
python3 edge_server.py --port 5001 --policy lru --capacity 2

# 3. Terminal: Edge 2 Sunucusu (Port 5002)
python3 edge_server.py --port 5002 --policy lru --capacity 2

# 4. Terminal: Load Balancer (Port 8000)
python3 load_balancer.py

# 5. Terminal: Dashboard Arayüzü (Port 8080)
python3 dashboard/app.py
```

---

## 🖥️ Arayüzün Kullanımı (Dashboard)

Tarayıcınızda **`http://localhost:8080`** adresine giderek kontrol merkezini açın:

* **Canlı Durum Kontrolü (Status Bar)**: En üstte hangi sunucuların aktif (yeşil) veya pasif (kırmızı) olduğunu görebilirsiniz.
* **CDN Settings (Kontrol Paneli)**: Önbellek algoritmasını (LRU, FIFO, Popularity), kapasitesini ve yük dengeleme yöntemini (Round Robin, Least Loaded) dinamik olarak değiştirebilirsiniz.
* **Simulate Traffic**: Bu butona tıkladığınızda arayüz arka planda anlık olarak 50 istek üretir ve Edge sunucularının doluluk oranını, Hit/Miss istatistiklerini canlı olarak panele yansıtır.
* **Reset Metrics**: Mevcut istatistikleri sıfırlayarak yeni bir ölçüm başlatmanızı sağlar.

---

## 📊 Performans Testi ve Karşılaştırmalı Grafikler

Tüm algoritmaların performansını otomatik olarak test edip raporlamak için aşağıdaki komutu çalıştırabilirsiniz:

```bash
python3 client.py
```

Bu test sonucunda oluşan JSON verilerinden grafik çizdirmek için:

```bash
python3 analysis/plotter.py
```

Bu işlem, `results/cdn_performance_comparison.png` dosyasını oluşturacaktır. Bu grafik üzerinden **CDN'siz doğrudan Origin erişimi** ile **CDN'li (FIFO, LRU ve Popularity)** yapıların performans farklarını (Gecikme süresi, saniye başına istek ve önbellek başarı oranı) görebilirsiniz.
