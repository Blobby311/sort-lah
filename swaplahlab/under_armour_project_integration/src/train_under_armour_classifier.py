import os
from pathlib import Path
import time
import copy
from typing import Tuple

import torch
import torch.nn as nn
import torch.optim as optim
from torch.optim.lr_scheduler import CosineAnnealingLR
from torchvision import datasets, transforms, models
from collections import Counter
import numpy as np


PROJECT_ROOT = Path(__file__).resolve().parents[1]
DATA_ROOT = Path(os.getenv('UA_DATA_DIR', PROJECT_ROOT / 'data'))
MODELS_DIR = Path(os.getenv('UA_MODELS_DIR', PROJECT_ROOT / 'models'))
MODELS_DIR.mkdir(parents=True, exist_ok=True)


def get_datasets(data_root: Path) -> Tuple[torch.utils.data.Dataset, torch.utils.data.Dataset, list]:
    """
    Expected directory structure:
      data_root/
        brand/
          under_armour/
          not_under_armour/
    """
    brand_root = data_root / 'brand'
    if not brand_root.is_dir():
        raise FileNotFoundError(
            f"Expected folder not found: {brand_root}\n\nCreate folders:\n  {brand_root/'under_armour'}\n  {brand_root/'not_under_armour'}\nAnd place your images accordingly."
        )

    transform_train = transforms.Compose([
        transforms.RandomResizedCrop(224, scale=(0.7, 1.0), ratio=(0.8, 1.2)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2, saturation=0.2, hue=0.1),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    transform_val = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])

    dataset = datasets.ImageFolder(str(brand_root), transform=transform_train)
    classes = dataset.classes

    val_ratio = 0.2
    val_size = int(len(dataset) * val_ratio)
    train_size = len(dataset) - val_size
    train_dataset, val_dataset = torch.utils.data.random_split(dataset, [train_size, val_size])

    # Ensure deterministic transform on val
    val_dataset.dataset.transform = transform_val

    return train_dataset, val_dataset, classes


def train():
    train_dataset, val_dataset, classes = get_datasets(DATA_ROOT)

    batch_size = 16
    num_workers = 0  # Windows-safe
    train_loader = torch.utils.data.DataLoader(train_dataset, batch_size=batch_size, shuffle=True, num_workers=num_workers, pin_memory=True)
    val_loader = torch.utils.data.DataLoader(val_dataset, batch_size=batch_size, shuffle=False, num_workers=num_workers, pin_memory=True)

    all_targets = [label for _, label in train_dataset]
    name_counts = Counter(all_targets)
    print("Class index distribution (train):", name_counts)
    print("Classes:", classes)

    model = models.resnet18(weights=models.ResNet18_Weights.DEFAULT)
    model.fc = nn.Linear(model.fc.in_features, len(classes))

    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    model = model.to(device)

    idx_counts = np.zeros(len(classes), dtype=np.float32)
    for _, idx in train_dataset:
        idx_counts[idx] += 1
    class_weights = torch.tensor([1.0 / max(1.0, idx_counts[i]) for i in range(len(classes))], dtype=torch.float32, device=device)

    criterion = nn.CrossEntropyLoss(weight=class_weights)

    def set_requires_grad(module, requires_grad):
        for p in module.parameters():
            p.requires_grad = requires_grad

    set_requires_grad(model, False)
    set_requires_grad(model.fc, True)
    optimizer = optim.Adam(filter(lambda p: p.requires_grad, model.parameters()), lr=1e-3)
    scheduler = CosineAnnealingLR(optimizer, T_max=5)

    scaler = torch.amp.GradScaler(enabled=(device.type == 'cuda'))

    def run_epoch(model_local, loader, train_mode: bool):
        if train_mode:
            model_local.train()
        else:
            model_local.eval()
        run_loss = 0.0
        correct = 0
        total = 0
        with torch.set_grad_enabled(train_mode):
            for images, labels in loader:
                images, labels = images.to(device), labels.to(device)
                optimizer.zero_grad(set_to_none=True)
                with torch.amp.autocast(device_type=device.type, enabled=(device.type == 'cuda')):
                    outputs = model_local(images)
                    loss = criterion(outputs, labels)
                if train_mode:
                    scaler.scale(loss).backward()
                    scaler.step(optimizer)
                    scaler.update()
                run_loss += loss.item() * images.size(0)
                with torch.no_grad():
                    preds = outputs.argmax(dim=1)
                    correct += (preds == labels).sum().item()
                    total += labels.size(0)
        return run_loss / max(1, len(loader.dataset)), correct / max(1, total)

    best_val_acc = 0.0
    best_state = None

    for epoch in range(5):
        tr_loss, tr_acc = run_epoch(model, train_loader, True)
        va_loss, va_acc = run_epoch(model, val_loader, False)
        scheduler.step()
        print(f"Phase1 Epoch {epoch+1}/5 | train_loss {tr_loss:.4f} acc {tr_acc:.4f} | val_loss {va_loss:.4f} acc {va_acc:.4f}")
        if va_acc > best_val_acc:
            best_val_acc = va_acc
            best_state = copy.deepcopy(model.state_dict())

    set_requires_grad(model, True)
    optimizer = optim.Adam(model.parameters(), lr=1e-4)
    scheduler = CosineAnnealingLR(optimizer, T_max=20)

    patience = 7
    no_improve = 0
    for epoch in range(20):
        tr_loss, tr_acc = run_epoch(model, train_loader, True)
        va_loss, va_acc = run_epoch(model, val_loader, False)
        scheduler.step()
        print(f"Phase2 Epoch {epoch+1}/20 | train_loss {tr_loss:.4f} acc {tr_acc:.4f} | val_loss {va_loss:.4f} acc {va_acc:.4f}")
        if va_acc > best_val_acc + 1e-4:
            best_val_acc = va_acc
            best_state = copy.deepcopy(model.state_dict())
            no_improve = 0
            print(f"New best val acc: {best_val_acc:.4f}")
        else:
            no_improve += 1
            print(f"No improvement for {no_improve} epoch(s)")
            if no_improve >= patience:
                print('Early stopping triggered.')
                break

    if best_state is not None:
        model.load_state_dict(best_state)

    save_path = MODELS_DIR / 'under_armour_classifier.pth'
    torch.save({
        'model_state_dict': model.state_dict(),
        'classes': classes,
        'best_val_acc': best_val_acc,
        'timestamp': time.strftime('%Y-%m-%d %H:%M:%S')
    }, str(save_path))
    print(f"Saved brand classifier to {save_path}")


if __name__ == '__main__':
    try:
        import multiprocessing as mp
        mp.set_start_method('spawn', force=True)
    except RuntimeError:
        pass
    train()
