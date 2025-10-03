#!/bin/bash

# Video Intelligence Dashboard Başlatıcısı
echo "🎬 Video Intelligence Dashboard Başlatılıyor..."

# Python sanal ortamı aktifleştir
if [ -d ".venv" ]; then
    echo "📦 .venv sanal ortamı aktifleştiriliyor..."
    source .venv/bin/activate
elif [ -d "venv" ]; then
    echo "📦 venv sanal ortamı aktifleştiriliyor..."
    source venv/bin/activate
else
    echo "⚠️  Sanal ortam bulunamadı, sistem Python'u kullanılıyor..."
fi

# Gerekli paketlerin kurulu olup olmadığını kontrol et
echo "📋 Gerekli paketler kontrol ediliyor..."
pip install -r requirements.txt

# Dashboard'u başlat
echo "🚀 Dashboard başlatılıyor..."
echo "Dashboard URL: http://localhost:8501"
echo "Çıkmak için Ctrl+C tuşlarına basın"
echo ""

# Python executable path'i kontrol et
if [ -d ".venv" ]; then
    .venv/bin/python -m streamlit run dashboard.py --server.port=8501 --server.address=localhost
else
    streamlit run dashboard.py --server.port=8501 --server.address=localhost
fi