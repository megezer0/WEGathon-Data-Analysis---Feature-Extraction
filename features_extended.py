import pandas as pd
import numpy as np

def _safe_to_datetime(df: pd.DataFrame, cols):
    for c in cols:
        if c in df.columns:
            df[c] = pd.to_datetime(df[c], errors="coerce")
    return df

def _now_utc_floor():
    return pd.Timestamp.now().normalize()

def build_user_aggregates(df: pd.DataFrame) -> pd.DataFrame:
    """User-level özet: freq, avg basket/amount, last activity, diversity, reserved/sold, abandon."""
    # Aktivite zamanı için öncelik: created_at > travel_start_date > year
    activity_col = "created_at" if "created_at" in df.columns else (
        "travel_start_date" if "travel_start_date" in df.columns else None
    )
    if activity_col is None:
        if "year" in df.columns:
            df["_activity_ts"] = pd.to_datetime(df["year"].astype(str) + "-06-30", errors="coerce")
            activity_col = "_activity_ts"
        else:
            df["_activity_ts"] = pd.Timestamp("1970-01-01")
            activity_col = "_activity_ts"

    ref = _now_utc_floor()
    id_col = "user_id" if "user_id" in df.columns else "email_hash"
    g = df.groupby(id_col)

    def nunique_safe(s):
        try:
            return s.nunique()
        except Exception:
            return 0

    base = g.agg(
        freq_all=("request_id", "count"),
        avg_basket=("user_basket", "mean"),
        avg_amount=("total_amount_masked", "mean"),
        last_activity=(activity_col, "max"),
        n_domains=("domain", nunique_safe),
        n_dest_cities=("travel_end_city", nunique_safe),
        n_trans_types=("transaction_type", nunique_safe),
    ).reset_index()

    # reserved / sold count
    if "transaction_type" in df.columns:
        temp = df[[id_col, "transaction_type"]].copy()
        temp["transaction_type"] = temp["transaction_type"].astype(str).str.upper()
        reserved = temp[temp["transaction_type"] == "RESERVATION"].groupby(id_col).size().rename("reserved_cnt")
        sold = temp[temp["transaction_type"] == "SALE"].groupby(id_col).size().rename("sold_cnt")
        base = base.merge(reserved, on=id_col, how="left").merge(sold, on=id_col, how="left")
    else:
        base["reserved_cnt"] = 0
        base["sold_cnt"] = 0

    base["reserved_cnt"] = base["reserved_cnt"].fillna(0).astype(int)
    base["sold_cnt"] = base["sold_cnt"].fillna(0).astype(int)

    # recency (gün)
    base["recency_last_activity_days"] = (ref - base["last_activity"]).dt.days
    base["recency_last_activity_days"] = base["recency_last_activity_days"].fillna(
        base["recency_last_activity_days"].max()
    )

    # missing ve makul clip
    for c in ["avg_basket", "avg_amount"]:
        if c in base.columns:
            base[c] = base[c].fillna(0.0)

    # Çeşitlilik (0..1 ölçeğinde)
    base["diversity_domains"] = (base["n_domains"].fillna(0).clip(0, 10)) / 10.0
    base["diversity_dest"] = (base["n_dest_cities"].fillna(0).clip(0, 20)) / 20.0
    base["diversity_types"] = (base["n_trans_types"].fillna(0).clip(0, 10)) / 10.0
    base["diversity_score"] = base[["diversity_domains", "diversity_dest", "diversity_types"]].mean(axis=1)

    # abandon oranı (approx): reserved / (reserved+sold)
    denom = (base["reserved_cnt"] + base["sold_cnt"]).replace(0, np.nan)
    base["abandon_rate"] = base["reserved_cnt"] / denom
    base["abandon_rate"] = base["abandon_rate"].fillna(0.0)

    return base

