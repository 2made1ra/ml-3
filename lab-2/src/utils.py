import os
import random

import numpy as np
import torch  # усложнение: загружаем до LightGBM, иначе на Mac не находится libomp.dylib


def is_smoke() -> bool:
    """SMOKE=1 — быстрый прогон для проверки, что пайплайн не падает."""
    return os.environ.get("SMOKE", "0") == "1"


def get_device() -> torch.device:
    """Лучшее доступное устройство: cuda, затем mps, затем cpu."""
    if torch.cuda.is_available():
        return torch.device("cuda")
    if torch.backends.mps.is_available():
        return torch.device("mps")
    return torch.device("cpu")


def seed_everything(seed: int) -> None:
    """Фиксирует сиды random, numpy и torch."""
    random.seed(seed)
    np.random.seed(seed)  # noqa: NPY002 — глобальный сид для сторонних библиотек
    torch.manual_seed(seed)
    if torch.cuda.is_available():
        torch.cuda.manual_seed_all(seed)
