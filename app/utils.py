import io
import math

from PIL import Image


def is_valid_image(file_image_bytes):
    try:
        Image.open(io.BytesIO(file_image_bytes)).verify()
        return True
    except (ValueError, OSError):
        return False


def cosine_similarity(a: list[float], b: list[float]) -> float:
    dot = 0
    sum_squared_a = 0
    sum_squared_b = 0

    for num_a, num_b in zip(a, b):
        dot += num_a * num_b
        sum_squared_a += num_a * num_a
        sum_squared_b += num_b * num_b

    norm_a = math.sqrt(sum_squared_a)
    norm_b = math.sqrt(sum_squared_b)

    if norm_a == 0 or norm_b == 0:
        return 0

    return dot / (norm_a * norm_b)
