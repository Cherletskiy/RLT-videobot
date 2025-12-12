import sys
from pathlib import Path

import pytest

# Автоматически добавляем корень проекта в sys.path для всех тестов
sys.path.insert(0, str(Path(__file__).parent.parent))
