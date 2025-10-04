import argparse
import pandas as pd
import numpy as np
from typing import Dict, Optional

# ----------------------------
# Config / Sabitler
# ----------------------------
DOMAINS = ["enuygun_flight", "enuygun_hotel", "enuygun_car_rental", "enuygun_bus", "wingie_flight"]
DOMAIN_CAPS = {"enuygun_flight": 15, "enuygun_hotel": 20, "enuygun_car_rental": 15, "enuygun_bus": 10, "wingie_flight": 15}

# Makro segment → indirim bantları (yüzde) - Updated based on your analysis
SEGMENT_DISCOUNT_RANGES = {
    "AT_RISK_CUSTOMERS": (10, 15),          # düşük değer, yüksek churn, fiyat duyarlı
    "HIGH_VALUE_CUSTOMERS": (5, 8),         # yüksek değer, düşük churn, sadık
    "STANDARD_CUSTOMERS": (5, 10),          # orta her şey
    "PRICE_SENSITIVE_CUSTOMERS": (12, 18),  # agresif indirim gerekir
    "PREMIUM_CUSTOMERS": (5, 8),            # nadir ama yüksek sepet; abartma
}

# ----------------------------
# Yardımcılar
# ----------------------------
def _choose_id_col(df: pd.DataFrame) -> str:
    return "user_id" if "user_id" in df.columns else "email_hash"

def _to_dt(series):
    return pd.to_datetime(series, errors="coerce")

def _most_recent(df: pd.DataFrame, id_col: str, time_col: str, value_col: str) -> pd.Series:
    idx = df.groupby(id_col)[time_col].idxmax()
    out = df.loc[idx, [id_col, value_col]].dropna(subset=[id_col])
    return out.set_index(id_col)[value_col]

def _top_by_count(df: pd.DataFrame, id_col: str, value_col: str) -> pd.Series:
    # En sık görülen value_col değerini getirir
    tmp = (
        df.groupby([id_col, value_col]).size()
        .reset_index(name="cnt")
        .sort_values(["cnt"], ascending=False)
        .drop_duplicates(subset=[id_col])
    )
    return tmp.set_index(id_col)[value_col]

def _domain_flags(domains_set: Optional[set]) -> Dict[str, bool]:
    s = domains_set if isinstance(domains_set, set) else set()
    return {f"has_{d}": (d in s) for d in DOMAINS}

def _clip_by_domain_cap(domain: str, pct: float) -> int:
    cap = DOMAIN_CAPS.get(domain, 20)
    return int(min(max(round(pct), 0), cap))

def _pick_discount(seg: str,
                   churn_score: float = None,
                   price_sens: float = None) -> int:
    """
    Segment bandından bir yüzde seç. Churn ve fiyat duyarlılığı yüksekse bandın üstlerine,
    aksi halde ortalarına yakın seçer.
    """
    low, high = SEGMENT_DISCOUNT_RANGES.get(seg, (5, 10))
    if churn_score is None and price_sens is None:
        return int(round((low + high) / 2))
    score = 0.0
    if churn_score is not None:
        score += (churn_score - 0.5)  # -0.5..+0.5
    if price_sens is not None:
        score += (price_sens - 0.5)
    score = max(min(score, 0.5), -0.5)  # clamp
    # score ↑ ise üst banda yaklaş
    pct = low + (high - low) * (0.5 + score)
    return int(round(pct))

def _infer_macro_segment(row: pd.Series) -> str:
    """
    Eğer structured CSV'de 'segment' kolonu yoksa, skorlarla yaklaşık segment atar.
    (Hackathon için pratik kural tabanlı eşikleme)
    """
    seg = row.get("segment")  # Your data uses "segment" not "macro_segment"
    if pd.notna(seg):
        return str(seg)

    churn = float(row.get("churn_score", 0.5))
    value = float(row.get("value_score", 0.5))
    activity = float(row.get("activity_score", 0.5))
    price_sens = float(row.get("price_sensitivity", 0.5))  # Your data uses "price_sensitivity" not "price_sensitivity_score"

    if value < 0.4 and churn > 0.7 and price_sens > 0.6 and activity < 0.4:
        return "AT_RISK_CUSTOMERS"
    if value > 0.7 and churn < 0.4 and activity > 0.6:
        return "HIGH_VALUE_CUSTOMERS"
    if value < 0.45 and churn >= 0.5 and price_sens >= 0.65:
        return "PRICE_SENSITIVE_CUSTOMERS"
    if value > 0.7 and activity < 0.5 and churn >= 0.4:
        return "PREMIUM_CUSTOMERS"
    return "STANDARD_CUSTOMERS"

