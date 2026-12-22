import unittest

from app.agent.output_filter import TechnicalIdFilter

ID = "0d78b838-df45-5f67-a9e3-14bf93ec0748"

CASES = {
    f"Калатея ({ID}): полить": "Калатея: полить",
    f"Калатея (id: {ID}) сохнет": "Калатея сохнет",
    f"Калатея (`plant_id`: `{ID}`)": "Калатея",
    f"Калатея ({ID}, просрочено 3 дня)": "Калатея (просрочено 3 дня)",
    f"Калатея (просрочено 3 дня, task_id: {ID})": "Калатея (просрочено 3 дня)",
    f"- {ID} — Калатея\n- {ID}: Хойя\n": "- Калатея\n- Хойя\n",
    f"Калатея — {ID}\nХойя, ID растения: {ID}\n": "Калатея\nХойя\n",
    f"Растение {ID.upper()} полито.": "Растение полито.",
    f"**Калатея** [{ID}]": "**Калатея**",
    "Задача (task_id) отмечена": "Задача отмечена",
}

UNCHANGED = [
    "Полейте 12-14 раз (по 200 мл): это важно — корни сохнут, id-шник не нужен.",
    f"Источник: https://example.org/plants/{ID}/care",
    f"[Уход](https://example.org/care?plant_id={ID})",
    "Источник: https://www.rhs.org.uk/plants/calathea",
    "",
]


def stream(text: str, size: int) -> str:
    f = TechnicalIdFilter()
    return "".join(f.feed(text[i:i + size]) for i in range(0, len(text), size)) + f.flush()


class TechnicalIdFilterTest(unittest.TestCase):
    def test_removes_ids_for_any_chunking(self):
        pad = "Обычный текст про полив и свет. " * 8
        for source, expected in CASES.items():
            for size in (1, 2, 7, 36, 1000):
                with self.subTest(source=source, size=size):
                    self.assertEqual(stream(source, size), expected)
                    self.assertEqual(stream(pad + "\n" + source + "\n" + pad, size),
                                     pad + "\n" + expected + "\n" + pad)

    def test_keeps_ordinary_text_and_links(self):
        for source in UNCHANGED:
            for size in (1, 7, 1000):
                with self.subTest(source=source, size=size):
                    self.assertEqual(stream(source, size), source)
                    self.assertEqual(stream(source + " " + "текст " * 60, size), source + " " + "текст " * 60)

    def test_streams_before_the_end(self):
        self.assertTrue(TechnicalIdFilter().feed("Обычный текст. " * 20))


if __name__ == "__main__":
    unittest.main()
