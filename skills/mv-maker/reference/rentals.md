# Rental ads and room tours

Use the rental-video renderer for real listings. Its blank `listing-template.json`
defines sections, not Explainer styles. Do not search the gallery or reuse a past ad.
For advice only, give the section names, required inputs and any missing renderer.
Do not create files, fetch maps or render yet.

| Request | Suggested 9:16 sections |
| --- | --- |
| General room or apartment ad | hook, area3d, photo, location, costs, end |
| Building and nearby amenities | area3d, photo, costs, end |
| Compare trips in Ho Chi Minh City | city3d (far), city3d (near), area3d, photo, costs, end |
| Photos only | one photo section per image |
| Three-person comedy or drama script | `new <episode> drama`: hook with a shut door, photos, drama, tiles, end |
| Feature cards | tiles (icons and text) |
| Price breakdown only | costs |

Honor the brief. Omit unsupported claims. For no map, omit all map scenes, including
the mapped end card. Remove the unused place block and skip locate and osm for
photo-only or costs-only listings. Tiles display icons and text, not a photo grid.
If there is no confirmed location, ask for it or offer photos only.
Ask together for the missing inputs: photos, address or pin, verified landmarks,
floor count, rent, fees, deposit and preferred contact. For comparisons also ask
for the starting location and up to three destinations. Check district coverage.
Report verified distances. Do not infer travel time from distance alone.

The building is illustrative. Set `area3d.floors` (2–9) from confirmed data.
Use `place.pois` with verified names and icons such as market, school and supermarket.
Check matches against OSM. For an opening camera sweep put the area3d section first
and set `area3d.openingOrbit` to true on the listing. Allow at least 10 seconds for
three stops, then check the preview for omitted stops. This is a partial orbit.
The separate standalone area3d cut turns around the building near the end.

## Use the installed renderer

Run `mv rental` to check source files. A linked install resolves to its checkout.
A copied skill can still plan offline. If the renderer is absent, explain that
rendering needs the full MV Maker checkout. Use its installer or set
`MV_RENTAL_DIR` to the absolute path of its rental-video folder. Never guess paths.
Read that renderer's SKILL.md for setup and production details. Source availability
does not check Node dependencies, voice models or map data.

For production, run `mv workspace show` and follow [workspaces.md](workspaces.md).
Use `mv topic new` for a new topic and append `episodes/<slug>` to its path.
Run `python "<renderer>/make.py" new "<absolute-episode-path>"` once.
For existing episodes use `mv episode path` and read only the selected listing.
Keep the original photos under img/. Never run mv new, episode new or explain on
a rental listing. Check the script and section plan with the user, verify rights
before sourcing media, then inspect build/sheet.jpg and get preview approval
before final rendering. A blank template still needs confirmed data.
