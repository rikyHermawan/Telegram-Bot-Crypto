import requests
from telegram import Update
from telegram.ext import Application, CommandHandler, ContextTypes
from selenium import webdriver
from selenium.webdriver.chrome.options import Options
import os, time

TOKEN = "8214145962:AAGKrdAGLRJa78TxbqKHX4_zkZ29GEm00yw"

# fungsi format angka
def fmt(num):
    try:
        return "{:,}".format(float(num)).replace(",", ".")
    except:
        return str(num)

# Fungsi untuk /start
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # nama user diambil otomatis dari Telegram
    user_firstname = update.effective_user.first_name
    msg = (
        f"Halo {user_firstname}! 👋\n\n"
        "Selamat datang di Bot Crypto 🚀\n"
        "Ketik /help untuk melihat daftar perintah yang tersedia."
    )
    await update.message.reply_text(msg)

# Fungsi untuk /help
async def help(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "/start - Mulai bot\n"
        "/help - Bantuan\n"
        "/price <pair> - Lihat harga crypto (contoh: /price btc_idr)\n"
        "/chart <pair> - Tampilkan chart harga coin (contoh: /chart btcusdt)"
    )
    await update.message.reply_text(msg)

#ambil data tickers
async def ticker(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        pair = context.args[0] if context.args else "btc_idr"  # default BTC/IDR
        url = "https://indodax.com/api/tickers"
        resp = requests.get(url).json()

        if "tickers" not in resp or pair not in resp["tickers"]:
            await update.message.reply_text(f"Pair {pair} tidak ditemukan.")
            return

        t = resp["tickers"][pair]   # ✅ ambil sesuai pair

        msg = (
            f"$ *{pair.upper()}*\n"
            f"💰Last: Rp {fmt(t['last'])}\n"
            f"📈Buy: Rp {fmt(t['buy'])}\n"
            f"📉Sell: Rp {fmt(t['sell'])}\n"
            f"🔼High (24h): Rp {fmt(t['high'])}\n"
            f"🔽Low (24h): Rp {fmt(t['low'])}\n"
            # f"📊Volume BTC (24h): {t.get('vol_btc', '-')}\n"
            f"📊Volume IDR (24h): {fmt(t.get('vol_idr', '-'))}"
        )
        await update.message.reply_text(msg, parse_mode="Markdown")
    except Exception as e:
        await update.message.reply_text(f"Error: {str(e)}")


print("📂 Current working dir:", os.getcwd())

# tentukan base folder = lokasi file botApi.py
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CHART_FILE = os.path.join(BASE_DIR, "chart.html")
TEMP_FILE = os.path.join(BASE_DIR, "temp_chart.html")
OUTPUT_IMG = os.path.join(BASE_DIR, "chart.png")

# List Exchanges
exchange = [
    "BINANCE",     # Binance
    "MEXC",        # MEXC
    "GATEIO",      # Gate
    "BITGET",      # Bitget
    "BYBIT",       # Bybit
    "OKX",         # OKX
    "COINBASE",    # Coinbase
    "KRAKEN",      # Kraken
    "KUCOIN",      # KuCoin
    "HUOBI",       # HTX (Huobi)
    "CRYPTOCOM",   # Crypto.com
    "BINGX"        # BingX
]
   
# --- helper cek pair di exchange ---
def check_pair(exchange, symbol):
    try:
        if exchange == "BINANCE":
            url = f"https://api.binance.com/api/v3/exchangeInfo?symbol={symbol.upper()}"
            resp = requests.get(url, timeout=5).json()
            return "symbols" in resp

        elif exchange == "MEXC":
            url = f"https://api.mexc.com/api/v3/exchangeInfo?symbol={symbol.upper()}"
            resp = requests.get(url, timeout=5).json()
            return "symbols" in resp

        elif exchange == "KUCOIN":
            url = f"https://api.kucoin.com/api/v1/symbols"
            resp = requests.get(url, timeout=5).json()
            return any(s["symbol"] == symbol.upper() for s in resp.get("data", []))

        elif exchange == "INDODAX":
            url = f"https://indodax.com/api/pairs"
            resp = requests.get(url, timeout=5).json()
            return any(p["symbol"] == symbol.lower() for p in resp)

        # fallback: dianggap tidak bisa dicek
        return True
    except:
        return False


# --- fungsi utama screenshot chart ---
def get_chart(symbol="BTCUSDT", interval="1D", studies=None):
    with open(CHART_FILE, "r", encoding="utf-8") as f:
        template = f.read()

    studies_js = ""
    if studies:
        studies_js = '"studies": [ ' + ", ".join([f'"{s}"' for s in studies]) + ' ],'

    for exch in exchange:
        print(f"🔎 Coba {exch}:{symbol.upper()}...")

        # ✅ cek dulu apakah pair ada di exchange lewat API
        if not check_pair(exch, symbol):
            print(f"❌ {exch}:{symbol.upper()} tidak tersedia (skip API)")
            continue

        # kalau lolos cek API → render chart
        content = template.replace("EXCHANGE_PLACEHOLDER", exch)
        content = content.replace("SYMBOL_PLACEHOLDER", symbol.upper())
        content = content.replace("TIMEFRAME_PLACEHOLDER", interval.upper())
        content = content.replace("STUDIES_PLACEHOLDER", studies_js)

        with open(TEMP_FILE, "w", encoding="utf-8") as f:
            f.write(content)

        chrome_options = Options()
        chrome_options.add_argument("--headless=new")
        chrome_options.add_argument("--no-sandbox")
        chrome_options.add_argument("--disable-dev-shm-usage")
        driver = webdriver.Chrome(options=chrome_options)

        driver.get("file://" + TEMP_FILE)
        time.sleep(7)

        driver.save_screenshot(OUTPUT_IMG)
        driver.quit()
        print(f"✅ Berhasil di {exch}")
        return OUTPUT_IMG, exch

    return None, None

# Fungsi untuk /chart
# async def chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
#     pair = context.args[0] if len(context.args) > 0 else "BTCUSDT"
#     interval = context.args[1] if len(context.args) > 1 else "1D"

#     img_path, exch = get_chart(pair, interval)
#     if not img_path:
#         await update.message.reply_text(f"Gagal memuat chart untuk {pair.upper()} di semua exchange.")
#         return

#     await update.message.reply_photo(
#         photo=open(img_path, "rb"),
#         caption=f"Chart {pair.upper()} (TF: {interval.upper()})\n📊 Sumber: {exch}"
#     )

async def chart(update: Update, context: ContextTypes.DEFAULT_TYPE):
    pair = context.args[0] if len(context.args) > 0 else "BTCUSDT"
    interval = context.args[1] if len(context.args) > 1 else "1D"
    indicators = context.args[2:] if len(context.args) > 2 else []  # ambil indikator tambahan

    # mapping indikator → studies TradingView
    studies_map = {
        "rsi": "RSI@tv-basicstudies",
        "macd": "MACD@tv-basicstudies",
        "bb": "BollingerBandsR@tv-basicstudies",
        "ema": "MASimple@tv-basicstudies",  # contoh pakai Moving Average
        "ma": "MASimple@tv-basicstudies"
    }

    studies = [studies_map.get(ind.lower()) for ind in indicators if ind.lower() in studies_map]

    img_path, exch = get_chart(pair, interval, studies)
    if not img_path:
        await update.message.reply_text(f"Gagal memuat chart untuk {pair.upper()} di semua exchange.")
        return

    await update.message.reply_photo(
        photo=open(img_path, "rb"),
        caption=f"Chart {pair.upper()} (TF: {interval.upper()})"
    )


app = Application.builder().token(TOKEN).build()
app.add_handler(CommandHandler("start", start))
app.add_handler(CommandHandler("help", help))
app.add_handler(CommandHandler("price", ticker))
app.add_handler(CommandHandler("chart", chart))

import asyncio

print("✅ Bot Aktif.")

async def main():
    await app.initialize()
    await app.start()
    await app.updater.start_polling()
    await asyncio.Event().wait()

asyncio.run(main())

