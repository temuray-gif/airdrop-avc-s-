# Airdrop Avcısı v7

Bu sürüm üç şeyi yapar: (1) Elle doğrulanmış resmî kampanya URL kayıtlarını önceliklendirir, (2) para gerektiren veya sona eren kampanyaları eler ve ücretsiz görev haberlerini yalnızca aday olarak gösterir, (3) cüzdan/kanal sınıflandırmasını **yalnızca elle kaydedilen kampanya verisine** dayandırır. Haberlerden otomatik MetaMask veya Binance TR uygunluğu çıkarmaz.

## Kurulum
1. ZIP'teki `scan.py`, `index.html`, `sources.json`, `feed.json`, `campaigns.json` dosyalarını deponun köküne yükleyin.
2. `.github/workflows/scan.yml` dosyasını aynı yol altında değiştirin.
3. Actions > Airdrop Avcisi v7 > Run workflow çalıştırın. Gerekirse Settings > Actions > General > Workflow permissions altında yazma iznini etkinleştirin.
4. `feed.json` içinde `"version": "7.0"` görünmeli. Pages'in `main` / `(root)` ayarları değişmemeli.

## Kampanya ekleme
`campaigns.json` içindeki kayıtları yalnızca projenin resmî duyurularını kontrol ettikten sonra düzenleyin. `channel`: `binance_tr`, `metamask`, `other_exchange` veya `unknown`; `network`: gerçek desteklenen ağ ya da `unknown`; `requires_funds`: true/false/null; `turkey_eligible`: true/false/null; `reward_type`: `transferable_token`, `points`, `voucher` veya başka açıklama. Eksik bilgi varsa null kullanın. `metamask` demek, tek başına tüm ağlarda destek olduğu anlamına gelmez.

## Güvenlik
Sıfır maliyetli kazanç veya ödeme garantisi yoktur. RSS haberleri doğrulanmamıştır. Bu sistem özel anahtar, kurtarma kelimesi, Binance API bilgisi, cüzdan adresi istemez; hiçbir transfer, ödül talebi veya işlem yapmaz. Public GitHub Pages herkese açıktır. Zamanlanmış GitHub Actions çalıştırmaları gecikebilir.
