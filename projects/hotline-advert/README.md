# Hotline Kebab Pizza — 3D advert

A full-screen Three.js advert built in the visual language of the lorry-manoeuvre scene:
dark HUD cards, Barlow Condensed display type, Manrope body, red/yellow brand accents,
modular "building blocks", a guided four-step sequence and a playable/replayable advert.

## Open

```text
http://127.0.0.1:8766/
```

The built app is served from `dist/` by a Python static server on **8766**.
The dashboard is on **8765**; they are separate apps.

## Run / build

```bash
cd "/data/data/com.termux/files/home/Restaurant scrapper/hotline-advert"
node node_modules/vite/bin/vite.js --host 127.0.0.1 --port 4174   # dev
node node_modules/vite/bin/vite.js build                          # -> dist/
```

`node_modules` is symlinked to the lorry project's installed packages (Three.js, Vite,
Barlow Condensed, Manrope). Nothing new was installed.

## How the advert works

- **01 NIGHT** — low wide shot. “The city’s quiet. We’re not.”
- **02 PIZZA** — camera moves to the 3D pizza. 9" £8 · 12" £10 · 16" £14.
- **03 KEBAB** — camera moves to the skewer. Doner & chips £6.50.
- **04 2AM** — wide pull-back. Open till 02:00, every night.
- The sequence loops automatically every 5.2s. **PLAY ADVERT** restarts it.
- The four step chips jump directly to a block.
- Drag on the scene for a small camera parallax.
- The 3D scene includes a CSS-free neon HOTLINE sign, a floating pizza, a doner skewer,
  a red pizza box, a storefront, floor grid, floating cubes, embers, steam and a
  “building-block” night skyline.

## Facts used

From the BS5 dataset (`output/restaurants.csv` / `output/menu_items.csv`) and the Google
Business profile screenshot:

- CSV listing: **Hotline Kebabs**, Just Eat ID **240215**, 72 Stapleton Road, BS5 0RB.
- Menu: 9" pizza £8; 12" £10; 16" £14; lamb doner & chips £6.50; chicken shish & chips
  £6.50; falafel kebab £6.50; Easton Special £12.50.
- Google profile name: **Hotline Kebab Pizza**.
- Open until **02:00**; address 72 Stapleton Road, BS5 0RB.
- Phone used in the ad: **0117 987 2883** (from the screenshot).
  The CSV has **0117 908 8338** — confirm which is current before publishing.
- Ratings were deliberately left out: Google shows 3.9★ (117), Just Eat shows 2.75★ (120).

## Files

- `index.html` — HUD shell.
- `src/main.js` — Three.js scene, pizza, kebab, neon sign, camera sequence.
- `src/style.css` — HUD styling and responsive layout.
- `dist/` — built production app.
