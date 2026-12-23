"""Real-ESRGAN (RRDBNet) ağı, yalnız torch ile. spandrel kurulu değilse ya da açılmıyorsa hd60 bunu kullanır:
aynı ağırlıkla çıktı spandrel'inkiyle bit bit aynıdır (tests/test_esrgan_ag.py)."""
import torch
from torch import nn
from torch.nn import functional as F


class _YogunBlok(nn.Module):
    def __init__(self, k=64, b=32):
        super().__init__()
        for i in range(5):
            setattr(self, f"conv{i + 1}", nn.Conv2d(k + i * b, b if i < 4 else k, 3, 1, 1))

    def forward(self, x):
        hepsi = [x]
        for i in range(1, 5):
            hepsi.append(F.leaky_relu(getattr(self, f"conv{i}")(torch.cat(hepsi, 1)), 0.2, inplace=True))
        return self.conv5(torch.cat(hepsi, 1)) * 0.2 + x


class _RRDB(nn.Module):
    def __init__(self):
        super().__init__()
        self.rdb1, self.rdb2, self.rdb3 = _YogunBlok(), _YogunBlok(), _YogunBlok()

    def forward(self, x):
        return self.rdb3(self.rdb2(self.rdb1(x))) * 0.2 + x


class RRDBNet(nn.Module):
    """x4plus: girdi doğrudan ağa girer. x2plus: girdi önce 2x2 piksel gruplarına katlanır (12 kanal)."""

    def __init__(self, giris=3, blok=23):
        super().__init__()
        self.katla = {3: 1, 12: 2}[giris]
        self.conv_first = nn.Conv2d(giris, 64, 3, 1, 1)
        self.body = nn.Sequential(*[_RRDB() for _ in range(blok)])
        for ad in ("conv_body", "conv_up1", "conv_up2", "conv_hr"):
            setattr(self, ad, nn.Conv2d(64, 64, 3, 1, 1))
        self.conv_last = nn.Conv2d(64, 3, 3, 1, 1)

    def forward(self, x):
        h, w = x.shape[-2:]
        if self.katla > 1:
            x = F.pad(x, (0, -w % self.katla, 0, -h % self.katla), mode="reflect")
            x = F.pixel_unshuffle(x, self.katla)
        x = self.conv_first(x)
        x = x + self.conv_body(self.body(x))
        for kat in (self.conv_up1, self.conv_up2):
            x = F.leaky_relu(kat(F.interpolate(x, scale_factor=2, mode="nearest")), 0.2, inplace=True)
        x = self.conv_last(F.leaky_relu(self.conv_hr(x), 0.2, inplace=True))
        olcek = 4 // self.katla
        return x[:, :, :h * olcek, :w * olcek]


def yukle(yol):
    """Ağırlığı eksiksiz yükler (strict): bozuk ya da yanlış dosya sessizce geçmez."""
    sd = torch.load(yol, map_location="cpu", weights_only=True)
    sd = sd.get("params_ema") or sd.get("params") or sd
    blok = 1 + max(int(k.split(".")[1]) for k in sd if k.startswith("body."))
    m = RRDBNet(sd["conv_first.weight"].shape[1], blok)
    m.load_state_dict(sd, strict=True)
    return m
