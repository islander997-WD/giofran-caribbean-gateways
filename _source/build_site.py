"""Build the GioFran Caribbean Gateways static site, in English and Spanish.

Everything this script needs is inside the repository, so it runs from any copy of it.
Paths are relative to the repository root.

Reads
  _source/data/listings-data.json        listing facts, ratings, amenities, rules
  _source/data/reviews-sample.md         guest review quotes
  _source/data/photos/<listing>.json     photo order and room labels for each listing
  photos/<listing>/                      web copies of the photos (add new ones with _source/add_photos.py)
  _source/translations-es.json           Spanish for every listing string (description, amenities, rules, quotes)
Writes
  index.html, stays/<slug>.html          English
  es/index.html, es/stays/<slug>.html    Spanish
  og/, sitemap.xml, robots.txt

Run from the repository root: python _source/build_site.py   (needs Python 3 and Pillow: pip install pillow)
"""
import hashlib
import html
import json
import os
import re
from PIL import Image

SOURCE = os.path.dirname(os.path.abspath(__file__))
SITE = os.path.dirname(SOURCE)
MANIFESTS = os.path.join(SOURCE, "data", "photos")
DATA = os.path.join(SOURCE, "data", "listings-data.json")
REVIEWS = os.path.join(SOURCE, "data", "reviews-sample.md")
TRANSLATIONS = os.path.join(SOURCE, "translations-es.json")

HOST_PROFILE = "https://www.airbnb.com/users/show/440846143"
HOST_FACTS = {"reviews": "2,339", "rating": "4.63", "years": "5"}
SITE_NAME = "GioFran Caribbean Gateways"
# Public address of the site. Change this one line when the custom domain is set up;
# canonical links, hreflang, link previews, structured data and the sitemap all follow it.
SITE_URL = "https://islander997-wd.github.io/giofran-caribbean-gateways/"
OG_SIZE = (1200, 630)
# Google Search Console ownership check for SITE_URL (property added 2026-11-23 on Carlos's Google account). Keep it.
GOOGLE_VERIFICATION = "B5Awfk-sPZU1eAtKXpBUIvtWI8bO7FipD1Yio_icQ-E"

# How "best" is chosen: a weighted rating that pulls each listing's stars toward the
# average of all 25 listings until it has enough reviews to stand on its own.
# score = (reviews * rating + M * overall_average) / (reviews + M)
PRIOR_REVIEWS = 25
TOP_COUNT = 6
# A listing whose Airbnb rating falls below this stops advertising its score: its star rating and
# category scores are hidden (the review count stays), it is left out of Top rated, and its quotes
# are not featured on the home page. Ratings are always kept current; they are never held at an old value.
MIN_SHOWN_RATING = 3.8

AREAS = [
    ("gurabo", {"en": "Gurabo hills", "es": "Lomas de Gurabo"},
     {"en": "Studio apartments and a rooftop cabin with balconies over the valley, and bathtubs with a view. About 40 minutes from San Juan and the airport.",
      "es": "Apartamentos tipo estudio y una cabaña en la azotea con balcones sobre el valle y bañeras con vista. A unos 40 minutos de San Juan y del aeropuerto."}),
    ("navarro", {"en": "Navarro Getaway", "es": "Navarro Getaway"},
     {"en": "Wooden cabins and converted shipping containers in a quiet countryside neighborhood near Caguas and San Lorenzo, several with a private plunge pool or hot tub.",
      "es": "Cabañas de madera y contenedores convertidos en un vecindario tranquilo del campo, cerca de Caguas y San Lorenzo, varios con piscina privada o jacuzzi."}),
    ("san-lorenzo", {"en": "Forest Views Retreat", "es": "Forest Views Retreat"},
     {"en": "Twelve private units on a hillside in San Lorenzo, sharing a pool and wide views of the forested valley.",
      "es": "Doce unidades privadas en una loma de San Lorenzo, con piscina compartida y amplias vistas al valle boscoso."}),
]

# Card and hero photo per listing, picked by eye so cards in one area don't repeat
# the same shared pool shot. Listings not named here use their first balcony photo.
COVERS = {
    "forest-views-retreat-a": "22_exterior", "forest-views-retreat-b": "09_photo",
    "forest-views-retreat-c": "22_backyard", "forest-views-retreat-d": "18_backyard",
    "forest-views-retreat-e": "29_backyard", "forest-views-retreat-f": "18_exterior",
    "forest-views-retreat-g": "23_backyard", "forest-views-retreat-h": "26_exterior",
    "forest-views-retreat-i": "38_exterior", "forest-views-retreat-j": "21_backyard",
    "forest-views-retreat-k": "36_exterior", "forest-views-retreat-l": "30_balcony",
    "navarro-getaway-cabin-f": "02_photo", "navarro-getaway-container-a": "16_pool",
    "navarro-getaway-container-b": "09_exterior", "navarro-getaway-container-c": "09_exterior",
}
HOME_HERO = ("rooftop-cabin-view", "17_balcony")

# Home page quotes: five-star reviews from reviews-sample.md, one per listing.
HOME_QUOTES = [
    ("rooftop-cabin-view", "Katelynn"), ("forest-views-retreat-b", "Cynthia"),
    ("views-of-gurabo-d", "Ethan"), ("navarro-getaway-container-b", "Mabel"),
    ("forest-views-retreat-g", "Ashley"), ("views-of-gurabo-c", "Felicia"),
    ("navarro-getaway-cabin-d", "Keisha Marieliz"), ("forest-views-retreat-h", "Richard"),
    ("gurabo-g-views", "Victoria"),
]

