"""Wan 2.2 5B çiziminde boşa giden bellek trafiğini kaldırır; sonuç bit bit aynıdır.

5B modeli zaman bilgisini her belirteç için ayrı taşır (1 x 27.280 x 6 x 3072), oysa içinde yalnız iki farklı satır
vardır: ilk kare ve geri kalanı. diffusers bu 2 GB'lık tabloyu 30 bloğun her birinde, 60 geçişin hepsinde yeniden toplar.
Burada satırlar bir kez tutulur, aynı çarpma ve toplamalar parça parça yerinde yapılır. Adım atlama, önbellek ya da
yaklaşık hesap yoktur. hizlandir() gerçek ağırlıklarla iki yolu karşılaştırır; tek bit farkta eski yolda kalır."""
from __future__ import annotations

from types import MethodType

EN_COK_PARCA = 4


def _ozetle(proj, zaman):
    """(farklı satırlar, uzunluklar); satırlar birebir tekrar etmiyorsa None."""
    import torch

    _, boylar = torch.unique_consecutive(zaman, return_counts=True)
    if len(boylar) > EN_COK_PARCA or len(boylar) == proj.shape[1]:
        return None
    boylar = boylar.tolist()
    satirlar, bas = [], 0
    for n in boylar:
        satir = proj[:, bas:bas + 1]
        if not bool((proj[:, bas:bas + n] == satir).all()):
            return None
        satirlar.append(satir)
        bas += n
    return torch.cat(satirlar, 1), boylar


def _blok_ileri(asil, durum):
    def ileri(self, hidden_states, encoder_hidden_states, temb, rotary_emb):
        import torch

        boylar = durum["boylar"]
        if boylar is None or temb.ndim != 4:
            return asil(hidden_states, encoder_hidden_states, temb, rotary_emb)
        # (1, parça, 1, C) x 6 -> her biri (1, parça, C)
        kay1, olc1, kapi1, kay2, olc2, kapi2 = (x.squeeze(2) for x in (self.scale_shift_table.unsqueeze(0) + temb.float()).chunk(6, dim=2))

        def ayarla(x, olcek, kayma):            # x * (1 + olcek) + kayma
            for p, o, k in zip(x.split(boylar, 1), (1 + olcek).split(1, 1), kayma.split(1, 1)):
                p.mul_(o).add_(k)
            return x

        def ekle(h, cikti, kapi):               # h + cikti * kapi
            y = cikti.to(torch.float32, copy=True)
            for p, k in zip(y.split(boylar, 1), kapi.split(1, 1)):
                p.mul_(k)
            return y.add_(h).type_as(h)

        n = ayarla(self.norm1(hidden_states.float()), olc1, kay1).type_as(hidden_states)
        hidden_states = ekle(hidden_states, self.attn1(n, None, None, rotary_emb), kapi1)
        n = self.norm2(hidden_states.float()).type_as(hidden_states)
        hidden_states = hidden_states + self.attn2(n, encoder_hidden_states, None, None)
        n = ayarla(self.norm3(hidden_states.float()), olc2, kay2).type_as(hidden_states)
        return ekle(hidden_states, self.ffn(n), kapi2)
    return ileri


def _tak(model) -> None:
    durum = {"boylar": None}
    gomucu = model.condition_embedder
    asil_gomucu = gomucu.forward

    def gom(self, timestep, *a, timestep_seq_len=None, **k):
        temb, proj, metin, resim = asil_gomucu(timestep, *a, timestep_seq_len=timestep_seq_len, **k)
        durum["boylar"] = None
        if timestep_seq_len is not None and proj.shape[0] == 1 and (oz := _ozetle(proj, timestep)):
            proj, durum["boylar"] = oz
        return temb, proj, metin, resim

    gomucu.forward = MethodType(gom, gomucu)
    for b in model.blocks:
        b.forward = MethodType(_blok_ileri(b.forward, durum), b)


def _sok(model) -> None:
    for m in (getattr(model, "condition_embedder", None), *getattr(model, "blocks", ())):
        getattr(m, "__dict__", {}).pop("forward", None)


def hizlandir(model) -> bool:
    """Modele takar ve küçük bir girdide eski yolla bit bit aynı olduğunu denetler. Değilse geri alır."""
    import torch

    try:
        agirlik = next(model.blocks.parameters())
        cihaz, tip = agirlik.device, model.dtype
        ur = torch.Generator("cpu").manual_seed(0)
        c = model.config
        x = torch.randn(1, c.in_channels, 3, 8, 8, generator=ur).to(cihaz, tip)
        metin = torch.randn(1, 512, c.text_dim, generator=ur).to(cihaz, tip)
        zaman = torch.full((1, 3 * 16), 937.0, device=cihaz)
        zaman[:, :16] = 0
        with torch.inference_mode():
            eski = model(x, zaman, metin, return_dict=False)[0]
            _tak(model)
            yeni = model(x, zaman, metin, return_dict=False)[0]
        if torch.isfinite(eski).all() and torch.equal(eski, yeni):
            return True
        sebep = "çıktı birebir aynı değil"
    except Exception as exc:            # hız eki hiçbir koşulda üretimi düşürmesin
        sebep = f"{type(exc).__name__}: {exc}"
    _sok(model)
    print(f"[otonom_render] UYARI: çizim hız eki kapalı, eski yol kullanılıyor ({sebep[:200]})", flush=True)
    return False
