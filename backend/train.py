"""Entrena VeriScan con transfer learning (parte de los pesos de ImageNet).

Carpetas (puedes crear subcarpetas dentro, p. ej. por modelo o zona):
    data/original/...jpg      data/replica/...jpg
Uso:  python train.py [epocas]      -> guarda models/veriscan.pt (el mejor epoch)
"""
import os, sys

import torch
import torch.nn as nn
from PIL import Image
from torch.utils.data import DataLoader, Subset
from torchvision import datasets, models, transforms

from app.ml import VeriScanNet

EPOCAS = int(sys.argv[1]) if len(sys.argv) > 1 else 8
dev = "cuda" if torch.cuda.is_available() else "cpu"
norm = transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
t_train = transforms.Compose([
    transforms.RandomResizedCrop(224, scale=(0.6, 1)), transforms.RandomHorizontalFlip(),
    transforms.RandomRotation(15), transforms.ColorJitter(.3, .3, .3), transforms.ToTensor(), norm])
t_val = transforms.Compose([transforms.Resize((224, 224)), transforms.ToTensor(), norm])


def valido(p):
    try:
        Image.open(p).verify()
        return True
    except Exception:
        print("Imagen dañada, se omite:", p)
        return False


ok = {s[0] for s in datasets.ImageFolder("data").samples if valido(s[0])}


def cargar(t):
    ds = datasets.ImageFolder("data", transform=t)  # clases alfabéticas: original=0, replica=1
    ds.samples = [s for s in ds.samples if s[0] in ok]
    ds.targets = [s[1] for s in ds.samples]
    return ds


ds_tr, ds_va = cargar(t_train), cargar(t_val)
g = torch.Generator().manual_seed(42)
idx = torch.randperm(len(ds_tr), generator=g).tolist()
corte = int(len(idx) * 0.8)  # 80% entrena, 20% valida
tr = DataLoader(Subset(ds_tr, idx[:corte]), batch_size=16, shuffle=True)
va = DataLoader(Subset(ds_va, idx[corte:]), batch_size=32)
n_orig = sum(1 for i in idx[:corte] if ds_tr.targets[i] == 0)
n_rep = corte - n_orig
print(f"Entrenamiento: {n_orig} originales, {n_rep} réplicas | Validación: {len(idx) - corte} | Dispositivo: {dev}")
peso = {1: corte / (2 * max(n_orig, 1)), 0: corte / (2 * max(n_rep, 1))}  # equilibra clases (1 = original)

net = VeriScanNet()
try:
    w = models.mobilenet_v3_small(weights=models.MobileNet_V3_Small_Weights.DEFAULT)
    net.features.load_state_dict(w.features.state_dict())
except Exception as e:
    print("No se pudieron bajar los pesos de ImageNet, se entrena desde cero:", e)
net.to(dev)
opt = torch.optim.Adam(net.parameters(), 1e-4)
loss_fn = nn.BCELoss(reduction="none")
mejor = -1.0
os.makedirs("models", exist_ok=True)

for ep in range(EPOCAS):
    net.train()
    for x, y in tr:
        y = (1 - y).float().unsqueeze(1).to(dev)  # 1 = original
        w_ = torch.where(y == 1, peso[1], peso[0])
        loss = (loss_fn(net(x.to(dev)), y) * w_).mean()
        opt.zero_grad(); loss.backward(); opt.step()
    net.eval()
    tp = tn = fp = fn = 0
    with torch.no_grad():
        for x, y in va:
            p = (net(x.to(dev)).squeeze(1).cpu() >= .5).int()
            y = 1 - y  # 1 = original
            tp += ((p == 1) & (y == 1)).sum().item(); tn += ((p == 0) & (y == 0)).sum().item()
            fp += ((p == 1) & (y == 0)).sum().item(); fn += ((p == 0) & (y == 1)).sum().item()
    rec_o, rec_r = tp / max(tp + fn, 1), tn / max(tn + fp, 1)  # aciertos en originales / en réplicas
    bal = (rec_o + rec_r) / 2
    print(f"epoch {ep + 1}/{EPOCAS} | acierto originales {rec_o:.0%} | acierto réplicas {rec_r:.0%} | balanceado {bal:.0%}")
    if bal > mejor:
        mejor = bal
        torch.save(net.state_dict(), "models/veriscan.pt")

print(f"Listo. Mejor acierto balanceado en validación: {mejor:.0%} -> models/veriscan.pt")
print("Reinicia el backend para usar el modelo entrenado.")