# Interface wording. Listing content (descriptions, amenities, rules, quotes) is translated
# through translations-es.json instead.
UI = {
    "en": {
        "tagline": "Countryside stays in Puerto Rico",
        "skip": "Skip to main content",
        "nav_label": "Main", "nav_top": "Top rated", "nav_reviews": "Reviews", "nav_stays": "All stays",
        "switch_text": "Español", "switch_label": "Ver esta página en español",
        "footer_host": "hosted by Felix in Gurabo, Navarro and San Lorenzo, Puerto Rico.",
        "footer_airbnb": "Every booking, price and calendar is handled on Airbnb. Ratings and reviews are from Airbnb as of November 2026.",
        "footer_profile": "See Felix's host profile on Airbnb",
        "out_of_5": "out of 5", "reviews": "{n} reviews", "stars_label": "{n} out of 5 stars",
        "guest_favorite": "Guest favorite",
        "carousel_label": "Photos of our stays", "pause": "Pause slideshow", "play": "Play slideshow",
        "h1": "Quiet countryside stays in the hills of Puerto Rico",
        "hero_p": "25 private cabins, shipping-container stays and apartments in Gurabo, Navarro and San Lorenzo, each for up to two guests. Mountain views, coquí frogs at night, and San Juan about 40 minutes away.",
        "hero_btn": "Browse all 25 stays",
        "facts_label": "About the host",
        "fact_reviews": "guest reviews on Airbnb", "fact_rating": "Felix's host rating",
        "fact_years_n": "{n} years", "fact_years": "hosting on Airbnb",
        "fact_areas_n": "3 areas",
        "top_h": "Top rated stays", "top_lede": "The six highest-rated stays.",
        "method_summary": "How we picked these",
        "method": "A listing with a 4.9 from 20 reviews has less evidence than a 4.8 from 116, so each listing's Airbnb star rating is pulled toward the average of all 25 listings ({avg}) as if it had {prior} extra average reviews. Listings with many reviews keep close to their own rating; newer ones need consistently high stars to rank. The top {top} by that weighted score are shown. Ratings and review counts are from Airbnb, November 2026.",
        "rev_h": "What guests say", "rev_lede": "Recent five-star reviews from Airbnb, a few from each area.",
        "stays_h": "All stays",
        "stays_lede": "Pick a stay to see every photo, the amenities and the house rules. Dates and prices are on each stay's Airbnb page.",
        "n_stays": "{n} stays",
        "home_title": "Countryside stays in Puerto Rico",
        "home_desc": "25 private cabins, container stays and apartments in Gurabo, Navarro and San Lorenzo, Puerto Rico, hosted by Felix. Book on Airbnb.",
        "crumbs": "Breadcrumb", "home": "Home",
        "open_photo": "Open photo {i} of {n}", "show_all": "Show all {n} photos",
        "about_h": "About this stay", "sleep_h": "Where you'll sleep", "amen_h": "Amenities",
        "not_included": "Not included: {items}.", "photos_h": "All {n} photos",
        "mentions": "Guests mention:", "no_quotes": "Read this stay's reviews on Airbnb.",
        "all_reviews": "Read all {n} reviews on Airbnb",
        "rules_h": "House rules and safety", "book_label": "Book this stay",
        "up_to": "Up to {n} guests", "book_btn": "Check dates and book on Airbnb",
        "book_note": "Prices depend on your dates and are shown on Airbnb. You book and pay through Airbnb.",
        "more_h": "More stays in {area}", "book_short": "Book on Airbnb",
        "viewer": "Photo viewer", "close": "Close photo viewer", "prev": "Previous photo", "next": "Next photo",
        "alt_room": "{room} at {title}", "alt_n": "{title}, photo {i}",
        "map_h": "Where we are",
        "map_lede": "All three areas sit in the hills south of San Juan, about 40 minutes from the airport. Pins mark each area, not exact addresses; Airbnb shares the exact location after you book.",
        "map_label": "Map of the three areas: Gurabo, Navarro and San Lorenzo. The same information is in the list next to it.",
        "map_list_label": "The three areas",
        "map_town": {"gurabo": "Gurabo", "navarro": "Navarro, between Gurabo and San Lorenzo", "san-lorenzo": "San Lorenzo"},
        "map_see": "See the {n} stays", "map_noscript": "The map needs JavaScript. The list of areas has the same information.",
        "locale": "en_US",
    },
    "es": {
        "tagline": "Estadías en el campo de Puerto Rico",
        "skip": "Saltar al contenido principal",
        "nav_label": "Principal", "nav_top": "Mejor valorados", "nav_reviews": "Reseñas", "nav_stays": "Todos los alojamientos",
        "switch_text": "English", "switch_label": "View this page in English",
        "footer_host": "con Felix como anfitrión en Gurabo, Navarro y San Lorenzo, Puerto Rico.",
        "footer_airbnb": "Todas las reservas, los precios y la disponibilidad se manejan en Airbnb. Las calificaciones y reseñas son de Airbnb a noviembre de 2026.",
        "footer_profile": "Ver el perfil de Felix como anfitrión en Airbnb",
        "out_of_5": "de 5", "reviews": "{n} reseñas", "stars_label": "{n} de 5 estrellas",
        "guest_favorite": "Favorito de los huéspedes",
        "carousel_label": "Fotos de nuestros alojamientos", "pause": "Pausar las fotos", "play": "Reanudar las fotos",
        "h1": "Estadías tranquilas en las lomas de Puerto Rico",
        "hero_p": "25 cabañas, contenedores y apartamentos privados en Gurabo, Navarro y San Lorenzo, cada uno para un máximo de dos huéspedes. Vistas a las montañas, el canto del coquí por la noche y San Juan a unos 40 minutos.",
        "hero_btn": "Ver los 25 alojamientos",
        "facts_label": "Sobre el anfitrión",
        "fact_reviews": "reseñas de huéspedes en Airbnb", "fact_rating": "calificación de Felix como anfitrión",
        "fact_years_n": "{n} años", "fact_years": "como anfitrión en Airbnb",
        "fact_areas_n": "3 áreas",
        "top_h": "Los alojamientos más valorados", "top_lede": "Los seis alojamientos con mejor calificación.",
        "method_summary": "Cómo los escogimos",
        "method": "Un alojamiento con 4.9 de 20 reseñas tiene menos evidencia que uno con 4.8 de 116, así que la calificación de cada alojamiento en Airbnb se acerca al promedio de los 25 ({avg}) como si tuviera {prior} reseñas promedio adicionales. Los que tienen muchas reseñas se quedan cerca de su propia calificación; los más nuevos necesitan calificaciones altas de forma constante para subir. Se muestran los {top} mejores según esa puntuación. Calificaciones y número de reseñas de Airbnb, noviembre de 2026.",
        "rev_h": "Lo que dicen los huéspedes", "rev_lede": "Reseñas recientes de cinco estrellas en Airbnb, algunas de cada área.",
        "stays_h": "Todos los alojamientos",
        "stays_lede": "Escoja un alojamiento para ver todas las fotos, las comodidades y las reglas de la casa. Las fechas y los precios están en la página de Airbnb de cada alojamiento.",
        "n_stays": "{n} alojamientos",
        "home_title": "Estadías en el campo de Puerto Rico",
        "home_desc": "25 cabañas, contenedores y apartamentos privados en Gurabo, Navarro y San Lorenzo, Puerto Rico, con Felix como anfitrión. Reserve en Airbnb.",
        "crumbs": "Ruta de navegación", "home": "Inicio",
        "open_photo": "Abrir la foto {i} de {n}", "show_all": "Ver las {n} fotos",
        "about_h": "Sobre este alojamiento", "sleep_h": "Dónde dormirá", "amen_h": "Comodidades",
        "not_included": "No incluye: {items}.", "photos_h": "Las {n} fotos",
        "mentions": "Los huéspedes mencionan:", "no_quotes": "Lea las reseñas de este alojamiento en Airbnb.",
        "all_reviews": "Leer las {n} reseñas en Airbnb",
        "rules_h": "Reglas de la casa y seguridad", "book_label": "Reservar este alojamiento",
        "up_to": "Hasta {n} huéspedes", "book_btn": "Ver fechas y reservar en Airbnb",
        "book_note": "Los precios dependen de las fechas y se muestran en Airbnb. Usted reserva y paga a través de Airbnb.",
        "more_h": "Más alojamientos en {area}", "book_short": "Reservar en Airbnb",
        "viewer": "Visor de fotos", "close": "Cerrar el visor de fotos", "prev": "Foto anterior", "next": "Foto siguiente",
        "alt_room": "{room} en {title}", "alt_n": "{title}, foto {i}",
        "map_h": "Dónde estamos",
        "map_lede": "Las tres áreas están en las lomas al sur de San Juan, a unos 40 minutos del aeropuerto. Los marcadores señalan cada área, no direcciones exactas; Airbnb comparte la ubicación exacta después de reservar.",
        "map_label": "Mapa de las tres áreas: Gurabo, Navarro y San Lorenzo. La misma información está en la lista de al lado.",
        "map_list_label": "Las tres áreas",
        "map_town": {"gurabo": "Gurabo", "navarro": "Navarro, entre Gurabo y San Lorenzo", "san-lorenzo": "San Lorenzo"},
        "map_see": "Ver los {n} alojamientos", "map_noscript": "El mapa necesita JavaScript. La lista de áreas tiene la misma información.",
        "locale": "es_PR",
    },
}
MONTHS_ES = {"Jan": "ene.", "Feb": "feb.", "Mar": "mar.", "Apr": "abr.", "May": "may.", "Jun": "jun.",
             "Jul": "jul.", "Aug": "ago.", "Sep": "sept.", "Oct": "oct.", "Nov": "nov.", "Dec": "dic."}

