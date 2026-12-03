# How this site is built

The pages in this repository (`index.html`, `stays/`, `es/`, `og/`, `sitemap.xml`) are generated. Don't edit them by hand: change the files below, then rebuild.

| To change | Edit |
|---|---|
| Headings, buttons, menu and other page wording (English and Spanish) | the `UI` section near the top of `build_site.py` |
| A listing's description, amenities, house rules, ratings, Airbnb link | `data/listings-data.json` |
| Spanish text for listing content | `translations-es.json` (keys are the English text) |
| Guest quotes | `data/reviews-sample.md` |
| Which quotes show on the home page, main photos, top-rated count | `HOME_QUOTES`, `COVERS`, `TOP_COUNT` in `build_site.py` |
| Photo order and room labels | `data/photos/<listing-folder>.json` |
| Site address (after buying a domain) | `SITE_URL` in `build_site.py` |
| Rating below which a stay stops showing its stars (now 3.8) | `MIN_SHOWN_RATING` in `build_site.py` |

Rebuild from the repository root (Python 3 with Pillow: `pip install pillow`):

```
python _source/build_site.py
```

Add photos to a listing:

```
python _source/add_photos.py <listing-folder> "<room label>" photo1.jpg photo2.jpg
```

Publish: commit and push to `main`. GitHub Pages updates the live site within a few minutes.

Keep these in place: the `google-site-verification` tag (Search Console), and the WCAG 2.2 AA contrast, alt text and keyboard support. Don't change the design (colors, fonts, layout, animations).
