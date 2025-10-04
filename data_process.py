import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

path = "WEGATHON_2025_VOYAGER_DATA.csv"
df = pd.read_csv(path)

print("Shape:", df.shape)
print("\nDtypes:\n", df.dtypes)
print("\nMissing values:\n", df.isna().sum())

print(df.head(10))

cat_cols = df.select_dtypes(include="object").columns
for col in cat_cols:
    print(f"\n--- {col} ---")
    print(df[col].value_counts(dropna=False).head(10))

num_cols = df.select_dtypes(include=np.number).columns
print("\nSayısal kolonlar:", num_cols.tolist())
print(df[num_cols].describe())

date_cols = [
    "travel_start_date", "travel_end_date", 
    "created_at", "first_db_insert_date", 
    "first_sale_basket_date"
]
for col in date_cols:
    df[col] = pd.to_datetime(df[col], errors="coerce")

user_summary = df.groupby("user_id").agg({
    "request_id": "count",                        # işlem sayısı
    "total_amount_masked": ["mean","sum"],        # ortalama ve toplam harcama
    "travel_start_date": "max",                   # en son işlem tarihi
    "travel_end_date": "max",
    "user_basket": "mean",                        # ortalama basket size
    "transaction_type": lambda x: x.value_counts().index[0]  # en sık görülen işlem tipi
})

user_summary.columns = ["_".join(col) for col in user_summary.columns]
user_summary = user_summary.reset_index()

print("\nUser summary örnek:")
print(user_summary.head())

column_usage = {
    "request_id": "Event ID (işlem benzersiz kimlik, analize gerek yok)",
    "year": "Yıl bilgisi (trend analizi, zaman boyutu)",
    "email_hash": "Anonim kullanıcı ID’si (PII maskelenmiş, segmentte kullanılmaz)",
    "transaction_type": "Satın alma mı, sepet mi, search mi? Kullanıcı davranış tipi",
    "user_basket": "Sepetteki ürün sayısı, abandon vs.",
    "is_oneway": "Tek yön mü gidiş-dönüş mü? (seyahat tipi segmentasyonu)",
    "travel_start_date": "Seyahat başlangıcı → Recency / sezonsallık",
    "travel_end_date": "Seyahat bitişi",
    "travel_start_city": "Çıkış şehri, segment için (İstanbul vs.)",
    "travel_end_city": "Varış şehri, destinasyon segmenti (Antalya Tatilcisi vs.)",
    "travel_start_country": "Ülke bazlı analiz",
    "travel_end_country": "Ülke bazlı analiz (vizesiz vs.)",
    "created_at": "İşlem oluşturulma tarihi → Recency",
    "currency": "Para birimi (normalizasyon gerekli)",
    "total_amount_masked": "Sepet/işlem tutarı (monetary)",
    "currency_rate_masked": "Kur bilgisi (normalize etmek için)",
    "first_db_insert_date": "Kullanıcı sistemde ilk göründüğü tarih",
    "first_sale_basket_date": "İlk satın alma tarihi (kullanıcı ömrü)",
    "user_created_at": "Kullanıcı hesabı açılış tarihi",
    "user_id": "Kullanıcı kimliği",
    "domain": "İş kolu (uçak, otel, otobüs, araç) → Kupon domain seçimi"
}

print("\nKolonların kullanım amacı:")
for k,v in column_usage.items():
    print(f"{k}: {v}")

plt.figure(figsize=(8,4))
sns.histplot(df["total_amount_masked"].dropna(), bins=50)
plt.title("İşlem Tutarı Dağılımı")
plt.show()

plt.figure(figsize=(8,4))
sns.countplot(data=df, x="domain")
plt.title("İş Kolu Dağılımı")
plt.show()    