e = html.escape
LANG = "en"
ES = json.load(open(TRANSLATIONS, encoding="utf-8"))
MISSING = set()


def og_image(name, src):
    """1200x630 link-preview photo cropped from a web copy; written once, reused after."""
    out = os.path.join(SITE, "og", name + ".jpg")
    if not os.path.exists(out) or os.path.getmtime(out) < os.path.getmtime(src):
        os.makedirs(os.path.dirname(out), exist_ok=True)
        with Image.open(src) as im:
            im = im.convert("RGB")
            w, h = OG_SIZE
            scale = max(w / im.width, h / im.height)
            im = im.resize((round(im.width * scale), round(im.height * scale)), Image.LANCZOS)
            left, top = (im.width - w) // 2, (im.height - h) // 2
            im.crop((left, top, left + w, top + h)).save(out, "JPEG", quality=82, optimize=True, progressive=True)
    return f"og/{name}.jpg"


def photo_url(x, photo):
    return f"{SITE_URL}photos/{x['folder']}/{photo['stem']}.jpg"


def jsonld(data):
    text = json.dumps(data, ensure_ascii=False, indent=1).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{text}\n</script>'


def version(path):
    """Short content hash so browsers fetch the new CSS/JS after each change."""
    return hashlib.md5(open(os.path.join(SITE, path), "rb").read()).hexdigest()[:8]


def u(key, **kw):
    """Interface text in the current language."""
    return UI[LANG][key].format(**kw)


def t(text):
    """Listing content in the current language; English text is the key."""
    if LANG == "en" or not text:
        return text
    key = " ".join(text.replace(" ", " ").split())
    if key in ES:
        return ES[key]
    times = re.fullmatch(r"(\d+:\d+) ([AP])M - (\d+:\d+) ([AP])M", key)
    if times:
        a, ap, b, bp = times.groups()
        return f"{a} {ap.lower()}. m. - {b} {bp.lower()}. m."
    MISSING.add(key)
    return text


def date(d):
    if LANG == "en":
        return d
    mon, year = d.split()
    return f"{MONTHS_ES[mon]} {year}"


def area_of(title):
    if title.startswith("Navarro"):
        return "navarro"
    if title.startswith("Forest Views"):
        return "san-lorenzo"
    return "gurabo"


