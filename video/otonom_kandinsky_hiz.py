"""Kandinsky'nin metin modeli (16 GB) her parçada ağ diskinden yeniden yükleniyordu, parça başına ~45 sn (A40, 24 Aralık 2026). Burada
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