def _decide_target_domain_city(u: pd.Series,
                               reserved_recent: Optional[pd.Series]) -> Dict[str, Optional[str]]:
    """
    Basit, açıklanabilir domain/destinasyon kararı:
    1) Son 7 günde reserved varsa → aynı domain + city (tamamlama teşviki)
    2) Flight var & Hotel yok → cross-sell hotel (city = last_dest)
    3) Hotel var & Car yok → cross-sell car (city = last_dest)
    4) Yüksek churn → last_domain retention
    5) Aksi halde: top_domain (alışkanlık)
    6) Fallback: last_domain ya da 'hotel'
    """
    last_domain = str(u.get("last_domain", "")).lower()
    top_domain = str(u.get("top_domain", "")).lower()
    last_city = u.get("last_dest_city", None)
    top_city = u.get("top_dest_city", None)
    churn = float(u.get("churn_score", 0.5))

    # 1) reserved_recent (event düzeyi hesaplanıp user'a map edilmiş info)
    if reserved_recent is not None:
        rd = reserved_recent.get(u.name)  # user_id index ise
        if isinstance(rd, dict):
            d = rd.get("domain")
            c = rd.get("city")
            if d:
                return {"domain": d, "city": c, "reason": "recent reserved completion"}

    # 2) cross-sell boşluğu
    if u.get("has_enuygun_flight") and not u.get("has_enuygun_hotel"):
        return {"domain": "enuygun_hotel", "city": last_city, "reason": "has flight, missing hotel (cross-sell)"}
    if u.get("has_enuygun_hotel") and not u.get("has_enuygun_car_rental"):
        return {"domain": "enuygun_car_rental", "city": last_city, "reason": "has hotel, missing car (cross-sell)"}

    # 3) yüksek churn → last_domain retention
    if churn >= 0.7 and last_domain:
        return {"domain": last_domain, "city": last_city, "reason": "high churn retention on last domain"}

    # 4) top habit
    if top_domain:
        return {"domain": top_domain, "city": top_city, "reason": "top domain habit"}

    # 5) fallback
    return {"domain": last_domain or "enuygun_hotel", "city": last_city, "reason": "fallback"}

def _compose_message(domain: str, city: Optional[str], pct: int) -> Dict[str, str]:
    title = f"{domain.capitalize()} için %{pct} indirim!"
    if city and isinstance(city, str) and city.strip():
        body = f"{city} {domain} rezervasyonlarında %{pct} indirim fırsatı. Sınırlı süre için hemen inceleyin."
    else:
        body = f"{domain} rezervasyonlarında %{pct} indirim fırsatı. Sınırlı süre için hemen inceleyin."
    return {"title": title, "body": body}