def load_listings():
    listings = json.load(open(DATA, encoding="utf-8"))
    folders = [os.path.splitext(f)[0] for f in os.listdir(MANIFESTS) if f.endswith(".json")]
    for x in listings:
        x["folder"] = next(f for f in folders if f.endswith("_" + x["id"]))
        x["slug"] = x["folder"].rsplit("_", 1)[0]
        x["area"] = area_of(x["title"])
        x["reviews"] = int(x["review_count"])
        manifest = json.load(open(os.path.join(MANIFESTS, x["folder"] + ".json"), encoding="utf-8"))
        photos = []
        for i, p in enumerate(manifest["photos"]):
            stem = os.path.splitext(p["file"])[0]
            with Image.open(os.path.join(SITE, "photos", x["folder"], stem + "-sm.jpg")) as im:
                w, h = im.size
            photos.append({"stem": stem, "room": p.get("room") or "", "w": w, "h": h, "n": i + 1, "title": x["title"]})
        x["photo_list"] = photos
        cover = COVERS.get(x["slug"]) or next((p["stem"] for p in photos if "balcony" in p["stem"]), photos[0]["stem"])
        x["cover"] = next(p for p in photos if p["stem"] == cover)
    total = sum(x["reviews"] for x in listings)
    avg = sum(x["rating"] * x["reviews"] for x in listings) / total
    for x in listings:
        x["score"] = (x["reviews"] * x["rating"] + PRIOR_REVIEWS * avg) / (x["reviews"] + PRIOR_REVIEWS)
    return listings, avg


REVIEW_LINE = re.compile(r"^- (?P<who>.+?), (?P<stars>\d)★, (?P<date>[A-Z][a-z]{2} \d{4})(?: \([^)]*\))?: (?P<text>.*)$")


def load_reviews():
    """Return {listing_id: {"mentions": [...], "quotes": [...]}} from the review sample."""
    out, current = {}, None
    for line in open(REVIEWS, encoding="utf-8"):
        line = line.rstrip()
        head = re.match(r"^## .+\((\d+)\)$", line)
        if head:
            current = out.setdefault(head.group(1), {"mentions": [], "quotes": []})
            continue
        if current is None:
            continue
        if line.startswith("Guests mention:"):
            current["mentions"] = [m.strip() for m in line.split(":", 1)[1].split(",")]
            continue
        m = REVIEW_LINE.match(line)
        if not m or not m.group("text").startswith('"'):
            continue
        text = m.group("text")
        quote = text[1:text.rindex('"')] if text.count('"') >= 2 else text[1:]
        parts = m.group("who").split(", ", 1)
        current["quotes"].append({"name": parts[0], "place": parts[1] if len(parts) > 1 else "",
                                  "stars": int(m.group("stars")), "date": m.group("date"), "text": quote})
    return out


def alt(photo):
    if photo["room"]:
        return u("alt_room", room=t(photo["room"]), title=photo["title"])
    return u("alt_n", title=photo["title"], i=photo["n"])


def img(x, photo, asset, cls="", sizes="(max-width: 700px) 100vw, 33vw", eager=False, decorative=False):
    base = f"{asset}photos/{x['folder']}/{photo['stem']}"
    text = "" if decorative else e(alt(photo))
    return (f'<img src="{base}-sm.jpg" srcset="{base}-sm.jpg 640w, {base}.jpg 1600w" '
            f'sizes="{sizes}" width="{photo["w"]}" height="{photo["h"]}" alt="{text}"'
            f'{"" if eager else " loading=\"lazy\""} decoding="async"{f" class=\"{cls}\"" if cls else ""}>')


def stars(rating, reviews):
    if rating < MIN_SHOWN_RATING:
        return f'<span class="rating">{u("reviews", n=reviews)}</span>'
    return (f'<span class="rating"><span aria-hidden="true">★</span> {rating:.2f}'
            f'<span class="sr-only"> {u("out_of_5")}</span> · {u("reviews", n=reviews)}</span>')


def page(title, description, body, asset, base, here, active="", og="", head_extra=""):
    """here: page path relative to the language root, used for the language switch and hreflang."""
    other = "es" if LANG == "en" else "en"
    en_url, es_url = f"{asset}{here}", f"{asset}es/{here}"
    switch = es_url if other == "es" else en_url
    en_abs, es_abs = f"{SITE_URL}{here}".replace("index.html", ""), f"{SITE_URL}es/{here}".replace("index.html", "")
    canonical = en_abs if LANG == "en" else es_abs
    other_locale = UI[other]["locale"]
    return f"""<!doctype html>
<html lang="{LANG}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{canonical}">
<link rel="alternate" hreflang="en" href="{en_abs}">
<link rel="alternate" hreflang="es" href="{es_abs}">
<link rel="alternate" hreflang="x-default" href="{en_abs}">
{f'<meta name="google-site-verification" content="{GOOGLE_VERIFICATION}">' if here == "index.html" and LANG == "en" else ""}
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:url" content="{canonical}">
<meta property="og:image" content="{SITE_URL}{og}">
<meta property="og:image:width" content="{OG_SIZE[0]}">
<meta property="og:image:height" content="{OG_SIZE[1]}">
<meta property="og:locale" content="{u("locale")}">
<meta property="og:locale:alternate" content="{other_locale}">
<meta name="twitter:card" content="summary_large_image">
{head_extra}
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,600&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{asset}css/site.css?v={version("css/site.css")}">
</head>
<body>
<a class="skip" href="#main">{u("skip")}</a>
<div class="beach" aria-hidden="true">
  <svg class="beach-sun" viewBox="0 0 100 100" focusable="false"><circle cx="50" cy="50" r="50"/></svg>
  <svg class="beach-palms" viewBox="0 0 1200 260" preserveAspectRatio="xMaxYMax meet" focusable="false">
    <g class="palm palm-a"><path d="M1010 260 C1004 200 1000 140 1012 70 L1020 70 C1010 140 1016 200 1024 260 Z"/><path d="M1016 72 C980 40 930 36 890 58 C935 50 975 58 1016 80 Z M1016 72 C1040 30 1090 18 1130 34 C1085 36 1050 52 1018 82 Z M1016 72 C990 30 1000 4 1020 0 C1010 24 1012 46 1020 78 Z M1016 72 C1060 60 1110 76 1140 110 C1100 88 1060 82 1016 82 Z M1016 72 C970 70 930 92 912 126 C945 100 980 88 1016 84 Z"/></g>
    <g class="palm palm-b"><path d="M1120 260 C1118 214 1124 170 1140 128 L1146 130 C1134 172 1130 214 1134 260 Z"/><path d="M1142 130 C1116 106 1078 104 1050 120 C1084 114 1112 120 1142 136 Z M1142 130 C1160 100 1196 92 1224 104 C1190 106 1166 118 1144 138 Z M1142 130 C1176 124 1206 140 1222 166 C1196 148 1170 142 1142 138 Z M1142 130 C1110 132 1084 150 1074 174 C1096 154 1120 144 1142 140 Z"/></g>
  </svg>
  <svg class="wave wave-3" viewBox="0 0 2400 120" preserveAspectRatio="none" focusable="false"><path d="M0 60 Q150 20 300 60 T600 60 T900 60 T1200 60 T1500 60 T1800 60 T2100 60 T2400 60 V120 H0 Z"/></svg>
  <svg class="wave wave-2" viewBox="0 0 2400 120" preserveAspectRatio="none" focusable="false"><path d="M0 70 Q200 30 400 70 T800 70 T1200 70 T1600 70 T2000 70 T2400 70 V120 H0 Z"/></svg>
  <svg class="wave wave-1" viewBox="0 0 2400 120" preserveAspectRatio="none" focusable="false"><path d="M0 80 Q100 55 200 80 T400 80 T600 80 T800 80 T1000 80 T1200 80 T1400 80 T1600 80 T1800 80 T2000 80 T2200 80 T2400 80 V120 H0 Z"/></svg>
  <div class="sand"></div>
</div>
<header class="site-header">
  <div class="wrap header-row">
    <a class="brand" href="{base}index.html">{SITE_NAME}<span>{u("tagline")}</span></a>
    <nav aria-label="{u("nav_label")}">
      <a href="{base}index.html#top-rated">{u("nav_top")}</a>
      <a href="{base}index.html#reviews">{u("nav_reviews")}</a>
      <a href="{base}index.html#stays">{u("nav_stays")}</a>
    </nav>
    <a class="lang-switch" href="{switch}" hreflang="{other}" lang="{other}" aria-label="{u("switch_label")}"><span aria-hidden="true">{other.upper()} · </span>{u("switch_text")}</a>
  </div>
</header>
<main id="main" tabindex="-1">
{body}
</main>
<footer class="site-footer">
  <div class="wrap">
    <p><strong>{SITE_NAME}</strong> · {u("footer_host")}</p>
    <p>{u("footer_airbnb")}</p>
    <p><a href="{HOST_PROFILE}" rel="noopener">{u("footer_profile")}</a></p>
  </div>
</footer>
<script src="{asset}js/site.js?v={version("js/site.js")}" defer></script>
</body>
</html>
"""