def add_last_30d_activity(df: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """Son 30 gün aktivite: freq_30d, basket_30d_mean."""
    id_col = "user_id" if "user_id" in df.columns else "email_hash"
    activity_col = "created_at" if "created_at" in df.columns else (
        "travel_start_date" if "travel_start_date" in df.columns else None
    )
    if activity_col is None:
        base["freq_30d"] = 0
        base["basket_30d_mean"] = 0.0
        return base

    ref = _now_utc_floor()
    ts = pd.to_datetime(df[activity_col], errors="coerce")
    last30 = df[ts >= (ref - pd.Timedelta(days=30))]
    g30 = last30.groupby(id_col).agg(
        freq_30d=("request_id", "count"),
        basket_30d_mean=("user_basket", "mean"),
    ).reset_index()
    out = base.merge(g30, on=id_col, how="left")
    out["freq_30d"] = out["freq_30d"].fillna(0).astype(int)
    out["basket_30d_mean"] = out["basket_30d_mean"].fillna(0.0)
    return out

def compute_price_sensitivity(df: pd.DataFrame, base: pd.DataFrame) -> pd.DataFrame:
    """
    Fiyat duyarlılığı (0..1): kullanıcının ortalama harcamasını,
    kullandığı domain'lerin medyanına göre kıyasla.
    Daha düşük harcama => daha yüksek duyarlılık.
    """
    if "total_amount_masked" not in df.columns:
        base["price_sensitivity_score"] = 0.5
        return base
    id_col = "user_id" if "user_id" in df.columns else "email_hash"

    # domain medyanları ve user ortalaması
    domain_median = df.groupby("domain")["total_amount_masked"].median()
    user_avg = df.groupby(id_col)["total_amount_masked"].mean().rename("user_avg")
    user_domains = df.groupby(id_col)["domain"].agg(lambda x: list(pd.Series(x).dropna().unique())).rename("domains")
    global_median = float(df["total_amount_masked"].median())

    tmp = base[[id_col]].merge(user_avg, on=id_col, how="left").merge(user_domains, on=id_col, how="left")

    def median_for_domains(domains):
        if not isinstance(domains, list) or len(domains) == 0:
            return global_median
        meds = [domain_median.get(d, np.nan) for d in domains]
        meds = pd.Series(meds).dropna()
        return float(meds.median()) if len(meds) > 0 else global_median

    exp_median = tmp["domains"].apply(median_for_domains)
    ua = tmp["user_avg"].fillna(global_median)
    ratio = ua / np.where(exp_median <= 0, global_median, exp_median)

    # kullanıcı akran medyanında → 0.5; yarısı → 0.75; 2 katı → 0.0
    sens = 1.0 - np.clip(ratio, 0, 2) / 2.0
    base = base.merge(tmp[[id_col]], on=id_col, how="left")
    base["price_sensitivity_score"] = sens.values
    return base

def compute_activity_score(df_user: pd.DataFrame) -> pd.DataFrame:
    """freq + intensity(avg_basket) + diversity - recency -> 0..1 activity_score"""
    def z(s):
        m = s.mean()
        sd = s.std()
        if sd == 0 or np.isnan(sd):
            sd = 1.0
        return (s - m) / sd

    z_freq = z(df_user["freq_all"].clip(upper=1000))
    z_intensity = z(df_user["avg_basket"].fillna(0.0).clip(0, 50))
    z_div = z(df_user["diversity_score"])
    z_recency = z(df_user["recency_last_activity_days"])

    activity_raw = (0.4 * z_freq + 0.3 * z_intensity + 0.2 * z_div - 0.6 * z_recency)
    df_user["activity_score"] = 1 / (1 + np.exp(-activity_raw))
    return df_user

def compute_value_score(df_user: pd.DataFrame) -> pd.DataFrame:
    amt = df_user["avg_amount"].fillna(0.0)
    amt = amt.clip(lower=0, upper=df_user["avg_amount"].quantile(0.99))
    df_user["value_score"] = (amt.rank(pct=True)).fillna(0.0)  # 0..1
    return df_user