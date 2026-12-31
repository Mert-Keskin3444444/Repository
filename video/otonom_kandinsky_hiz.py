"""Kandinsky'yi hızlandıran ve belleğe sığdıran üç iş: metinler bir kez kodlanır, çizim ağı belleğe geri yazılmaz ve derlenir.

Kandinsky'nin metin modeli (16 GB) her parçada ağ diskinden yeniden yükleniyordu, parça başına ~45 sn (A40, 24 Aralık 2026). Burada
bütün metinler model bir kez yüklenmişken kodlanır; hesap değişmez. Kandinsky'nin sabitlenmiş sürümüne göre yazıldı
(runpod/kandinsky_kurulum.sh).

Çizim ağı (33 GB) parçalar arasında yalnız bol kartta (H100, 80 GB) kalır. A40'ta denendi, konmadı: kareleri çözen ağa yer kalmıyor, kareyi
parça parça çözünce iş 105 sn'ye çıkıyor ve görüntü değişiyordu. 80 GB'ta ~44 GB boş kalır, kare yine tek parça çözülür (sınır ~14 GB)."""
from __future__ import annotations

KARTTA_KALAN = ("dit", "vae", "audio_vae", "vocoder")


def metinleri_kodla(pipe, metinler: list[str]) -> bool:
    """Dönerse True: listedeki metinler için model bir daha yüklenmez. Metin düzelticisi açıksa o da aynı modeli her parçada kullanır,
    dokunulmaz. Kandinsky'nin içi beklenen gibi değilse üretim eski yoluyla sürer."""
    import torch

    try:
        if pipe.beautifier.name != "none":
            return False
        model, hazir = pipe.text_embedder, {}
        kodla, yukle = model.encode, model.ensure_loaded
        with torch.no_grad(), pipe.offload.use("text_embedder"):
            for m in dict.fromkeys(metinler):
                veri, *kalan = kodla([m])
                hazir[(m,)] = dict(veri), kalan
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        print(f"[otonom_kandinsky] metinler önden kodlanamadı: {type(exc).__name__}: {exc}", flush=True)
        return False

    def sakli(istek, *a, **k):
        if a or k or tuple(istek) not in hazir:
            yukle()
            return kodla(istek, *a, **k)
        veri, kalan = hazir[tuple(istek)]
        return {ad: t.clone() for ad, t in veri.items()}, *kalan

    model.encode, model.ensure_loaded = sakli, lambda: None
    return True


def geri_yazma(pipe, kartta_kal: bool = False) -> bool:
    """Çizim ağının ağırlıkları (33 GB) diskteki dosyadan eşlenir; bellek dolunca sistem o sayfaları atar. Kandinsky parça bitince ağı
    karttan belleğe geri yazıyor, eşlenmiş dosya atılamayan 33 GB'a dönüyordu: 44 GB'lık podda ilk parçanın sonunda program öldürüldü
    (25 Aralık 2026). Çizim ağırlıkları değiştirmez, bu yüzden geri yazmak yerine baştaki asılları takılır. Dönerse True: takılacak.
    kartta_kal: karta bir kez geçen ağlar iş bitene kadar orada kalır, ağırlıklar her parçada yeniden taşınmaz; hesap değişmez."""
    import torch

    try:
        ag, offload = pipe.raw_dit, pipe.offload
        asillar = {ad: t for ad, t in ag.state_dict().items() if t.device.type == "cpu"}
        birak, kartta = offload.release, offload._on_compute
        if not asillar or all(m is not ag for m in offload._modules["dit"].modules()):      # taşınan, ağı saran önbellek modülüdür
            raise ValueError("çizim ağı bellekte değil")
    except (AttributeError, KeyError, TypeError, ValueError) as exc:
        print(f"[otonom_kandinsky] çizim ağı belleğe geri yazılacak: {type(exc).__name__}: {exc}", flush=True)
        return False

    def release(*adlar):
        if kartta_kal:                      # metin modeli yine bırakılır: sonraki işi yok, 16 GB tutar
            adlar = tuple(ad for ad in adlar if ad not in KARTTA_KALAN)
        if "dit" in adlar and "dit" in kartta:
            torch.cuda.synchronize()        # kart son adımı bitirmeden ağırlıkların yeri boşalmasın
            yerler = {**dict(ag.named_parameters(remove_duplicate=False)), **dict(ag.named_buffers(remove_duplicate=False))}
            for ad, t in asillar.items():
                yerler[ad].data = t
        return birak(*adlar)                # dosyada olmayan küçük tensörler eskisi gibi taşınır

    offload.release = release
    return True


def derle(pipe) -> dict:
    """Çizim ağının bloklarını ilk adımda torch.compile ile derler. A40'ta adım 37 sn yerine 29 sn; koşu klibi derleme dahil 372 sn sürdü,
    derlemesiz klipler 446 ve 472 sn (25 Aralık 2026). Aynı kare ve tohumla yan yana aynı koşu çıktı: keskinlik 11,57 / 11,68, hareket
    12,06 / 12,18. Kareler birebir aynı değildir, yuvarlama farkı ayrıntıları birkaç piksel oynatır. Bütün bloklar tek derlemeyi paylaşır,
    ağırlıklar geri takılınca yeniden derlenmez; sonuç ağ diskinde saklanır, ilk kez derlenirken ~2 dk sürer.
    Derleme ya da ilk derlenmiş adım düşerse o adım derlemesiz yeniden koşar ve üretim eski hızıyla sürer.
    Döner: {"durum": "derlenmiş" | "derlemesiz"}, ilk adımdan sonra kesindir."""
    hal = {"durum": "derlemesiz"}
    try:
        import torch
        import torch._inductor.config as ayar
        from kandinsky.runtime.compile import apply_dit_compile, restore_execution

        dit = pipe.raw_dit
        ileri = dit.forward
        ayar.emulate_precision_casts = True         # ara değerler derlemesizdeki gibi yuvarlansın
    except (ImportError, AttributeError) as exc:
        print(f"[otonom_kandinsky] çizim ağı derlenmedi: {type(exc).__name__}: {exc}", flush=True)
        return hal

    def ilk(*a, **k):
        dit.forward = ileri
        try:
            apply_dit_compile(dit, "torch")
            sonuc = ileri(*a, **k)
            hal["durum"] = "derlenmiş"
            return sonuc
        except Exception as exc:
            print(f"[otonom_kandinsky] derlenmiş adım düştü, derlemesiz sürüyor: {type(exc).__name__}: {str(exc)[:300]}", flush=True)
        # except bloğunun dışında: hata nesnesi düşen adımın karttaki tensörlerini tutar
        restore_execution(dit)
        torch.cuda.empty_cache()
        return ileri(*a, **k)

    dit.forward = ilk
    return hal