def card(x, asset, base, heading="h3"):
    badge = f'<span class="badge">{u("guest_favorite")}</span>' if x["guest_favorite"] else ""
    # The photo is decorative here: the title, type and rating already name the stay.
    return f"""<article class="card">
  <a href="{base}stays/{x['slug']}.html" class="card-link">
    <div class="card-media">{img(x, x['cover'], asset, decorative=True)}{badge}</div>
    <div class="card-body">
      <{heading} class="card-title">{e(x['title'])}</{heading}>
      <p class="card-meta">{e(t(x['property_type']))} · {e(x['location_name'])}</p>
      <p class="card-meta">{stars(x['rating'], x['reviews'])}</p>
    </div>
  </a>
</article>"""


def quote_block(q, x=None, base=""):
    place = f", {e(q['place'])}" if q["place"] else ""
    stay = f' · <a href="{base}stays/{x["slug"]}.html">{e(x["title"])}</a>' if x else ""
    return f"""<figure class="quote">
  <p class="quote-stars"><span aria-hidden="true">{'★' * q['stars']}</span><span class="sr-only">{u("stars_label", n=q['stars'])}</span></p>
  <blockquote><p>{e(t(q['text']))}</p></blockquote>
  <figcaption>{e(q['name'])}{place} · {e(date(q['date']))}{stay}</figcaption>
</figure>"""