# ----------------------------
# Ana akış
# ----------------------------
def build_final_offers(events_csv: str,
                       users_csv: str,
                       out_csv: str = "final_user_offers.csv",
                       reserved_days: int = 7):
    # 1) Verileri yükle
    try:
        ev = pd.read_csv(events_csv, sep=';', on_bad_lines='skip', encoding='utf-8')
    except Exception as e:
        print(f"Error reading events CSV with utf-8, trying with latin-1: {e}")
        try:
            ev = pd.read_csv(events_csv, sep=';', on_bad_lines='skip', encoding='latin-1')
        except Exception as e2:
            print(f"Error reading events CSV with latin-1, trying comma separator: {e2}")
            ev = pd.read_csv(events_csv, on_bad_lines='skip', encoding='utf-8')
    
    try:
        us = pd.read_csv(users_csv, on_bad_lines='skip', encoding='utf-8')
    except Exception as e:
        print(f"Error reading users CSV with utf-8, trying with latin-1: {e}")
        us = pd.read_csv(users_csv, on_bad_lines='skip', encoding='latin-1')

    id_col = _choose_id_col(us)
    if id_col not in ev.columns:
        ev[id_col] = ev[id_col] if id_col in ev.columns else ev[ev.columns[0]]

    # 2) Zaman/saha temizliği
    time_col = "created_at" if "created_at" in ev.columns else ("travel_start_date" if "travel_start_date" in ev.columns else None)
    if time_col is None:
        raise ValueError("created_at / travel_start_date kolonlarından biri gerekli.")
    ev[time_col] = _to_dt(ev[time_col])

    # 3) User context: last/top domain & city, domain set
    last_domain = _most_recent(ev, id_col, time_col, "domain")
    last_city = _most_recent(ev, id_col, time_col, "travel_end_city")
    top_domain = _top_by_count(ev, id_col, "domain")
    top_city = _top_by_count(ev, id_col, "travel_end_city")

    domains_set = (
        ev.groupby(id_col)["domain"]
        .agg(lambda x: set(pd.Series(x).dropna().astype(str).str.lower().tolist()))
        .rename("domains_set")
    )

    # 4) Son X günde reserved kalanlar (tamamlama teşviki)
    ev["transaction_type"] = ev["transaction_type"].astype(str).str.upper()
    now = pd.Timestamp.now().normalize()  # Remove utc for consistency
    recent = ev[ev[time_col] >= (now - pd.Timedelta(days=reserved_days))]
    recent_reserved = recent[recent["transaction_type"] == "RESERVATION"]
    recent_reserved = recent_reserved.sort_values(time_col)
    rr_last = recent_reserved.groupby(id_col).tail(1)  # kullanıcı başı en son reserved
    reserved_map = {
        r[id_col]: {"domain": str(r.get("domain", "")).lower(), "city": r.get("travel_end_city")}
        for _, r in rr_last.iterrows()
    }

    # 5) User-level join
    # Convert user_id to string for consistent joining
    us[id_col] = us[id_col].astype(str)
    ctx = pd.DataFrame(index=us[id_col])
    ctx.index.name = id_col
    
    # Join with context data (fill NaN with defaults)
    ctx = ctx.join(last_domain.rename("last_domain"), how='left')
    ctx = ctx.join(last_city.rename("last_dest_city"), how='left')
    ctx = ctx.join(top_domain.rename("top_domain"), how='left')
    ctx = ctx.join(top_city.rename("top_dest_city"), how='left')
    ctx = ctx.join(domains_set, how='left')
    
    # Fill missing domains_set with empty set
    ctx["domains_set"] = ctx["domains_set"].apply(lambda s: s if isinstance(s, set) else set())
    
    for d in DOMAINS:
        ctx[f"has_{d}"] = ctx["domains_set"].apply(lambda s: d.lower() in s)

    # 6) Skorlar ve segment
    us = us.set_index(id_col)
    merged = us.join(ctx, how="left")

    # Segmenti yoksa türet
    merged["segment"] = merged.apply(_infer_macro_segment, axis=1)

    # 7) Domain & City kararı + indirim hesaplama + mesaj
    offers = []
    for uid, row in merged.iterrows():
        # domain/city
        dd = _decide_target_domain_city(row, reserved_map)

        # segmentten indirim seç
        seg = str(row.get("segment"))
        pct_raw = _pick_discount(seg, churn_score=row.get("churn_score"), price_sens=row.get("price_sensitivity"))
        pct = _clip_by_domain_cap(dd["domain"], pct_raw)

        # mesaj
        msg = _compose_message(dd["domain"], dd["city"], pct)

        offers.append({
            id_col: uid,
            "segment": seg,
            "churn_score": row.get("churn_score"),
            "value_score": row.get("value_score"),
            "activity_score": row.get("activity_score"),
            "price_sensitivity": row.get("price_sensitivity"),
            "family_score": row.get("family_score"),
            "last_domain": row.get("last_domain"),
            "last_dest_city": row.get("last_dest_city"),
            "top_domain": row.get("top_domain"),
            "top_dest_city": row.get("top_dest_city"),
            "has_enuygun_flight": row.get("has_enuygun_flight"),
            "has_enuygun_hotel": row.get("has_enuygun_hotel"),
            "has_enuygun_car_rental": row.get("has_enuygun_car_rental"),
            "has_enuygun_bus": row.get("has_enuygun_bus"),
            "has_wingie_flight": row.get("has_wingie_flight"),
            "target_domain": dd["domain"],
            "target_city": dd["city"],
            "discount_percent": pct,
            "reason": dd["reason"],
            "message_title": msg["title"],
            "message_body": msg["body"],
        })

    out = pd.DataFrame(offers)
    out.reset_index(drop=True, inplace=True)
    out.to_csv(out_csv, index=False)
    print(f"Saved: {out_csv}")
    print(out.head(10).to_string())


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--events", default="WEGATHON_2025_VOYAGER_DATA_V2.csv")
    ap.add_argument("--users", default="structured_customer_data_full_with_family.csv")
    ap.add_argument("--out", default="final_user_offers.csv")
    ap.add_argument("--reserved_days", type=int, default=7)
    args = ap.parse_args()
    build_final_offers(args.events, args.users, args.out, args.reserved_days)
