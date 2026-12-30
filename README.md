# Airdrop Avcısı v2

Bu araç **doğrulanmamış airdrop haberlerini** RSS üzerinden 6 saatte bir tarar. Ücretsiz coin toplamaz, ödül talep etmez, satmaz. Haber bağlantıları dolandırıcılık içerebilir; cüzdan bağlamadan önce bağımsız doğrulayın.

## Kurulum
1. ZIP içindeki **tüm dosyaları ve `.github` klasörünü** GitHub deponuzun köküne yükleyin. GitHub web arayüzü gizli `.github` klasörünü topluca yüklemekte zorlanırsa dosyayı `.github/workflows/scan.yml` yoluyla oluşturun.
2. Depo **Settings > Actions > General > Workflow permissions** bölümünde `Read and write permissions` seçeneğini etkinleştirin (varsa).
3. **Actions > Airdrop haber taramasi > Run workflow** ile ilk taramayı çalıştırın.
4. **Settings > Pages > Build and deployment > Deploy from a branch** seçin; varsayılan dal ve `/(root)` seçip kaydedin.
5. Pages adresini Settings > Pages ekranından açın.

Tarama 6 saatte bir planlanır, ancak GitHub zamanlaması gecikebilir veya atlanabilir. Public repo ve Pages herkese açıktır. **Cüzdan adresleri bilerek projeye eklenmedi.** Tarama yalnızca RSS haberleri bulur, uygunluk ve Binance TR listelenmesi doğrulanmaz. Yerel v1 kayıtları v2'ye aktarılmaz.