def build_home(listings, avg, reviews):
    asset = "" if LANG == "en" else "../"
    base = ""
    by_slug = {x["slug"]: x for x in listings}
    top = sorted((x for x in listings if x["rating"] >= MIN_SHOWN_RATING), key=lambda x: (-round(x["score"], 3), -x["reviews"]))[:TOP_COUNT]
    hero_x = by_slug[HOME_HERO[0]]
    hero_p = next(p for p in hero_x["photo_list"] if p["stem"] == HOME_HERO[1])

    quotes = []
    for slug, name in HOME_QUOTES:
        x = by_slug[slug]
        if x["rating"] < MIN_SHOWN_RATING:
            continue
        q = next(q for q in reviews[x["id"]]["quotes"] if q["name"] == name)
        quotes.append(quote_block(q, x, base))

    areas = []
    for key, name, blurb in AREAS:
        group = sorted((x for x in listings if x["area"] == key), key=lambda x: x["title"])
        areas.append(f"""<section class="area" id="{key}" aria-labelledby="{key}-h">
  <div class="area-head">
    <h3 id="{key}-h">{e(name[LANG])} <span class="count">{u("n_stays", n=len(group))}</span></h3>
    <p>{e(blurb[LANG])}</p>
  </div>
  <div class="grid">{''.join(card(x, asset, base, 'h4') for x in group)}</div>
</section>""")

    # Hero slideshow: the rooftop view first, then every other stay's cover photo, best rated first.
    # Only the first slide loads with the page; site.js loads the next one just before it shows.
    slides_x = [hero_x] + sorted((x for x in listings if x is not hero_x), key=lambda x: -x["score"])
    slides = []
    for i, x in enumerate(slides_x):
        p = hero_p if i == 0 else x["cover"]
        tag = img(x, p, asset, "hero-img" + (" is-active" if i == 0 else ""), "100vw", eager=i == 0)
        if i:
            tag = tag.replace(' src="', ' data-src="').replace(' srcset="', ' data-srcset="')
        slides.append(f'<figure class="slide" data-title="{e(x["title"])}" data-href="{base}stays/{x["slug"]}.html" '
                      f'data-area="{e(x["location_name"])}">{tag}</figure>')
    first = slides_x[0]

    # Map: one pin per area at the average of its listings' Airbnb pins (which Airbnb itself offsets).
    pins, map_list = [], []
    for key, name, _ in AREAS:
        group = [x for x in listings if x["area"] == key]
        lat = sum(x["lat"] for x in group) / len(group)
        lng = sum(x["lng"] for x in group) / len(group)
        pins.append({"id": key, "name": name[LANG], "town": UI[LANG]["map_town"][key], "lat": round(lat, 3), "lng": round(lng, 3),
                     "href": f"#{key}", "link": u("map_see", n=len(group))})
        map_list.append(f'<li><strong>{e(name[LANG])}</strong><span>{e(UI[LANG]["map_town"][key])}</span>'
                        f'<a href="#{key}">{u("map_see", n=len(group))}</a></li>')
    map_list = "".join(map_list)
    map_data = json.dumps(pins, ensure_ascii=False).replace("</", "<\\/")

    body = f"""<section class="hero" aria-roledescription="carousel" aria-label="{u("carousel_label")}">
  <div class="slides">{''.join(slides)}</div>
  <div class="hero-shade"></div>
  <div class="hero-caption">
    <a class="slide-link" href="{base}stays/{first['slug']}.html"><span class="slide-title">{e(first['title'])}</span> · <span class="slide-area">{e(first['location_name'])}</span></a>
    <button type="button" class="slide-pause" aria-label="{u("pause")}" data-pause="{u("pause")}" data-play="{u("play")}" hidden>❚❚</button>
  </div>
  <div class="wrap hero-text">
    <h1>{u("h1")}</h1>
    <p>{u("hero_p")}</p>
    <a class="btn" href="#stays">{u("hero_btn")}</a>
  </div>
</section>

<section class="facts wrap" aria-label="{u("facts_label")}">
  <div><strong>{HOST_FACTS['reviews']}</strong><span>{u("fact_reviews")}</span></div>
  <div><strong>{HOST_FACTS['rating']} <span aria-hidden="true">★</span></strong><span>{u("fact_rating")}</span></div>
  <div><strong>{u("fact_years_n", n=HOST_FACTS['years'])}</strong><span>{u("fact_years")}</span></div>
  <div><strong>{u("fact_areas_n")}</strong><span>Gurabo, Navarro, San Lorenzo</span></div>
</section>

<section class="wrap section" id="top-rated" aria-labelledby="top-h">
  <h2 id="top-h">{u("top_h")}</h2>
  <p class="lede">{u("top_lede")}</p>
  <div class="grid">{''.join(card(x, asset, base) for x in top)}</div>
  <details class="method">
    <summary>{u("method_summary")}</summary>
    <p>{u("method", avg=f"{avg:.2f}", prior=PRIOR_REVIEWS, top=TOP_COUNT)}</p>
  </details>
</section>

<section class="reviews-band" id="reviews" aria-labelledby="rev-h">
  <div class="wrap section">
    <h2 id="rev-h">{u("rev_h")}</h2>
    <p class="lede">{u("rev_lede")}</p>
    <div class="quotes">{''.join(quotes)}</div>
  </div>
</section>

<section class="wrap section" id="map" aria-labelledby="map-h">
  <h2 id="map-h">{u("map_h")}</h2>
  <p class="lede">{u("map_lede")}</p>
  <div class="map-wrap">
    <div id="area-map" class="area-map" role="region" aria-label="{u("map_label")}"><noscript><p>{u("map_noscript")}</p></noscript></div>
    <ul class="map-list" aria-label="{u("map_list_label")}">{map_list}</ul>
  </div>
  <script type="application/json" id="map-data">{map_data}</script>
</section>

<section class="wrap section" id="stays" aria-labelledby="stays-h">
  <h2 id="stays-h">{u("stays_h")}</h2>
  <p class="lede">{u("stays_lede")}</p>
  {''.join(areas)}
</section>"""
    home_url = SITE_URL if LANG == "en" else f"{SITE_URL}es/"
    graph = {"@context": "https://schema.org", "@graph": [
        {"@type": "WebSite", "@id": f"{SITE_URL}#website", "name": SITE_NAME, "url": SITE_URL, "inLanguage": ["en", "es"]},
        {"@type": "Organization", "@id": f"{SITE_URL}#org", "name": SITE_NAME, "url": SITE_URL,
         "description": UI["en"]["home_desc"], "sameAs": [HOST_PROFILE],
         "areaServed": [{"@type": "City", "name": n} for n in ("Gurabo", "San Lorenzo")]},
        {"@type": "ItemList", "name": u("stays_h"), "url": home_url, "numberOfItems": len(listings),
         "itemListElement": [{"@type": "ListItem", "position": i + 1, "url": f"{home_url}stays/{x['slug']}.html", "name": x["title"]}
                             for i, x in enumerate(sorted(listings, key=lambda x: x["title"]))]},
    ]}
    og = og_image("home", os.path.join(SITE, "photos", hero_x["folder"], hero_p["stem"] + ".jpg"))
    leaflet = ('<link rel="stylesheet" href="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.css">\n'
               '<script src="https://cdnjs.cloudflare.com/ajax/libs/leaflet/1.9.4/leaflet.min.js" defer></script>\n')
    return page(f"{SITE_NAME} · {u('home_title')}", u("home_desc"), body, asset, base, "index.html", "home",
                og=og, head_extra=leaflet + jsonld(graph))


def render_description(text):
    lines = [l.strip() for l in text.split("\n")]
    out, items = [], []

    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{e(t(i))}</li>" for i in items) + "</ul>")
            items.clear()

    for i, line in enumerate(lines):
        nxt = next((l for l in lines[i + 1:] if l), "")
        if not line:
            flush()
        elif re.fullmatch(r"\*\*(.+)\*\*", line):
            flush()
            out.append(f"<h3>{e(t(line.strip('*')))}</h3>")
        elif line.startswith("-"):
            items.append(line.lstrip("-• ").strip())
        elif len(line) < 40 and not line.endswith((".", "!", ":")) and nxt.startswith("-"):
            flush()
            out.append(f"<h3>{e(t(line))}</h3>")
        else:
            flush()
            out.append(f"<p>{e(t(line))}</p>")
    flush()
    return "\n".join(out)


