# istarosa

İstanbul toplu taşıma rota planlayıcısı (deneme aşamasında): otobüs, raylı sistem ve vapuru tek
bir zamana bağlı ağda birleştirip "şuradan şuraya, şu saatte" sorusuna yürüme dahil rota önerir.
Sadece Python standart kütüphanesi kullanır.

## Hızlı başlangıç

```bash
cd backend
python3 -m engine.server --demo          # sonra http://127.0.0.1:8000 (Leaflet haritası)
python3 -m engine.cli --demo --from Kadıköy --to Taksim --at 08:30
```

`--demo` örnek bir raylı ağ ve gerçek vapur tarifesi tohumunu kullanır. Gerçek İETT otobüs hatları
için GTFS klasörünü verin: `--iett ../data/iett`.

## HTTP API

| Uç nokta | Açıklama |
| --- | --- |
| `GET /api/network` | Haritada çizilecek raylı/vapur hatları ve duraklar |
| `GET /api/plan?from=lat,lon&to=lat,lon&at=HH:MM` | Rota önerileri (bacaklar, süreler, çizgiler) |

## Klasörler

| Yol | İçerik |
| --- | --- |
| `backend/engine/` | Graf, yönlendirici (zamana bağlı arama), güzergâh metni, CLI ve HTTP sunucu |
| `backend/pipeline/` | Veri kaynağı keşfi ve adaptörler (İETT GTFS, vapur tarifesi), bkz. [pipeline/README.md](backend/pipeline/README.md) |
| `backend/web/` | Harita arayüzü (Leaflet, depoya gömülü) |
| `docs/data-sources.md` | İBB açık veri ve OpenStreetMap kaynak raporu (`discover.py` üretir) |

## Testler

```bash
cd backend
python3 -m pytest -q
```
