from datetime import datetime
from typing import Any
import pytz
from alkoteka.config import AlkotekaConfig

MOSCOW_TZ = pytz.timezone("Europe/Moscow")
CONFIG = AlkotekaConfig()


class ProductParser:
    """Преобразование json респонс API в карточку товара"""

    def __init__(self, config: AlkotekaConfig | None = None):
        self._config = config or CONFIG

    def parse(self, raw: dict, _slug: str, url: str) -> dict[str, Any]:
        
        r = raw.get("results") or raw
        return {
            "timestamp": datetime.now(MOSCOW_TZ).strftime("%Y-%m-%d %H:%M:%S"),
            "RPC": str(r.get("vendor_code") or r.get("uuid") or ""),
            "url": url,
            "title": self._build_title(r),
            "marketing_tags": self._build_marketing_tags(r),
            "brand": self._extract_brand(r),
            "section": self._build_section(r),
            "price_data": self._build_price_data(r),
            "stock": self._build_stock(r),
            "assets": self._build_assets(r),
            "metadata": self._build_metadata(r),
            "variants": int(r.get("variants") or 1),
        }

    def _build_title(self, r: dict) -> str:
        name = r.get("name") or ""
        sub = r.get("subname")
        if sub and sub.lower() not in name.lower():
            return f"{name}, {sub}"
        return name

    def _build_price_data(self, r: dict) -> dict:
        price = float(r.get("price") or 0)
        prev = r.get("prev_price")
        original = float(prev or price)
        sale_tag = ""
        if prev is not None and prev > price and prev > 0:
            sale_tag = f"Скидка {round((1 - price / prev) * 100)}%"
        return {"current": price, "original": original, "sale_tag": sale_tag}

    def _build_stock(self, r: dict) -> dict:
        return {
            "in_stock": bool(r.get("available", True)),
            "count": int(r.get("quantity_total") or r.get("warehouse_quantity_total") or 0),
        }

    def _build_assets(self, r: dict) -> dict:
        img = r.get("image_url") or ""
        return {
            "main_image": img,
            "set_images": [img] if img else [],
            "view360": [],
            "video": [],
        }

    def _extract_brand(self, r: dict) -> str:
        for b in r.get("description_blocks") or []:
            if b.get("code") == "brend" and b.get("values"):
                return (b["values"][0].get("name") or "").strip()
        return ""

    def _build_section(self, r: dict) -> list[str]:
        cat = r.get("category") or {}
        section = []
        if cat.get("parent", {}).get("name"):
            section.append(cat["parent"]["name"])
        if cat.get("name"):
            section.append(cat["name"])
        return section

    def _build_marketing_tags(self, r: dict) -> list[str]:
        tags = []
        if r.get("new"):
            tags.append("Новинка")
        if r.get("gift_package"):
            tags.append("Подарок")
        prev = r.get("prev_price")
        if prev is not None and prev > r.get("price", 0):
            tags.append("Акция")
        return tags

    def _build_metadata(self, r: dict) -> dict:
        meta = {}
        if r.get("vendor_code"):
            meta["Артикул"] = str(r["vendor_code"])
        if r.get("country_name"):
            meta["Страна производитель"] = r["country_name"]

        blocks = r.get("description_blocks") or []
        texts = r.get("text_blocks") or []
        for b in blocks:
            title = b.get("title") or ""
            t, vals = b.get("type", ""), b.get("values") or []
            if t == "select" and vals:
                names = []
                for v in vals:
                    n = v.get("name") if isinstance(v, dict) else v
                    if n is not None and n != "":
                        names.append(str(n))
                if title and names:
                    meta[title] = ", ".join(names)
            elif t == "range":
                mn, mx, u = b.get("min"), b.get("max"), (b.get("unit") or "").strip()
                if mn is not None and mx is not None:
                    meta[title] = f"{mn}{u}" if mn == mx else f"{mn}–{mx}{u}"

        desc = "\n".join(str(t.get("content", "")) for t in texts if t.get("type") == "description")
        meta["__description"] = desc
        return meta


def to_product_url(slug: str, cat_slug: str = "") -> str:
    """URL товара"""
    base = CONFIG.product_base
    return f"{base}/{cat_slug}/{slug}" if cat_slug else f"{base}/{slug}"
