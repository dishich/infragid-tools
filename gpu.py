"""Сравнение цены одной сессии GPU. Читает только соседний catalog.json."""
import argparse
import json
import re
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

CATALOG = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))
BASE = "https://infragid.ru/arenda-gpu-dlya-nejroseti/?utm_source=github_gpu"


def estimate_gpu(card: str, start: str, minutes: int) -> dict:
    """Смета в рублях для одного запуска, включая загрузку и сохранение результата."""
    if card not in CATALOG["gpu"]:
        raise ValueError("Нет карты. Доступны " + ", ".join(CATALOG["gpu"]))
    if not re.fullmatch(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]", start):
        raise ValueError("Укажите начало в формате ЧЧ:ММ, от 00:00 до 23:59")
    if type(minutes) is not int or not 1 <= minutes <= 7 * 1440:
        raise ValueError("Укажите продолжительность от 1 до 10 080 минут")
    # Оплачивается каждый затронутый час. Ровно в :00 следующий ещё не начат.
    hours = (int(start[-2:]) + minutes + 59) // 60
    aligned = (minutes + 59) // 60
    gpu = CATALOG["gpu"][card]
    prices = (gpu["rate"], CATALOG["disk"], CATALOG["ip"])
    server, disk, ip = [Decimal(str(r["value"])) for r in prices]
    hourly = server + (100 * disk + ip) / 730
    def cost(count):
        return float((count * hourly).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    link = (f"{BASE}#trial={card}&hours={hours}" if hours in CATALOG["trial_hours"]
            else f"https://infragid.ru/ceny/?utm_source=github_gpu#gpu-cloud-{card}-hour")
    return {"card": gpu["name"], "pool": gpu["pool"], "basis": gpu["basis"],
            "billed_hours": hours, "estimate_rub": cost(hours),
            "aligned_hours": aligned, "aligned_rub": cost(aligned),
            "oldest_rate": min(p["checked"] for p in prices),
            "limits": "SSD 100 ГБ и IP по ставкам ru-6a только на время сессии. Без копий и доплат за трафик.",
            "calculator": link, "source": gpu["rate"]["source"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--start", default="18:50", help="время создания сервера, ЧЧ:ММ")
    parser.add_argument("--minutes", type=int, default=20, help="всё время до удаления, включая настройку")
    parser.add_argument("--card", choices=CATALOG["gpu"], help="по умолчанию сравнить все карты")
    parser.add_argument("--json", action="store_true", help="вывести список смет в JSON")
    args = parser.parse_args()
    cards = [args.card] if args.card else CATALOG["gpu"]
    try:
        rows = sorted((estimate_gpu(c, args.start, args.minutes) for c in cards),
                      key=lambda r: r["estimate_rub"])
    except ValueError as exc:
        parser.error(str(exc))
    if args.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    first = rows[0]
    print(f"Старт в {args.start}, длительность {args.minutes} мин. Оплата за {first['billed_hours']} ч.")
    print(f"Если начать ровно в начале часа, оплата за {first['aligned_hours']} ч.")
    print(first["limits"])
    for row in rows:
        print(f"{row['card']} · {row['pool']} · ≈ {row['estimate_rub']:.2f} ₽ "
              f"(с начала часа ≈ {row['aligned_rub']:.2f} ₽) · {row['basis']} · {row['oldest_rate']}")
    print("Указана самая ранняя дата проверки ставок. Сверьте цену и наличие перед заказом.")
    print("Расчёт и условия", first["calculator"] if args.card else BASE + "#trial-title")


if __name__ == "__main__":
    main()
