#!/usr/bin/env python3
"""Çok önemli haberleri Telegram'dan bildirir.
Kullanım: telegram.py HABERLER.json DURUM.json
Gizli değerler ortamdan okunur: TELEGRAM_BOT_TOKEN, TELEGRAM_CHAT_ID (günlüğe asla yazılmaz)."""
import html, json, os, re, sys, time, urllib.error, urllib.request
from topla import Toplayici, desen, kucult, kisalt

BURASI = os.path.dirname(os.path.abspath(__file__))
API = os.environ.get("TELEGRAM_API", "https://api.telegram.org")


def oku(yol, yedek):
    try:
        with open(yol, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return yedek


def cagir(token, yontem, **veri):
    r = urllib.request.Request(f"{API}/bot{token}/{yontem}", json.dumps(veri).encode(), {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(r, timeout=20) as y:
            return json.load(y)["result"]
    except urllib.error.HTTPError as h:
        try:
            neden = json.load(h).get("description", "")
        except ValueError:
            neden = ""
        raise RuntimeError(f"Telegram {h.code}: {neden}") from None
    except (OSError, ValueError, KeyError) as h:
        raise RuntimeError(f"Telegram'a ulaşılamadı ({type(h).__name__})") from None


class Uyarici:
    def __init__(self, ayar, genel):
        self.a = ayar
        self.t = Toplayici(genel)
        self.kritik, self.tek, self.asla = (desen(ayar[k]) for k in ("kritik_kelimeler", "tek_kaynak_yeter", "asla_uyarma"))

    def neden(self, h):
        """Haber uyarıyı hak ediyorsa nedenini, etmiyorsa None döndürür."""
        t, n = kucult(" ".join([h["t"]] + [k["t"] for k in h["k"]])), len(h["k"])
        if self.asla and self.asla.search(t):
            return None
        if self.tek and self.tek.search(t):
            return "takip kelimeniz"
        if n >= self.a["en_az_kaynak"]:
            return f"{n} kaynakta"
        if n >= self.a["kritik_en_az_kaynak"] and self.kritik and self.kritik.search(t):
            return f"kritik konu, {n} kaynakta"
        return None

    @staticmethod
    def siddet(basliklar):
        """Başlıklardaki en yüksek deprem büyüklüğü (yoksa 0)."""
        b = re.findall(r"(\d[.,]\d)(?:'\w+)?\s+büyüklüğünde", kucult(" ".join(basliklar)))
        return max((float(x.replace(",", ".")) for x in b), default=0)

    def ayni(self, h, eski, simdi):
        yeni, once = self.siddet([k["t"] for k in h["k"]]), self.siddet(eski["t"])
        if once and yeni >= once + 0.5:      # aynı yerde belirgin daha büyük deprem: yeni olay
            return False
        if {k["u"] for k in h["k"]} & set(eski["u"]):
            return True
        if simdi - eski["z"] > 12 * 3600:
            return False
        y = self.t.kokler(h["t"])
        for b in eski["t"]:
            e = self.t.kokler(b)
            ortak = len(y & e)
            if ortak >= 3 and ortak / min(len(y), len(e)) >= 0.7:
                return True
        return False

    def sec(self, haberler, gonderilen, simdi):
        """Uyarılacakları (en önemlisi önce) döndürür; daha önce bildirilen olayları atlar."""
        aday = [(h, self.neden(h)) for h in haberler if simdi - h["z"] <= self.a["en_eski_saat"] * 3600]
        aday = sorted((x for x in aday if x[1]), key=lambda x: (-len(x[0]["k"]), -x[0]["p"]))
        secilen, bilinen = [], list(gonderilen)
        for h, n in aday:
            eski = next((e for e in bilinen if self.ayni(h, e, simdi)), None)
            if eski:      # gelişen olay: yeni bağlantıları da tanı ki tekrar bildirilmesin
                eski["u"] = sorted(set(eski["u"]) | {k["u"] for k in h["k"]})
                continue
            secilen.append((h, n))
            bilinen.append(kayit(h, simdi))
        return secilen

    def sessiz(self, simdi):
        s = int((simdi / 3600 + self.a["utc_farki"]) % 24)
        b, e = self.a["sessiz_baslangic"], self.a["sessiz_bitis"]
        return (b <= s < e) if b <= e else (s >= b or s < e)


def kayit(h, simdi):
    return {"z": int(simdi), "u": [k["u"] for k in h["k"]], "t": [k["t"] for k in h["k"]]}


def mesaj(h, neden, baslik_adi):
    e = html.escape
    s = [f"<b>{e(h['t'])}</b>"]
    if h["o"]:
        s.append(e(kisalt(h["o"], 280)))
    s.append(f"{e(baslik_adi)} · {e(neden)}: {e(', '.join(k['ad'] for k in h['k']))}")
    s.append(f'<a href="{e(h["k"][0]["u"])}">Haberi aç</a>')
    return "\n\n".join(s)


def numara_bildir(token, durum):
    """Sohbet numarası girilmemişse bota yazan kişiye kendi numarasını söyler."""
    gelen = cagir(token, "getUpdates", offset=durum.get("sira", 0), timeout=0)
    kisiler = set()
    for g in gelen:
        durum["sira"] = g["update_id"] + 1
        s = (g.get("message") or {}).get("chat") or {}
        if s.get("type") == "private":
            kisiler.add(s["id"])
    for k in kisiler:
        cagir(token, "sendMessage", chat_id=k, parse_mode="HTML",
              text=f"Sohbet numaranız: <code>{k}</code>\n\nBu numarayı GitHub'da TELEGRAM_CHAT_ID adıyla kaydedin.")
    print(f"TELEGRAM_CHAT_ID girilmemiş. Numarası bildirilen kişi: {len(kisiler)}. Bota /start yazıp işi yeniden çalıştırın.")


def main():
    token, sohbet = (os.environ.get(k, "").strip() for k in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CHAT_ID"))
    if not token:
        print("TELEGRAM_BOT_TOKEN girilmemiş; uyarılar kapalı.")
        return
    durum = oku(sys.argv[2], {})
    hata = None
    try:
        if not sohbet:
            numara_bildir(token, durum)
        else:
            calistir(token, sohbet, durum)
    except RuntimeError as h:
        hata = str(h)
    with open(sys.argv[2], "w", encoding="utf-8") as f:
        json.dump(durum, f, ensure_ascii=False)
    if hata:
        sys.exit(hata)


def calistir(token, sohbet, durum):
    simdi = time.time()
    veri = oku(sys.argv[1], None)
    if not veri:
        raise RuntimeError("haberler.json okunamadı")
    ayar = oku(os.path.join(BURASI, "uyari.json"), None)
    if not ayar:
        raise RuntimeError("uyari.json okunamadı; dosyada yazım hatası olabilir")
    u = Uyarici(ayar, oku(os.path.join(BURASI, "kaynaklar.json"), None))
    adlar = {b["id"]: b["ad"] for b in veri["basliklar"]}
    ilk = "gonderilen" not in durum
    gonderilen = [g for g in durum.get("gonderilen", []) if simdi - g["z"] < 48 * 3600]
    secilen = u.sec(veri["haberler"], gonderilen, simdi)
    if ilk:      # kurulumda eski haberleri yağdırma: örnek göster, bildirildi say
        ornek = "\n".join(f"• {html.escape(h['t'])}" for h, _ in secilen[:3])
        cagir(token, "sendMessage", chat_id=sohbet, parse_mode="HTML",
              text="<b>Sade Haber uyarıları açıldı.</b>\n\n" + (f"Şu an uyarı ölçütüne uyan haberler:\n{ornek}\n\nBundan sonra yalnızca yeniler gelecek." if ornek
                    else "Şu an uyarı ölçütüne uyan haber yok. Çıkınca yazacağım."))
        durum["gonderilen"] = gonderilen + [kayit(h, simdi) | {"ornek": True} for h, _ in secilen]
        print("Kurulum mesajı gönderildi.")
        return
    durum["gonderilen"] = gonderilen
    hak = ayar["gunluk_en_fazla"] - sum(1 for g in gonderilen if simdi - g["z"] < 86400 and not g.get("ornek"))
    sessiz, sayi = u.sessiz(simdi), 0
    for h, n in secilen[:max(0, hak)]:
        cagir(token, "sendMessage", chat_id=sohbet, parse_mode="HTML", text=mesaj(h, n, adlar.get(h["b"], "")),
              disable_notification=sessiz, link_preview_options={"is_disabled": True})
        gonderilen.append(kayit(h, simdi))
        sayi += 1
    print(f"{sayi} uyarı gönderildi, {len(secilen) - sayi} haber günlük sınır nedeniyle bekletildi.")


if __name__ == "__main__":
    main()