def build_listing(x, listings, reviews):
    asset = "../" if LANG == "en" else "../../"
    base = "../"
    url = x["url"]
    photos = x["photo_list"]
    n = len(photos)
    # Cover, then the first photo of each other room type, so the mosaic isn't four kitchen shots.
    mosaic, rooms = [x["cover"]], {x["cover"]["stem"].split("_", 1)[1]}
    for p in photos:
        room = p["stem"].split("_", 1)[1]
        if len(mosaic) < 5 and room not in rooms and room not in ("photo", "additional-photos"):
            mosaic.append(p)
            rooms.add(room)
    rest = [p for p in photos if p not in mosaic]
    while len(mosaic) < 5 and rest:
        mosaic.append(rest.pop(len(rest) // 2 if len(mosaic) % 2 else len(rest) // 4))
    mosaic_html = "".join(
        f'<button class="m m{i}" type="button" data-index="{p["n"] - 1}" aria-label="{u("open_photo", i=p["n"], n=n)}: {e(alt(p))}">'
        f'{img(x, p, asset, "", "(max-width: 700px) 100vw, 50vw" if i == 0 else "25vw", eager=i == 0, decorative=True)}</button>'
        for i, p in enumerate(mosaic))
    gallery = "".join(
        f'<li><button type="button" data-index="{p["n"] - 1}" aria-label="{u("open_photo", i=p["n"], n=n)}: {e(alt(p))}">'
        f'{img(x, p, asset, "", "(max-width: 700px) 50vw, 25vw", decorative=True)}</button></li>'
        for p in photos)
    lightbox_data = json.dumps([{"src": f"{asset}photos/{x['folder']}/{p['stem']}.jpg", "alt": alt(p)} for p in photos],
                               ensure_ascii=False).replace("</", "<\\/")

    highlights = "".join(f"<li><strong>{e(t(h['headline']))}</strong><span>{e(t(h['body']))}</span></li>" for h in x["highlights"])
    sleeping = "".join(f"<li><strong>{e(t(s['room']))}</strong><span>{e(', '.join(t(b) for b in s['beds']))}</span></li>" for s in x["sleeping"])
    amen_groups = []
    for g in x["amenities"]:
        items = [i for i in g["items"] if i.get("available")]
        if items and g["group"] != "Not included":
            amen_groups.append(f"<div><h3>{e(t(g['group']))}</h3><ul>" + "".join(f"<li>{e(t(i['title']))}</li>" for i in items) + "</ul></div>")
    missing = [t(i["title"].split(" (")[0]) for g in x["amenities"] for i in g["items"] if not i.get("available")]
    missing_html = f'<p class="note">{e(u("not_included", items=", ".join(missing)))}</p>' if missing else ""

    def rule_list(groups):
        out = []
        for g in groups:
            lis = "".join(f"<li>{e(t(i['title']))}{(': ' + e(t(i['detail'].strip()))) if i.get('detail') else ''}</li>" for i in g["items"])
            out.append((f"<h3>{e(t(g['group']))}</h3>" if g.get('group') else "") + f"<ul>{lis}</ul>")
        return "".join(out)

    cats = "".join(
        f'<div class="cat"><span>{e(t(k))}</span><span class="bar" aria-hidden="true"><i style="width:{float(v) / 5 * 100:.0f}%"></i></span><span>{e(v)}</span></div>'
        for k, v in x["category_ratings"].items()) if x["rating"] >= MIN_SHOWN_RATING else ""
    rv = reviews.get(x["id"], {"mentions": [], "quotes": []})
    good = [q for q in rv["quotes"] if q["stars"] >= 4]
    quotes = "".join(quote_block(q) for q in good) or f"<p>{u('no_quotes')}</p>"
    mentions = ""
    if rv["mentions"]:
        chips = "".join(f'<li class="chip">{e(t(m.split(" (")[0]))} ({m.split(" (")[1]}</li>' if " (" in m else f'<li class="chip">{e(t(m))}</li>'
                        for m in rv["mentions"])
        mentions = f'<div class="mentions"><p>{u("mentions")}</p><ul>{chips}</ul></div>'

    same = sorted((y for y in listings if y["area"] == x["area"] and y is not x), key=lambda y: -y["score"])[:3]
    area_name = next(nm[LANG] for k, nm, _ in AREAS if k == x["area"])
    badge = f' · <span class="badge inline">{u("guest_favorite")}</span>' if x["guest_favorite"] else ""
    overview = [t(o) for o in x["overview"]]

    body = f"""<div class="wrap">
  <nav class="crumbs" aria-label="{u("crumbs")}"><a href="{base}index.html">{u("home")}</a> / <a href="{base}index.html#{x['area']}">{e(area_name)}</a> / <span aria-current="page">{e(x['title'])}</span></nav>
  <h1 class="stay-title">{e(x['title'])}</h1>
  <p class="stay-meta">{stars(x['rating'], x['reviews'])}{badge} · {e(t(x['overview_title']))}</p>
  <div class="mosaic">{mosaic_html}<a class="all-photos" href="#photos">{u("show_all", n=n)}</a></div>

  <div class="stay-layout">
    <div class="stay-main">
      <section class="block" aria-labelledby="overview-h">
        <h2 id="overview-h">{e(t(x['property_type']))} · {e(' · '.join(overview))}</h2>
        <ul class="highlights">{highlights}</ul>
      </section>
      <section class="block desc" aria-labelledby="about-h">
        <h2 id="about-h">{u("about_h")}</h2>
        {render_description(x['description'])}
      </section>
      <section class="block" aria-labelledby="sleep-h">
        <h2 id="sleep-h">{u("sleep_h")}</h2>
        <ul class="highlights">{sleeping}</ul>
      </section>
      <section class="block" aria-labelledby="amen-h">
        <h2 id="amen-h">{u("amen_h")}</h2>
        <div class="amenities">{''.join(amen_groups)}</div>
        {missing_html}
      </section>
      <section class="block" id="photos" aria-labelledby="photos-h">
        <h2 id="photos-h">{u("photos_h", n=n)}</h2>
        <ul class="gallery">{gallery}</ul>
      </section>
      <section class="block" aria-labelledby="rev-h">
        <h2 id="rev-h">{stars(x['rating'], x['reviews'])}</h2>
        <div class="cats">{cats}</div>
        {mentions}
        <div class="quotes two">{quotes}</div>
        <p><a href="{url}/reviews" rel="noopener">{u("all_reviews", n=x['reviews'])}</a></p>
      </section>
      <section class="block rules" aria-labelledby="rules-h">
        <h2 id="rules-h">{u("rules_h")}</h2>
        <div class="two-col">
          <div>{rule_list(x['house_rules'])}</div>
          <div>{rule_list(x['safety'])}</div>
        </div>
      </section>
    </div>
    <aside class="book" aria-label="{u("book_label")}">
      <div class="book-card">
        <p class="book-rating">{stars(x['rating'], x['reviews'])}</p>
        <p>{u("up_to", n=x['capacity'])} · {e(' · '.join(overview[1:]))}</p>
        <a class="btn block" href="{url}" rel="noopener">{u("book_btn")}</a>
        <p class="note">{u("book_note")}</p>
      </div>
    </aside>
  </div>

  <section class="section" aria-labelledby="more-h">
    <h2 id="more-h">{u("more_h", area=e(area_name))}</h2>
    <div class="grid">{''.join(card(y, asset, base) for y in same)}</div>
  </section>
</div>
<div class="mobile-book"><span>{stars(x['rating'], x['reviews'])}</span><a class="btn" href="{url}" rel="noopener">{u("book_short")}</a></div>
<dialog class="lightbox" aria-label="{u("viewer")}">
  <img alt="">
  <p class="lb-count" aria-live="polite"></p>
  <button type="button" class="lb-close" aria-label="{u("close")}">×</button>
  <button type="button" class="lb-prev" aria-label="{u("prev")}">‹</button>
  <button type="button" class="lb-next" aria-label="{u("next")}">›</button>
</dialog>
<script type="application/json" id="photo-data">{lightbox_data}</script>"""
    first_line = t(x["description"].split("\n")[0].strip())
    if len(first_line) > 155:
        first_line = first_line[:152].rsplit(" ", 1)[0].rstrip(",.;:") + "…"
    page_url = f"{SITE_URL}{'' if LANG == 'en' else 'es/'}stays/{x['slug']}.html"
    amenities = [t(i["title"]) for g in x["amenities"] if g["group"] != "Not included" for i in g["items"] if i.get("available")]
    rental = {
        "@context": "https://schema.org", "@type": "VacationRental",
        "name": x["title"], "url": page_url, "description": t(x["description"].split("\n")[0].strip()),
        "identifier": x["id"], "sameAs": [url],
        "image": [photo_url(x, x["cover"])] + [photo_url(x, p) for p in mosaic[1:4]],
        "address": {"@type": "PostalAddress", "addressLocality": x["location_name"], "addressRegion": "PR", "addressCountry": "US"},
        "geo": {"@type": "GeoCoordinates", "latitude": round(x["lat"], 3), "longitude": round(x["lng"], 3)},
        "containsPlace": {"@type": "Accommodation", "additionalType": t(x["property_type"]),
                          "occupancy": {"@type": "QuantitativeValue", "maxValue": x["capacity"]},
                          "numberOfBedrooms": 1, "numberOfBathroomsTotal": 1,
                          "amenityFeature": [{"@type": "LocationFeatureSpecification", "name": a, "value": True} for a in amenities]},
        "brand": {"@id": f"{SITE_URL}#org"},
        "inLanguage": LANG,
    }
    og = og_image(x["slug"], os.path.join(SITE, "photos", x["folder"], x["cover"]["stem"] + ".jpg"))
    return page(f"{x['title']} · {area_name} · {SITE_NAME}", first_line, body, asset, base, f"stays/{x['slug']}.html",
                og=og, head_extra=jsonld(rental))


def write_sitemap(listings):
    """sitemap.xml with every page in both languages, each pointing at its translation."""
    paths = [""] + [f"stays/{x['slug']}.html" for x in sorted(listings, key=lambda x: x["slug"])]
    rows = []
    for path in paths:
        en, es = f"{SITE_URL}{path}", f"{SITE_URL}es/{path}"
        alts = (f'<xhtml:link rel="alternate" hreflang="en" href="{en}"/>'
                f'<xhtml:link rel="alternate" hreflang="es" href="{es}"/>'
                f'<xhtml:link rel="alternate" hreflang="x-default" href="{en}"/>')
        rows += [f"  <url><loc>{en}</loc>{alts}</url>", f"  <url><loc>{es}</loc>{alts}</url>"]
    with open(os.path.join(SITE, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?>\n'
                '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">\n'
                + "\n".join(rows) + "\n</urlset>\n")
    # Search engines only read robots.txt at the root of a domain, so this one takes effect
    # once the site has its own domain; until then the sitemap is submitted in Search Console.
    with open(os.path.join(SITE, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n")


def main():
    global LANG
    listings, avg = load_listings()
    reviews = load_reviews()
    for LANG in ("en", "es"):
        out = SITE if LANG == "en" else os.path.join(SITE, "es")
        os.makedirs(os.path.join(out, "stays"), exist_ok=True)
        with open(os.path.join(out, "index.html"), "w", encoding="utf-8") as f:
            f.write(build_home(listings, avg, reviews))
        for x in listings:
            with open(os.path.join(out, "stays", x["slug"] + ".html"), "w", encoding="utf-8") as f:
                f.write(build_listing(x, listings, reviews))
    write_sitemap(listings)
    top = sorted((x for x in listings if x["rating"] >= MIN_SHOWN_RATING), key=lambda x: (-round(x["score"], 3), -x["reviews"]))[:TOP_COUNT]
    print(f"Built index.html and {len(listings)} stay pages in English and Spanish. Average rating {avg:.3f}.")
    for x in top:
        print(f"  top: {x['title']}  {x['rating']} from {x['reviews']}  -> {x['score']:.3f}")
    if MISSING:
        print(f"{len(MISSING)} strings have no Spanish yet and show in English:")
        for s in sorted(MISSING):
            print("  -", s[:110])


if __name__ == "__main__":
    main()
