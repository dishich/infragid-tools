"""Локальная проверка смет. Запуск: python3 -m unittest test_gpu."""
import unittest
from decimal import Decimal, ROUND_HALF_UP
from urllib.parse import urlsplit

from gpu import CATALOG, estimate_gpu


class GpuSessionTest(unittest.TestCase):
    def test_calendar_hours(self):
        for start, minutes, billed, aligned in [
            ("18:50", 10, 1, 1), ("18:50", 11, 2, 1), ("19:05", 20, 1, 1),
            ("23:59", 1, 1, 1), ("23:59", 2, 2, 1), ("23:40", 90, 3, 2),
            ("00:00", 60, 1, 1), ("00:00", 61, 2, 2), ("00:01", 10080, 169, 168),
        ]:
            with self.subTest(start=start, minutes=minutes):
                row = estimate_gpu("l4", start, minutes)
                self.assertEqual((row["billed_hours"], row["aligned_hours"]), (billed, aligned))
                self.assertEqual(row["aligned_rub"], estimate_gpu("l4", "00:00", minutes)["estimate_rub"])
                if billed > aligned:
                    self.assertGreater(row["estimate_rub"], row["aligned_rub"])

    def test_invalid_inputs(self):
        for time in ("", "9:05", "24:00", "12:60", "00:00:00", "18:50 "):
            with self.subTest(time=time), self.assertRaises(ValueError):
                estimate_gpu("l4", time, 20)
        for minutes in (-1, 0, 10081, True, 20.0, "20"):
            with self.subTest(minutes=minutes), self.assertRaises(ValueError):
                estimate_gpu("l4", "00:00", minutes)
        with self.assertRaises(ValueError):
            estimate_gpu("rtx4090", "00:00", 20)

    def test_unlisted_duration_links_to_the_exact_rate(self):
        # Неделя с 00:01 захватывает 169 часов, за пределами списка калькулятора.
        for key in CATALOG["gpu"]:
            with self.subTest(card=key):
                row = estimate_gpu(key, "00:01", 10080)
                self.assertEqual(row["calculator"],
                                 f"https://infragid.ru/ceny/?utm_source=github_gpu#gpu-cloud-{key}-hour")

    def test_catalog_costs_and_links(self):
        self.assertTrue(CATALOG["trial_hours"])
        for gb in (24, 48):
            row = estimate_gpu(f"rtx4090-{gb}", "18:50", 20)
            self.assertEqual(row["card"], f"RTX 4090 {gb} ГБ")
        disk, ip = CATALOG["disk"], CATALOG["ip"]
        monthly = 100 * Decimal(str(disk["value"])) + Decimal(str(ip["value"]))
        for key, card in CATALOG["gpu"].items():
            rate = card["rate"]
            self.assertEqual(rate["unit"], "₽/час")
            for hours in CATALOG["trial_hours"]:
                with self.subTest(card=key, hours=hours):
                    row = estimate_gpu(key, "00:00", hours * 60)
                    total = Decimal(str(rate["value"])) * hours + monthly * hours / 730
                    self.assertEqual(Decimal(str(row["estimate_rub"])), total.quantize(Decimal(".01"), ROUND_HALF_UP))
                    self.assertEqual((row["card"], row["pool"], row["basis"]),
                                     (card["name"], card["pool"], card["basis"]))
                    self.assertEqual(row["oldest_rate"], min(p["checked"] for p in (rate, disk, ip)))
                    self.assertEqual(row["source"], rate["source"])
                    link = urlsplit(row["calculator"])
                    self.assertEqual((link.scheme, link.netloc, link.path),
                                     ("https", "infragid.ru", "/arenda-gpu-dlya-nejroseti/"))
                    self.assertEqual(link.fragment, f"trial={key}&hours={hours}")


if __name__ == "__main__":
    unittest.main()
