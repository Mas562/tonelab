#!/usr/bin/env python3
"""
ToneLab - Музыкальный конструктор
Точка входа в приложение
"""

import sys
import os

# Добавляем текущую директорию в путь для импортов
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    from tonelab_app import ToneLabApp
    print("Запуск ToneLab...")
    app = ToneLabApp()
    app.run()
except ImportError as e:
    print(f"Ошибка импорта: {e}")
    print("Убедитесь, что установлены все зависимости:")
    print("pip install customtkinter numpy sounddevice")
    input("Нажмите Enter для выхода...")
except Exception as e:
    print(f"Критическая ошибка: {e}")
    import traceback
    traceback.print_exc()
    input("Нажмите Enter для выхода...")