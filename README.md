# GeoSON

Geospatial Exploration of Scope, Overlap, and Networks.

This repository contains **GeoStudy**, a local browser app for PCC economists exploring candidate geographic markets from location coordinates and directed road travel times. It uses **React + TypeScript + Leaflet** for the interface and **Python + FastAPI** for analysis.

This source was reconstructed from the original GeoStudy conversation after its temporary workspace files became unavailable. It preserves the requested local MVP workflow and includes repeatable verification. The default sample contains real major Metro Manila malls with approximate public-map coordinates. The app ships with OpenStreetMap road data for Metro Manila, Cebu and Davao. Travel times and catchments use local road routing by default. The mock demo is opt-in.

## Run on your computer

Choose the instructions for your operating system before copying any commands.

- **Windows Command Prompt** → [Quickstart for Windows](#quickstart-for-windows)
- **Mac Terminal or Linux terminal** → [Quickstart for macOS and Linux](#quickstart-for-macos-and-linux)

### Quickstart for Windows

Using a Mac? Go straight to the [macOS and Linux quickstart](#quickstart-for-macos-and-linux).

GeoSON runs on your computer and opens in a web browser. You enter a few setup commands in Windows **Command Prompt**. Any current browser such as Edge, Chrome or Firefox will work.

**1. Install Python and Node.js**

- Install **64-bit Python 3.12**. If the installer offers **Add python.exe to PATH**, check it. [Python for Windows](https://www.python.org/downloads/windows/)
- Install **Node.js 22.12 or newer** using the **LTS** installer. This also installs `npm`, which sets up the interface. [Node.js downloads](https://nodejs.org/en/download)

You only need to install these once. Close and reopen any Command Prompt windows after installing them.

**2. Get a complete copy of GeoSON**

You can set up GeoSON from a ZIP file using only your browser and File Explorer. Choose the option that applies to you.

- **You have access to the private repository.** Open GeoSON in your browser, sign in to GitHub, and click **Code → Download ZIP**. [GeoSON on GitHub](https://github.com/mox-in-BCN/GeoSON)
- **You do not have a GitHub account or repository access.** Ask a colleague who has access to download the same ZIP and share it through your office’s approved file-sharing channel. Save that ZIP to your computer.

In File Explorer, right-click the ZIP and select **Extract All**. Keep the entire extracted folder together because it includes the road data and the files needed to run GeoSON. Open the extracted folder that contains `README.md` and `package.json`. It may be inside an outer folder and may be named `GeoSON-main`.

Click the **address bar** at the top of that File Explorer window, type `cmd`, and press **Enter**. This opens Command Prompt in the correct folder. Continue with step 3 below. Your local copy runs without a GitHub sign-in.

If your office already uses Git, open Command Prompt from the folder where you want to keep GeoSON and run the two commands below. GitHub may ask you to sign in.

```bat
git clone https://github.com/mox-in-BCN/GeoSON.git
cd GeoSON
```

**3. Set up and start GeoSON**

Copy one line at a time into Command Prompt, press **Enter**, and wait for it to finish before continuing. The first setup needs an internet connection.

```bat
py -3.12 -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.lock
npm ci
npm run build
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

The first line creates a project-specific Python environment. The next three install packages and prepare the interface. The last line starts GeoSON and keeps running while you use it.

**4. Open GeoSON**

When Command Prompt says **Uvicorn running**, open the address below in your browser. Keep Command Prompt open. Try **Generate travel times** in **Study setup** to group the sample malls. The first calculation for the full sample may take a few minutes. After setup, the bundled road data works offline without an API key. [Open GeoSON on this computer](http://127.0.0.1:8001)

**Stop and restart**

Press **Ctrl+C** in the Command Prompt window running GeoSON to stop it. To reopen it, open Command Prompt in the same GeoSON folder, run this command, and refresh the browser.

```bat
.venv\Scripts\python.exe -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

**Update GeoSON**

- To update a Git clone, stop GeoSON, run `git pull` in that folder, then run the lines in step 3 starting with the package installation command.
- To update a ZIP copy, download or request the latest ZIP, extract it to a separate folder, and repeat setup there. Save any study exports you want to keep before refreshing or restarting.

If Command Prompt does not recognize `py`, try `python --version`. If it reports Python 3.12, use `python -m venv .venv` for the first line. If `npm` is unavailable, reopen Command Prompt after installing Node.js and check with `node --version`. If port 8001 is already in use, change the last line to `--port 8002` and open `http://127.0.0.1:8002`.

### Quickstart for macOS and Linux

Install **Python 3.12** and **Node.js 22.12 or newer**. On Linux, include your distribution’s Python virtual environment package if it is installed separately. Download or obtain the complete GeoSON ZIP as described above and extract it. Open **Terminal**, type `cd ` with a space, drag the GeoSON folder into the window, and press **Enter**. You can also enter the folder path in quotes, for example `cd "$HOME/Downloads/GeoSON-main"`. [Python downloads](https://www.python.org/downloads/) · [Node.js downloads](https://nodejs.org/en/download)

Run these lines one at a time in Terminal. The macOS and Linux commands use `python3.12` and forward slashes.

```bash
python3.12 -m venv .venv
.venv/bin/python -m pip install -r requirements.lock
npm ci
npm run build
.venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

If Terminal cannot find `python3.12`, run `python3 --version`. If it reports Python 3.12, use `python3 -m venv .venv` for the first line. Otherwise install Python 3.12, reopen Terminal, and try again. If you see `zsh: command not found: py` or `zsh: command not found: .venvScriptspython.exe`, use the Mac Terminal commands above.

When the server starts, open the same address in your browser. Press **Ctrl+C** to stop it and rerun the last line to restart it. You can also use `bash run.sh` to rebuild and start the app after setup. Follow the same Git or ZIP update steps with the macOS/Linux commands above. [Open GeoSON on this computer](http://127.0.0.1:8001)

### Frontend development

With the Python server running on port 8001, run `npm run dev` in a second terminal. Vite proxies `/api` to the Python server. For normal use, FastAPI serves the built interface and API together.

## Workflow

### Locations

Use **Data & validation** to upload a CSV, paste coordinates, edit rows or add locations manually. CSV headers:

```csv
location_id,latitude,longitude,name,firm
SM01,14.535182,120.981599,SM Mall of Asia,SM
SM02,14.584728,121.056883,SM Megamall,SM
```

`location_id`, `latitude`, `longitude` are required. Optional aliases: `location_name` for `name`; `group` or `group_label` for `firm`. Location header names are trimmed and normalized to lower case. You can also paste `latitude,longitude` on each line; numeric IDs are generated.

Latitude must be within ±90 and longitude within ±180. Duplicate IDs flag every included row with that ID. Correct cells or uncheck rows to exclude them. Only valid included locations appear on the map. The map fits the included locations, and marker popups show names, coordinates and groups. For more than 12 locations, names appear on hover to keep the map readable. In **Study setup**, choose **Pin colors → By firm**, then open **Edit firm colors** to change any firm's color for the current session. Cluster links and cards retain their cluster colors. Check locations in the left list to select catchment origins/destinations; **all** valid included locations participate in clustering.

The MVP supports 300 locations and file uploads up to 5 MB. Changing locations clears travel times and catchments to avoid reusing stale results.

### Sample datasets

Open **Data & validation**, choose a **Sample dataset**, and select **Download sample CSV** or **Preview sample**. Preview replaces the locations in the current study. Review the rows and choose **Map valid locations** to open the study map.

| Sample | CSV |
| --- | --- |
| Metro Manila malls (default) | [locations.csv](examples/locations.csv) |
| Metro Cebu malls | [metro-cebu-malls.csv](examples/metro-cebu-malls.csv) |
| Davao City malls | [davao-city-malls.csv](examples/davao-city-malls.csv) |
| NCR condominiums from major developers (97 sites) | [ncr-condominiums.csv](examples/ncr-condominiums.csv) |
| NCR supermarkets, hypermarkets, and warehouse clubs (81 branches) | [ncr-supermarkets.csv](examples/ncr-supermarkets.csv) |
| NCR hospitals, Levels 1–3 | [ncr-hospitals.csv](examples/ncr-hospitals.csv) |

These are curated examples for testing the map and analysis. The condo sample includes four developments at Vertis North, 23 SMDC developments, Robinsons Land sites in Pasig such as The Sapphire Bloc, The Pearl Place, East of Galleria, and Acacia Escalades, seven Empire East developments, and eight Century Properties developments. The sources CSV links the developer’s public project pages for the Empire East and Century Properties additions. A mapped condo pin represents a development. Confirm its turnover and occupancy for the study date.

The grocery CSV identifies supermarkets, hypermarkets, and warehouse clubs in its `store_type` column. It includes S&R and Landers, five Landmark locations, and expanded coverage for Puregold, SM, and WalterMart. The `firm` field uses developer or retail brand labels for display. Review ownership and control separately before grouping firms for a case.

The hospital sample uses the `firm` field to group pins by level and includes separate `hospital_level` and `classification_date` columns in the downloadable CSV. Hospital levels come from PhilHealth’s **30 September 2026 accreditation snapshot**. Confirm the classification for the relevant case date. [PhilHealth accredited facilities](https://www.philhealth.gov.ph/partners/providers/facilities/accredited/)

Coordinates are approximate OpenStreetMap feature points, with one point per development, grocery branch, mall complex, or hospital campus. Most added condo and grocery pins come from the 1 December 2026 Philippine-time Geofabrik snapshot. The sources CSV identifies representative towers and supermarket coordinates based on their host shopping complex. Use verified vehicle entrances when the precise route matters. [Cebu and Davao mall sources](examples/mall-coordinate-sources.csv) · [NCR sample sources](examples/ncr-sample-sources.csv) · [OpenStreetMap attribution](https://www.openstreetmap.org/copyright)

### Major mall sample

The app opens with **52 major Metro Manila malls**: 19 SM, 11 Ayala, 6 Robinsons, and 16 from other operators, including Rockwell, Filinvest, Shang Properties, Ortigas, Araneta and Megaworld. **Reset demo** restores this list. In **Data & validation**, select **Metro Manila malls** to download the same canonical file used by the app: [examples/locations.csv](examples/locations.csv).

This is a curated sample of full-size shopping malls and major destination malls, not an exhaustive census or a formal floor-area classification. Small commercial strips, retail podiums, SM Centers, standalone supermarkets and minor community centers are excluded. The geography is NCR, not the wider Manila catchment: malls in Cainta, Taytay, Antipolo, Bacoor, San Pedro and Marilao are excluded. Mall wings/extensions are represented once within their named complex (for example, Gateway 1/2 and SM North EDSA). Separately named malls such as Gateway, Ali Mall and Farmers Plaza retain separate records.

[examples/locations-sources.csv](examples/locations-sources.csv) records each mall's city, operator reference, coordinate source and review date (27 November 2026). Coordinates are approximate public-map mall/complex points, not surveyed driveways or confirmed routing entrances. Most derive from OpenStreetMap features via Nominatim; Circuit uses a linked public coordinate listing. © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright). These source lookups were performed while preparing the sample; the app makes no public geocoding requests at runtime.

The `firm` column is a convenient mall operator/group label, not a conclusion about ultimate ownership or control. Alabang Town Center is labeled **Rockwell**, following its [December 2025 acquisition](https://e-rockwell.com/wp-content/uploads/2026/01/Rockwell-Land-Corporation_Current-Report-SEC-Form-17-C-22-December-2025-Copy.pdf), rather than its former Ayala affiliation. Newport is labeled Travellers. Confirm ownership for the date of a particular case.

[examples/travel-times.csv](examples/travel-times.csv) contains all 2,652 directed nonself pairs for these mall IDs. These times are **synthetic**, generated by the local distance-based mock engine; they are not observed driving times. Regenerate them with `python scripts/generate_sample_travel_times.py` (with `ROUTING_URL` unset). Use the paired edge-case files described below to reproduce missing/asymmetric/chain examples.

### Travel times and clusters

Choose a travel mode, then **Generate travel times** using the configured routing backend. Alternatively, upload or paste a directed table:

```csv
origin_id,destination_id,travel_time_minutes
SM01,SM02,35
SM02,SM01,38
```

Select the table's travel mode before import. Each direction needs its own record. Empty or absent values are **unknown**, not zero. Negative/nonnumeric times, unknown IDs and duplicate directed pairs are rejected. Changing travel mode clears the old matrix.

In **Travel-time analysis**, generate a road-network matrix or upload directed travel times. **Complete linkage** is selected by default. It uses the slower of the two directed times for each pair and merges the two closest groups whose slowest cross-group pair is within the threshold. Every pair in a resulting group has known travel times within the threshold in both directions. For a given matrix, changing the method or threshold recomputes the groups immediately. Catchment polygons are optional and their controls are collapsed by default.

**Connected components** remains available in the method selector. It groups every chain of mutual links and can include members farther apart than the threshold. Missing times remain unknown in either method. Single locations remain visible. The UI threshold ranges from 1–60 minutes. The API accepts thresholds up to 240 and retains connected components for clients that omit the method.

Click a cluster card to inspect its members, directed times and slowest pair, where all pairs are known and within threshold. In connected components, cards also list nonlinked member pairs. **Intermediate links** flags a group connected through other members when some pairs exceed the threshold or have unknown times. **Data checks** lists missing directions and asymmetric threshold crossings.

In **Connected components**, the separate synthetic edge-case fixture (`examples/locations-edge-cases.csv` with `examples/travel-times-edge-cases.csv`) at 20 minutes produces three groups: A–B–C, D–E, and isolated F. A–B takes 12/14 minutes; B–C takes 16/18; A–C takes 31/34. This chain is flagged. C–D takes 17/26 and does not link at 20 minutes. E–F is unknown in both directions. At 10 minutes the demo splits into six components; at 30 it merges into two.

### Catchments

Select one or more locations, enter 1–8 distinct thresholds in minutes (comma-separated, >0 and ≤240), choose a supported mode and **From location** or **To location**, and generate catchments. Toggle individual thresholds, all catchments or connecting links. Labels/tooltips show threshold, mode and direction.

A travel-time table supports clustering but cannot reconstruct polygons. Drawing catchment polygons requires road-network routing or precomputed isochrones from a service. Catchments use the routing backend, travel mode and traffic scenario selected under **Travel-time analysis**. The direction setting controls whether roads are traversed from or to the selected site.

### Export

**Export study** downloads:

- Cluster assignments CSV: included locations, coordinates, names/groups, cluster IDs and metadata.
- Pairwise CSV: every nonself directed pair, including unknown pairs, times/status and metadata.
- Generated catchment GeoJSON: WGS84 polygons and generation metadata, including per-feature synthetic status.

Metadata includes threshold, travel mode, catchment direction, clustering method, grouping rule and routing source. Exports from local road routing also record the traffic scenario and its source. GeoJSON retains its own generation settings. CSV formula-like values are escaped for safer spreadsheet opening. Downloaded files are saved by your browser.

## Route locally with OpenStreetMap

The standard install loads the bundled road extract automatically. **Weekday PM peak** is selected when the app opens. Switch to **Baseline road speeds** to route without slowdown factors. Turn on **Traffic zones** under Map layers to see the corridor outlines. The app loads the road graph on the first routing request. A full travel-time matrix can take a few minutes, depending on the number of locations and the computer. See the [bundled road data notice](backend/data/README.md) for source and coverage.

To replace or update the bundled snapshot, download the [Philippines OSM extract from Geofabrik](https://download.geofabrik.de/asia/philippines.html). For faster loading, use [Osmium Tool](https://osmcode.org/osmium-tool/) to clip it to three regions, keeping complete ways:

```bash
osmium extract -s complete_ways -b 120.65,14.15,121.45,15.02 philippines-latest.osm.pbf -o manila.osm.pbf
osmium extract -s complete_ways -b 123.55,9.83,124.18,10.87 philippines-latest.osm.pbf -o cebu.osm.pbf
osmium extract -s complete_ways -b 125.18,6.72,125.87,7.52 philippines-latest.osm.pbf -o davao.osm.pbf
export GEOSON_OSM_FILES="manila.osm.pbf,cebu.osm.pbf,davao.osm.pbf"
bash run.sh
```

In Windows Command Prompt, run `set "GEOSON_OSM_FILES=manila.osm.pbf,cebu.osm.pbf,davao.osm.pbf"` before the last command in the Windows quickstart. In PowerShell, use `$env:GEOSON_OSM_FILES = 'manila.osm.pbf,cebu.osm.pbf,davao.osm.pbf'`. Use paths relative to the project directory or absolute paths. Unset `ROUTING_URL` to select local routing and unset `GEOSON_OSM_FILES` to restore the bundled data. The engine also accepts an unclipped Philippines extract (set one path) but that takes more memory and time to read. Keep extracts outside version control. OpenStreetMap data © OpenStreetMap contributors, [ODbL](https://www.openstreetmap.org/copyright).

Both calculations use the same directed driving graph, including mapped one-way roads and common motor-vehicle access tags. Sites prefer a street node within 250 m to avoid snapping a mall centroid to an isolated parking aisle. Otherwise the engine uses the nearest supported road node within 500 m. Use verified vehicle access points for case work. Unreachable matrix pairs are unknown. Catchment polygons show a 100 m display buffer around reachable road segments, including partially reachable segments, and are limited by extract coverage. Local routing uses tagged speed limits where numeric, class speed assumptions, and optional slowdown factors. It approximates driving and does not account for turn restrictions, signal timing, incidents, or queue spillback.

Choose **Weekday AM peak**, **Weekday PM peak**, or **Baseline road speeds** in **Travel-time analysis**. The selected time scenario feeds both the directed matrix and inbound/outbound catchments. PM peak is the default for the bundled catalog. In baseline mode, the engine uses road-class speeds and tagged speed limits.

| Study region | AM urban reference | PM urban reference | Basis |
| --- | ---: | ---: | --- |
| Metro Manila | 17.2 km/h | 13.8 km/h | [TomTom Traffic Index 2025, Manila](https://www.tomtom.com/traffic-index/city/manila/) |
| Cebu | 17.0 km/h | 14.0 km/h | Illustrative peak estimates informed by the 19.7 km/h 2017 network baseline and corridor surveys. [JICA Metro Cebu final report](https://openjicareport.jica.go.jp/pdf/1000039649.pdf#page=185) |
| Davao | 16.2 km/h | 12.8 km/h | [TomTom Traffic Index 2025, Davao City](https://www.tomtom.com/traffic-index/city/davao-city/) |

The urban reference speed sets an upper speed by road class throughout the study region. For example, primary roads use 110% of the reference and residential streets use 85%, subject to the baseline and mapped speed limit. The model uses separate assumed caps for expressways. In the stored arterial corridors, an additional speed factor applies after the regional cap. The lowest factor applies in overlaps. **Traffic zones** displays those corridors. Toggling that layer only changes the map display.

The reported TomTom values are network aggregates. The road-class factors, expressway caps and additional corridor adjustments are modeling assumptions. Cebu uses older survey evidence and its AM and PM values are illustrative. These are historical scenarios with no live incidents, queues, turn delays or observed segment speeds. For a particular case, compare estimates with independent trips by corridor, direction and time period. To tune the model, copy [backend/traffic_profiles.json](backend/traffic_profiles.json), document your observations in `source`, update the `regions` speeds and `zones` factors, set `GEOSON_TRAFFIC_FILE` and restart. Existing catalogs with corridor factors only continue to work.

Catchment GeoJSON includes the scenario and source along with the applicable region and reference speeds for each origin. Its polygon is a display buffer around road segments reachable within the scenario's travel time.

## Connect an approved routing backend

For an existing engine, including a gateway with validated historical or live traffic, configure the **fixed approved internal gateway** before starting Python. Configure its traffic policy on the gateway so both endpoints use the same settings. GeoSON's local corridor scenarios apply only to the local OpenStreetMap engine:

Mac/Linux:

```bash
export ROUTING_URL='https://routing.internal.example/geostudy'
export ROUTING_SOURCE='Internal road network / dataset version'
export ROUTING_MODES='driving,walking,cycling'
# Optional ROUTING_TOKEN: provision through your approved secret mechanism.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

In Windows Command Prompt, set the variables with commands such as `set "ROUTING_URL=https://routing.internal.example/geostudy"`, then start GeoSON in that same window. In PowerShell, use `$env:ROUTING_URL = 'https://routing.internal.example/geostudy'`. Configure only modes actually supported by your gateway.

The local server posts to `{ROUTING_URL}/matrix` and `{ROUTING_URL}/isochrones`. It verifies TLS, refuses HTTP redirects, uses a 90-second timeout and sends `Authorization: Bearer <ROUTING_TOKEN>` if configured. Browser users cannot set this destination. The gateway inherits normal HTTP proxy settings; use `NO_PROXY` as appropriate for your internal network. Network/service errors are reported without falling back to a public service or mock results.

Both endpoints receive this request shape:

```json
{
  "locations": [
    {"location_id":"A","latitude":14.6,"longitude":121.0,"name":"Example","firm":"Group"},
    {"location_id":"B","latitude":14.61,"longitude":121.01,"name":"Other","firm":"Group"}
  ],
  "mode":"driving",
  "direction":"from",
  "threshold":20,
  "thresholds":[10,20,30],
  "selected_ids":["A"],
  "pairs":[],
  "pair_source":"Uploaded travel-time table"
}
```

`POST /matrix` must return:

```json
{"pairs":[
  {"origin_id":"A","destination_id":"B","travel_time_minutes":12.5},
  {"origin_id":"B","destination_id":"A","travel_time_minutes":14.0}
]}
```

Provide **directed minutes**, not seconds. Omit unknown/unreachable directions or return `null`; never substitute zero. Self-pairs are optional and ignored for grouping. Invalid values, duplicate pairs and unknown IDs are rejected.

`POST /isochrones` must return a GeoJSON `FeatureCollection` containing a `Polygon` or `MultiPolygon` for **each selected location and each threshold**. Each feature requires properties `location_id`, `threshold_minutes`, `mode`, `direction`. Coordinates must be WGS84 **longitude, latitude**, with valid polygon rings. The server adds collection metadata, sets the configured source, and marks approved routing results `synthetic:false`.

`from` means destinations reachable from the location; `to` means origins that can reach it. Use reverse routing for `to`, not relabeled outbound polygons. If unsupported, return an error. Translate this contract to your Valhalla, GraphHopper or other approved engine in the internal gateway. This is **not a native OSRM/ORS/Valhalla API adapter**; OSRM alone does not provide native isochrones.

## Privacy and basemap

Case data is held in browser memory and processed by the local Python server. It is not persisted by this app. Refreshing clears it and restores the demo. Coordinates are sent outside the local machine only when an approved routing gateway is explicitly configured. There is no analytics, cloud upload, public routing fallback or external runtime basemap request. Do not commit case data or secrets to this repository.

The bundled offline basemap covers the Philippines with coastline, major roads and selected city labels. More detailed street layers appear in Metro Manila, Metro Cebu and Davao as you zoom in. The Cebu and Davao layers include OpenStreetMap shorelines, named major streets and selected building footprints. The **Methodology** panel lists the covered areas and coordinate system. The national overview provides context outside those areas. Routing coverage is still limited to the three bundled study regions. All basemap assets are served locally. [Map sources and rebuild instructions](public/basemap/README.md)

This unauthenticated MVP binds to loopback. Shared deployment requires your organization's authentication and transport controls, and an approved routing service with appropriate retention practices.

## Verification

API tests:

```bash
python -m pytest -q
```

For mock verification, start the built app with `GEOSON_ENABLE_MOCK=1` and leave `ROUTING_URL` and `GEOSON_OSM_FILES` unset. Port 8001 is the browser test default.

```bash
npx playwright install chromium
npm run test:browser
```

Or point `CHROMIUM_PATH` to an existing Chromium executable. On the build environment, verification used `CHROMIUM_PATH=/usr/bin/chromium npm run test:browser`. Override `TEST_URL` for another local port. Browser screenshots and downloaded CSV/GeoJSON go to ignored `test-results/`.

Verified with **mock routing**:

- Production TypeScript/Vite build.
- API tests: chain grouping, missing/asymmetric times, isolation, threshold splits/merges, exact boundary and missing-versus-zero behavior, invalid payloads, closed mock polygons and export metadata.
- Approved gateway contract via a local stub (not a real road-network service).
- Chromium workflow: all 52 default mall locations, sample CSV download, demo reset and mall analysis; location CSV upload, duplicate/invalid coordinate correction and exclusion, coordinate-only paste and manual entry; pairwise CSV upload and paste; chain/asymmetry/missing/isolate checks; threshold changes; mock catchment thresholds/layer toggle/from-to changes; all three download formats and metadata; desktop/mobile layout, no page errors, and zero external browser requests.

**Road-network verification:** Tested matrices and both catchment directions against small public OpenStreetMap extracts in Ortigas, Cebu City and Davao City. The PM scenario increased the tested travel times in each extract. Chromium verified custom SM pin colors, the traffic zone overlay, a PM routing matrix and inbound catchments for an Ortigas mall sample. These checks cover routing behavior on sample roads. Full metro coverage and traffic calibration require separate verification.

**Live traffic verification:** No measured traffic feed or approved internal service was available. Verify the provider and calibration before using traffic-sensitive results in a case. Candidate clusters are exploratory aids, not a determination of a relevant market.

Example mall locations, their source audit, a compatible synthetic directed matrix, flagged rows and separate edge-case fixtures are in `examples/`.
