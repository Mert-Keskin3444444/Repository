"""Kandinsky'yi hızlandıran ve belleğe sığdıran iki iş: metinler bir kez kodlanır, çizim ağı belleğe geri yazılmaz.

Kandinsky'nin metin modeli (16 GB) her parçada ağ diskinden yeniden yükleniyordu, parça başına ~45 sn (A40, 24 Aralık 2026). Burada
bütün metinler model bir kez yüklenmişken kodlanır; hesap değişmez. Kandinsky'nin sabitlenmiş sürümüne göre yazıldı
(runpod/kandinsky_kurulum.sh).

Denendi, konmadı: çizim ağını (33 GB) parçalar arasında kartta tutmak. Taşıması zaten birkaç saniye; kartta kalınca kareleri çözen
ağa yer kalmıyor, çözme 105 sn'ye çıkıyor ve görüntü değişiyor."""
from __future__ import annotations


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


def geri_yazma(pipe) -> bool:
    """Çizim ağının ağırlıkları (33 GB) diskteki dosyadan eşlenir; bellek dolunca sistem o sayfaları atar. Kandinsky parça bitince ağı
    karttan belleğe geri yazıyor, eşlenmiş dosya atılamayan 33 GB'a dönüyordu: 44 GB'lık podda ilk parçanın sonunda program öldürüldü
    (25 Aralık 2026). Çizim ağırlıkları değiştirmez, bu yüzden geri yazmak yerine baştaki asılları takılır. Dönerse True: takılacak."""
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
        if "dit" in adlar and "dit" in kartta:
            torch.cuda.synchronize()        # kart son adımı bitirmeden ağırlıkların yeri boşalmasın
            yerler = {**dict(ag.named_parameters(remove_duplicate=False)), **dict(ag.named_buffers(remove_duplicate=False))}
            for ad, t in asillar.items():
                yerler[ad].data = t
        return birak(*adlar)                # dosyada olmayan küçük tensörler eskisi gibi taşınır

    offload.release = release
    return True
