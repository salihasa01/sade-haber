#!/usr/bin/env python3
"""Sade Haber toplayıcısı: RSS/Atom kaynaklarını okur, eler, aynı haberi birleştirir, önem sırasına koyar.
Yalnızca Python standart kütüphanesini kullanır.
Kullanım: topla.py CIKTI_KLASORU [ONCEKI_SITE_ADRESI]"""
import concurrent.futures as cf
import hashlib, html, json, math, os, re, sys, urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlsplit

BURASI = os.path.dirname(os.path.abspath(__file__))
UA = "Mozilla/5.0 (compatible; SadeHaber/1.0; kisisel RSS okuyucu)"
OZET_SINIRI = 420
EN_FAZLA_BAYT = 8_000_000


def kucult(s):
    return s.replace("I", "ı").replace("İ", "i").lower().replace("â", "a").replace("î", "i").replace("’", "'")


def duz_metin(s):
    s = re.sub(r"<(script|style)\b.*?</\1>", " ", s or "", flags=re.S | re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(html.unescape(s))
    s = re.sub(r"<[^>]+>", " ", s)
    return re.sub(r"\s+", " ", s).strip()


def kisalt(s, n=OZET_SINIRI):
    if len(s) <= n:
        return s
    k = s[:n]
    nokta = max(k.rfind(". "), k.rfind("! "), k.rfind("? "))
    return k[: nokta + 1] if nokta > n * 0.5 else k.rsplit(" ", 1)[0] + "…"


def desen(kelimeler):
    """'kelime*' başlangıcı eşler (rusya* -> rusya'nın); yıldızsız olan tam kelimedir."""
    if not kelimeler:
        return None
    p = [re.escape(kucult(k.rstrip("*"))) + ("" if k.endswith("*") else r"(?!\w)") for k in kelimeler]
    return re.compile(r"(?<!\w)(?:" + "|".join(p) + ")")


def https_adres(u):
    u = html.unescape((u or "").strip())
    if u.startswith("http://"):
        u = "https://" + u[7:]
    try:
        return u if u.startswith("https://") and urlsplit(u).hostname else ""
    except ValueError:
        return ""


def zaman_coz(s):
    s = (s or "").strip()
    if not s:
        return None
    for f in (parsedate_to_datetime, lambda x: datetime.fromisoformat(x.replace("Z", "+00:00"))):
        try:
            d = f(s)
            return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
        except (ValueError, TypeError, IndexError):
            pass
    return None


def yerel(tag):
    return tag.rsplit("}", 1)[-1].lower() if isinstance(tag, str) else ""


def gorsel_bul(alanlar, ham):
    for u in alanlar:
        if https_adres(u):
            return https_adres(u)
    m = re.search(r"<img[^>]+src=[\"']([^\"']+)", html.unescape(ham or ""), re.I)
    return https_adres(m.group(1)) if m else ""


def coz_xml(veri):
    kok = ET.fromstring(veri)
    for el in kok.iter():
        if yerel(el.tag) not in ("item", "entry"):
            continue
        a, gorsel = {}, []
        for c in el:
            ad = yerel(c.tag)
            metin = "".join(c.itertext()).strip()
            if ad == "link":
                href = c.get("href")
                if href and c.get("rel", "alternate") == "alternate":
                    a["link"] = href
                elif metin:
                    a.setdefault("link", metin)
            elif ad == "enclosure" or (ad == "content" and c.get("url")) or ad == "thumbnail":
                if "video" not in (c.get("type") or ""):
                    gorsel.append(c.get("url") or c.get("href"))
            elif ad == "image":
                gorsel.append(metin)
            elif ad == "group":
                gorsel += [g.get("url") for g in c if g.get("url")]
            elif metin:
                a.setdefault(ad, metin)
        ham = a.get("description") or a.get("summary") or a.get("encoded") or a.get("content") or ""
        yield (a.get("title"), a.get("link") or a.get("guid") or a.get("id"), ham,
               a.get("pubdate") or a.get("published") or a.get("date") or a.get("updated"), gorsel)


def coz_yedek(metin):
    """Bozuk XML için: kayıtları tek tek ayıklar."""
    for b in re.findall(r"<(?:item|entry)\b.*?</(?:item|entry)>", metin, re.S | re.I):
        def al(*adlar):
            for ad in adlar:
                m = re.search(rf"<{ad}\b[^>]*>(.*?)</{ad}>", b, re.S | re.I)
                if m:
                    d = re.fullmatch(r"\s*<!\[CDATA\[(.*?)\]\]>\s*", m.group(1), re.S)
                    return d.group(1) if d else html.unescape(m.group(1))
            return ""
        h = re.search(r"<link\b[^>]*href=[\"']([^\"']+)", b, re.I)
        g = re.findall(r"<(?:enclosure|media:content|media:thumbnail)\b[^>]*url=[\"']([^\"']+)", b, re.I)
        yield (al("title"), h.group(1) if h else al("link", "guid", "id"),
               al("description", "summary", "content:encoded", "content"),
               al("pubDate", "published", "dc:date", "updated"), g)


def indir(url):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/rss+xml, application/atom+xml, application/xml, */*"})
    with urllib.request.urlopen(r, timeout=25) as y:
        return y.read(EN_FAZLA_BAYT)


class Toplayici:
    def __init__(self, ayar, simdi=None):
        self.ayar = ayar
        self.simdi = simdi or datetime.now(timezone.utc).timestamp()
        self.basliklar = [b["id"] for b in ayar["basliklar"]]
        self.engel = desen(ayar["engelli_kelimeler"])
        self.engel_adres = ayar["engelli_adresler"]
        self.anahtar = {k: desen(v) for k, v in ayar["anahtar_kelimeler"].items()}

    def elenir(self, baslik, url):
        yol = urlsplit(url).path.lower()
        return bool(self.engel and self.engel.search(kucult(baslik))) or any(a in yol for a in self.engel_adres)

    def siniflandir(self, k, baslik, ozet, url):
        if not k.get("karma"):
            return k["baslik"]
        yol = urlsplit(url).path.lower() + "/"
        for bolum, b in (("/ekonomi/", "ekonomi"), ("/dunya/", "dunya"), ("/turkiye/", "turkiye"), ("/politika/", "turkiye")):
            if bolum in yol and b in self.basliklar:
                return b
        t, o = kucult(baslik), kucult(ozet)
        puan = {b: 3 * len(set(d.findall(t))) + len(set(d.findall(o)))
                for b, d in self.anahtar.items() if d and b in self.basliklar}
        en = max(puan.values(), default=0)
        if en == 0 or puan.get(k["baslik"], 0) == en:
            return k["baslik"]
        return max(puan, key=puan.get)

    def kaynak_oku(self, k):
        veri = indir(k["url"])
        try:
            kayitlar = list(coz_xml(veri))
        except ET.ParseError:
            kayitlar = list(coz_yedek(veri.decode("utf-8", "replace")))
        if not kayitlar:
            raise ValueError("kaynakta haber bulunamadı")
        cikan, elenen = [], 0
        for sira, (baslik, link, ham, zaman, gorsel) in enumerate(kayitlar):
            baslik, link = duz_metin(baslik), https_adres(link)
            if not baslik or not link:
                continue
            z = zaman_coz(zaman)
            if z is None:
                continue
            z = min(z, self.simdi)
            if self.simdi - z > self.ayar["saat_siniri"] * 3600:
                continue
            if self.elenir(baslik, link):
                elenen += 1
                continue
            ozet = duz_metin(ham)
            if kucult(ozet).startswith(kucult(baslik)):
                ozet = ozet[len(baslik):].strip(" .-–:") or ""
            ozet = kisalt(ozet)
            cikan.append({"k": k["ad"], "t": baslik, "o": ozet, "u": link, "z": int(z), "g": gorsel_bul(gorsel, ham),
                          "b": self.siniflandir(k, baslik, ozet, link), "s": sira})
        return cikan, elenen

    # --- aynı haberi birleştirme -------------------------------------------------
    DOLGU = set("ve ile için bir bu da de mi olan olarak son dakika dakikada yeni çok daha göre sonra kadar en ne o iddia iddiası açıklama açıkladı "
                "oldu etti edildi dedi bin milyon milyar".split())

    def kokler(self, baslik):
        kel = re.findall(r"\w+", re.sub(r"'\w+", "", kucult(baslik)))
        return {w[:5] for w in kel if w not in self.DOLGU and (len(w) > 2 or w.isdigit() or w in ("ab", "bm"))}

    def grupla(self, haberler):
        gruplar = []
        for h in sorted(haberler, key=lambda x: x["z"]):
            kh = self.kokler(h["t"])
            en, hedef = 0, None
            for g in gruplar:
                if h["z"] - g["son"] > 20 * 3600:
                    continue
                for ku in g["kok"]:
                    ortak = len(kh & ku)
                    if ortak < 3:
                        continue
                    oran = ortak / min(len(kh), len(ku)) * 0.6 + ortak / len(kh | ku) * 0.4
                    if oran > en:
                        en, hedef = oran, g
            if hedef is not None and en >= 0.5:
                hedef["uye"].append(h); hedef["kok"].append(kh); hedef["son"] = h["z"]
            else:
                gruplar.append({"uye": [h], "kok": [kh], "son": h["z"]})
        return gruplar

    def haber_yap(self, g):
        u = g["uye"]
        kaynaklar = {}
        for h in sorted(u, key=lambda x: -x["z"]):
            kaynaklar.setdefault(h["k"], h)
        oy = {}
        for h in kaynaklar.values():
            oy[h["b"]] = oy.get(h["b"], 0) + 1
        baslik = max(oy, key=lambda b: (oy[b], -self.basliklar.index(b)))
        aday = [h for h in kaynaklar.values() if h["b"] == baslik]
        ana = max(aday, key=lambda h: (bool(h["o"]), bool(h["g"]), h["z"]))
        yas = max(0, self.simdi - max(h["z"] for h in u)) / 3600
        one = max(0, 1 - min(h["s"] for h in u) / 10)          # kaynağın kendi sıralamasında üstte olması
        puan = (1 + 1.6 * (len(kaynaklar) - 1) + 0.6 * one) * math.exp(-yas / 14)
        return {"id": hashlib.sha1(min(u, key=lambda h: h["z"])["u"].encode()).hexdigest()[:12],
                "b": baslik, "t": ana["t"], "o": ana["o"], "g": ana["g"] or next((h["g"] for h in kaynaklar.values() if h["g"]), ""),
                "z": max(h["z"] for h in u), "p": round(puan, 3),
                "k": [{"ad": h["k"], "t": h["t"], "u": h["u"]} for h in [ana] + [x for x in kaynaklar.values() if x is not ana]]}

    def calistir(self, onceki=()):
        durum, hepsi = [], {}
        adresler = {(k["ad"], k["baslik"]) for k in self.ayar["kaynaklar"]}
        adlar = {a for a, _ in adresler}
        for h in onceki:
            if (h.get("k") in adlar and h.get("b") in self.basliklar and self.simdi - h["z"] < self.ayar["saat_siniri"] * 3600
                    and not self.elenir(h["t"], h["u"])):
                hepsi[h["u"]] = {**h, "s": max(h.get("s", 9), 9)}
        with cf.ThreadPoolExecutor(8) as havuz:
            isler = [(k, havuz.submit(self.kaynak_oku, k)) for k in self.ayar["kaynaklar"]]
            for k, i in isler:
                try:
                    c, e = i.result()
                    # aynı haber iki listede varsa kesin (karma olmayan) liste kazanır
                    for h in c:
                        if not (k.get("karma") and h["u"] in hepsi and hepsi[h["u"]].get("kesin")):
                            hepsi[h["u"]] = {**h, "kesin": not k.get("karma")}
                    durum.append({"ad": k["ad"], "baslik": k["baslik"], "tamam": True, "haber": len(c), "elenen": e})
                    print(f"TAMAM  {k['ad']:<15} {k['baslik']:<8} {len(c):>3} haber, {e} elendi")
                except Exception as hata:
                    durum.append({"ad": k["ad"], "baslik": k["baslik"], "tamam": False, "haber": 0, "elenen": 0})
                    print(f"HATA   {k['ad']:<15} {k['baslik']:<8} {type(hata).__name__}: {hata}")
        ham = list(hepsi.values())
        haberler = sorted((self.haber_yap(g) for g in self.grupla(ham)), key=lambda h: -h["p"])
        say, sonuc = {}, []
        for h in haberler:
            say[h["b"]] = say.get(h["b"], 0) + 1
            if say[h["b"]] <= self.ayar["baslik_basina_en_fazla"]:
                sonuc.append(h)
        return {"zaman": int(self.simdi), "basliklar": self.ayar["basliklar"], "durum": durum, "haberler": sonuc}, ham


def main():
    cikti = sys.argv[1]
    with open(os.path.join(BURASI, "kaynaklar.json"), encoding="utf-8") as f:
        ayar = json.load(f)
    onceki = []
    if len(sys.argv) > 2:
        try:
            onceki = json.loads(indir(sys.argv[2].rstrip("/") + "/ham.json"))
        except Exception as h:
            print("Önceki veri yok (ilk çalıştırmada normal):", h)
    veri, ham = Toplayici(ayar).calistir(onceki)
    if not any(d["tamam"] for d in veri["durum"]):
        sys.exit("Hiçbir kaynağa ulaşılamadı; yayındaki sürüm korunuyor.")
    for ad, v in (("haberler.json", veri), ("ham.json", ham)):
        with open(os.path.join(cikti, ad), "w", encoding="utf-8") as f:
            json.dump(v, f, ensure_ascii=False, separators=(",", ":"))
    print(len(veri["haberler"]), "haber yazıldı")


if __name__ == "__main__":
    main()
