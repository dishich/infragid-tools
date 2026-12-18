"""Local read-only server. No cloud keys, command execution or paid actions."""
from decimal import Decimal, ROUND_HALF_UP
from mcp.server.fastmcp import FastMCP
from gpu import CATALOG, estimate_gpu

mcp = FastMCP("Infragid")
catalog = CATALOG


@mcp.tool()
def gpu_session(start: str, minutes: int, card: str = "l4") -> dict:
    """Estimate a single GPU rental from HH:MM and total minutes incl. setup.
    Use IDs e.g. l4, rtx4090-24, rtx4090-48, a100-80. Use card='list' for available IDs.
    """
    if card == "list":
        return {"cards": {key: row["name"] for key, row in catalog["gpu"].items()}}
    result = estimate_gpu(card, start, minutes)
    result["calculator"] = result["calculator"].replace("utm_source=github_gpu", "utm_source=github_mcp")
    return result


@mcp.tool()
def find_guide(words: str) -> list[dict]:
    """Find up to five Russian infrastructure guides by keywords, e.g. Minecraft, n8n, GPU."""
    terms = set(words.casefold().replace("ё", "е").split())
    if not terms:
        return []
    def score(row):
        text = (row["task"] + " " + row["profile"] + " " + row["url"].split("/")[-2]).casefold().replace("ё", "е")
        return sum(t in text for t in terms)
    hits = sorted((r for r in catalog["guides"] if score(r)), key=score, reverse=True)
    return hits[:5]


@mcp.tool()
def estimate(profile: str, hours: int, disk_gb: int) -> dict:
    """Estimate RUB for billed hours with disk and IPv4 retained only during use.
    Profiles: L4, 2-4, 2-8, 4-8, 4-32. Check dates and rates before ordering.
    """
    plans = catalog["profiles"]
    if profile not in plans or not 1 <= hours <= 730 or not 20 <= disk_gb <= 5000:
        raise ValueError("Check profile, hours (1–730) and disk_gb (20–5000)")
    price = plans[profile]
    def rub(row):
        return Decimal(str(row["value"]))
    extra = (rub(catalog["ip"]) + disk_gb * rub(catalog["disk"])) / 730
    amount = ((rub(price) + extra) * hours).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    return {"profile": profile, "hours": hours, "disk_gb": disk_gb,
            "estimate_rub": float(amount), "price_version": catalog["price_version"],
            "oldest_rate": min(p["checked"] for p in (price,catalog["ip"],catalog["disk"])),
            "limits": "Один запуск. Диск и IP только на время работы, без трафика и копий.",
            "source": "https://infragid.ru/ceny/"}


if __name__ == "__main__":
    mcp.run(transport="stdio")
