"""配對時間序列抽樣索引。"""

import numpy as np


def paired_indices(rng, n, draws, block, method):
    if not 1 <= block <= n:
        raise ValueError("區塊長度超出樣本範圍")
    if method == "circular":
        starts = rng.integers(0, n, (draws, -(-n // block), 1))
        return ((starts + np.arange(block)) % n).reshape(draws, -1)[:, :n]
    if method != "stationary":
        raise ValueError(f"不支援的抽樣方式：{method}")
    indices = rng.integers(0, n, (draws, n))
    restart = rng.random((draws, n)) < 1 / block
    for column in range(1, n):
        indices[:, column] = np.where(restart[:, column], indices[:, column],
                                      (indices[:, column - 1] + 1) % n)
    return indices
