"""Local read-only server. No cloud keys, command execution or paid actions."""
import json
from pathlib import Path
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Infragid")
catalog = json.loads(Path(__file__).with_name("catalog.json").read_text(encoding="utf-8"))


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
    extra = (catalog["ip"]["value"] + disk_gb*catalog["disk"]["value"])/730
    return {"profile": profile, "hours": hours, "disk_gb": disk_gb,
            "estimate_rub": round((price["value"]+extra)*hours, 2),
            "oldest_rate": min(p["checked"] for p in (price,catalog["ip"],catalog["disk"])),
            "limits": "Один запуск. Диск и IP только на время работы, без трафика и копий.",
            "source": "https://infragid.ru/ceny/"}


if __name__ == "__main__":
    mcp.run(transport="stdio")
