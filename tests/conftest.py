import pytest
import sys
from pathlib import Path


# Автоматически добавляем корень проекта в sys.path для всех тестов
sys.path.insert(0, str(Path(__file__).parent.parent))