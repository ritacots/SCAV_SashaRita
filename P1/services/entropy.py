"""Zigzag scan and run-length encoding (S1 exercises 5 and 7)."""
from itertools import groupby


def zigzag(matrix):
    """Read an 8x8 block in zigzag order and return a list of 64 values."""
    result = []
    for s in range(15):  # 15 anti-diagonals in an 8x8 block
        for i in range(8):
            j = s - i
            if 0 <= j < 8:
                # Even diagonals go up-right, odd diagonals go down-left
                if s % 2 == 0:
                    result.append(matrix[j][i])
                else:
                    result.append(matrix[i][j])
    return result


def inverse_zigzag(values):
    """Rebuild the 8x8 block from a list of 64 values in zigzag order."""
    matrix = [[0 for _ in range(8)] for _ in range(8)]
    k = 0
    for s in range(15):
        for i in range(8):
            j = s - i
            if 0 <= j < 8:
                if s % 2 == 0:
                    matrix[j][i] = values[k]
                else:
                    matrix[i][j] = values[k]
                k += 1
    return matrix


def rle(values):
    """Run-length encode a list into (value, count) pairs."""
    return [(value, len(list(group))) for value, group in groupby(values)]


def inverse_rle(runs):
    """Expand (value, count) pairs back into the original list."""
    result = []
    for value, count in runs:
        result.extend([value] * count)
    return result
