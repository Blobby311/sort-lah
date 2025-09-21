#!/usr/bin/env python3
"""
Simple Under Armour Training Script
Trains a model to recognize Under Armour vs other brands
"""

import os
import sys
from pathlib import Path
import torch
import torch.nn as nn
import torch.optim as optim
from torchvision import datasets, transforms, models
from torch.utils.data import DataLoader
import time

# Add the under_armour_project_integration to Python path
project_root = Path(__file__).parent
ua_project_path = project_root / "under_armour_project_integration"
sys.path.insert(0, str(ua_project_path / "src"))

def train_under_armour_model():
    """Train a simple Under Armour classifier"""
    
    # Set up paths
    data_root = ua_project_path / "data" / "brand"
    models_dir = ua_project_path / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    
    print(f"📁 Data directory: {data_root}")
    print(f"📁 Models directory: {models_dir}")
    
    # Check if data exists
    if not (data_root / "under_armour").exists():
        print("❌ No under_armour folder found!")
        return
    if not (data_root / "not_under_armour").exists():
        print("❌ No not_under_armour folder found!")
        return
    
    # Count images
    ua_count = len(list((data_root / "under_armour").glob("*.jpg"))) + len(list((data_root / "under_armour").glob("*.png")))
    not_ua_count = len(list((data_root / "not_under_armour").glob("*.jpg"))) + len(list((data_root / "not_under_armour").glob("*.png")))
    
    print(f"📊 Found {ua_count} Under Armour images")
    print(f"📊 Found {not_ua_count} non-Under Armour images")
    
    if ua_count == 0 or not_ua_count == 0:
        print("❌ Need both Under Armour and non-Under Armour images!")
        return
    
    # Set up device
    device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
    print(f"🖥️  Using device: {device}")
    
    # Data transforms
    train_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.RandomHorizontalFlip(),
        transforms.RandomRotation(10),
        transforms.ColorJitter(brightness=0.2, contrast=0.2),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    val_transform = transforms.Compose([
        transforms.Resize((224, 224)),
        transforms.ToTensor(),
        transforms.Normalize([0.485, 0.456, 0.406], [0.229, 0.224, 0.225])
    ])
    
    # Load datasets
    print("📂 Loading datasets...")
    train_dataset = datasets.ImageFolder(str(data_root), transform=train_transform)
    
    # Split into train/val (80/20)
    train_size = int(0.8 * len(train_dataset))
    val_size = len(train_dataset) - train_size
    train_dataset, val_dataset = torch.utils.data.random_split(train_dataset, [train_size, val_size])
    
    # Apply validation transform to val dataset
    val_dataset.dataset.transform = val_transform
    
    # Create data loaders
    train_loader = DataLoader(train_dataset, batch_size=16, shuffle=True, num_workers=2)
    val_loader = DataLoader(val_dataset, batch_size=16, shuffle=False, num_workers=2)
    
    print(f"📊 Training samples: {len(train_dataset)}")
    print(f"📊 Validation samples: {len(val_dataset)}")
    
    # Create model
    print("🤖 Creating model...")
    model = models.resnet18(pretrained=True)
    model.fc = nn.Linear(model.fc.in_features, 2)  # 2 classes: under_armour, not_under_armour
    model = model.to(device)
    
    # Loss and optimizer
    criterion = nn.CrossEntropyLoss()
    optimizer = optim.Adam(model.parameters(), lr=0.001)
    scheduler = optim.StepLR(optimizer, step_size=7, gamma=0.1)
    
    # Training loop
    print("🚀 Starting training...")
    best_val_acc = 0.0
    best_model_state = None
    
    for epoch in range(10):  # Train for 10 epochs
        # Training phase
        model.train()
        train_loss = 0.0
        train_correct = 0
        train_total = 0
        
        for images, labels in train_loader:
            images, labels = images.to(device), labels.to(device)
            
            optimizer.zero_grad()
            outputs = model(images)
            loss = criterion(outputs, labels)
            loss.backward()
            optimizer.step()
            
            train_loss += loss.item()
            _, predicted = torch.max(outputs.data, 1)
            train_total += labels.size(0)
            train_correct += (predicted == labels).sum().item()
        
        # Validation phase
        model.eval()
        val_loss = 0.0
        val_correct = 0
        val_total = 0
        
        with torch.no_grad():
            for images, labels in val_loader:
                images, labels = images.to(device), labels.to(device)
                outputs = model(images)
                loss = criterion(outputs, labels)
                
                val_loss += loss.item()
                _, predicted = torch.max(outputs.data, 1)
                val_total += labels.size(0)
                val_correct += (predicted == labels).sum().item()
        
        # Calculate accuracies
        train_acc = 100 * train_correct / train_total
        val_acc = 100 * val_correct / val_total
        
        print(f"Epoch {epoch+1}/10: Train Loss: {train_loss/len(train_loader):.4f}, Train Acc: {train_acc:.2f}%, Val Loss: {val_loss/len(val_loader):.4f}, Val Acc: {val_acc:.2f}%")
        
        # Save best model
        if val_acc > best_val_acc:
            best_val_acc = val_acc
            best_model_state = model.state_dict().copy()
        
        scheduler.step()
    
    # Save the best model
    if best_model_state is not None:
        model_path = models_dir / "under_armour_classifier.pth"
        torch.save({
            'model_state_dict': best_model_state,
            'classes': ['not_under_armour', 'under_armour'],
            'best_val_acc': best_val_acc
        }, model_path)
        print(f"✅ Model saved to {model_path}")
        print(f"🎯 Best validation accuracy: {best_val_acc:.2f}%")
    else:
        print("❌ No model saved - training failed")

if __name__ == "__main__":
    train_under_armour_model()
