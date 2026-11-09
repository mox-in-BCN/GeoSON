# GeoSON

Geospatial Exploration of Scope, Overlap, and Networks.

This repository contains **GeoStudy**, a local browser app for PCC economists exploring candidate geographic markets from location coordinates and directed road travel times. It uses **React + TypeScript + Leaflet** for the interface and **Python + FastAPI** for analysis.

This source was reconstructed from the original GeoStudy conversation after its temporary workspace files became unavailable. It preserves the requested local MVP workflow and includes repeatable verification. Demo data, times and catchment shapes are synthetic; no real case coordinates are included.

## Open in VS Code

1. In VS Code, press **Cmd+Shift+P** on Mac (**Ctrl+Shift+P** on Windows).
2. Choose **Git: Clone**, then enter `https://github.com/mox-in-BCN/GeoSON.git`.
3. Sign in to GitHub when asked; this repository is private.
4. Choose a local folder and click **Open** when cloning finishes. Trust the folder if you trust this code.
5. Open **Terminal → New Terminal** and follow the setup below. The Codex extension can help run these commands after you sign in with ChatGPT.

Alternatively, clone in a terminal:

```bash
git clone https://github.com/mox-in-BCN/GeoSON.git
cd GeoSON
code .
```

## Run on your computer

Requires **Python 3.11+** and **Node.js 22.12+** (Node 20.19+ is also supported). Use current Chrome, Edge, Firefox or Safari.

Create a Python environment:

```bash
python -m venv .venv
```

Activate it:

- Mac/Linux: `source .venv/bin/activate`
- Windows PowerShell: `.venv\Scripts\Activate.ps1`
- Windows Command Prompt: `.venv\Scripts\activate.bat`

On Mac, use `python3` instead of `python` when creating the environment if needed. After activation, run:

```bash
python -m pip install -r requirements.lock
npm ci
npm run build
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

Open **http://127.0.0.1:8001**. Keep the terminal open while using the app. Stop with **Ctrl+C**. Dependencies install over the network; after installation the local mock demo requires no internet connection.

For subsequent starts on Mac/Linux, `bash run.sh` builds and serves the app using `.venv`. On Windows, use the build and `python -m uvicorn` commands above after activating the environment. If port 8001 is in use, choose another port with `--port` and open that address.

For frontend development, keep Python running on port 8001 and run `npm run dev` in a second terminal. Vite proxies `/api` to the Python server. Rebuild and restart Python after changing the production frontend. FastAPI serves both the built interface and `/api`; no separate Node server is needed in normal use.

## Workflow

### Locations

Use **Data & validation** to upload a CSV, paste coordinates, edit rows or add locations manually. CSV headers:

```csv
location_id,latitude,longitude,name,firm
A,14.5995,120.9842,Binondo,Northstar
B,14.6098,121.0073,Santa Mesa,Northstar
```

`location_id`, `latitude`, `longitude` are required. Optional aliases: `location_name` for `name`; `group` or `group_label` for `firm`. Location header names are trimmed and normalized to lower case. You can also paste `latitude,longitude` on each line; numeric IDs are generated.

Latitude must be within ±90 and longitude within ±180. Duplicate IDs flag every included row with that ID. Correct cells or uncheck rows to exclude them. Only valid included locations appear on the map. The map fits the included locations, and marker popups show names, coordinates and groups. Check locations in the left list to select catchment origins/destinations; **all** valid included locations participate in clustering.

The MVP supports 300 locations and file uploads up to 5 MB. Changing locations clears travel times and catchments to avoid reusing stale results.

### Travel times and clusters

Choose a travel mode, then **Generate travel times** using the configured routing backend. Alternatively, upload or paste a directed table:

```csv
origin_id,destination_id,travel_time_minutes
A,B,12
B,A,14
```

Select the table's travel mode before import. Each direction needs its own record. Empty or absent values are **unknown**, not zero. Negative/nonnumeric times, unknown IDs and duplicate directed pairs are rejected. Changing travel mode clears the old matrix.

The grouping rule is shown beside **Candidate geographic clusters**: link two locations when **both directed travel times are at or below the threshold**, then group all connected locations. Isolated locations remain visible. The UI threshold ranges from 1–60 minutes; the API accepts thresholds up to 240.

Click a cluster card to inspect its members, connecting links and nonlinked member pairs. **Intermediate links** flags a group connected through other members when some pairs exceed the threshold or have unknown times. **Data checks** lists missing directions and asymmetric threshold crossings.

The demo fixture at 20 minutes produces three groups: A–B–C, D–E, and isolated F. A–B takes 12/14 minutes; B–C takes 16/18; A–C takes 31/34. This chain is flagged. C–D takes 17/26 and does not link at 20 minutes. E–F is unknown in both directions. At 10 minutes the demo splits into six components; at 30 it merges into two.

### Catchments

Select one or more locations, enter 1–8 distinct thresholds in minutes (comma-separated, >0 and ≤240), choose a supported mode and **From location** or **To location**, and generate catchments. Toggle individual thresholds, all catchments or connecting links. Labels/tooltips show threshold, mode and direction.

A travel-time table supports clustering but cannot reconstruct polygons. Drawing catchment polygons requires road-network routing or precomputed isochrones from a service. This MVP's default catchment generator makes explicitly labeled **synthetic demo shapes**, not actual road-network isochrones. It must not be used as evidence of road accessibility.

### Export

**Export study** downloads:

- Cluster assignments CSV: included locations, coordinates, names/groups, cluster IDs and metadata.
- Pairwise CSV: every nonself directed pair, including unknown pairs, times/status and metadata.
- Generated catchment GeoJSON: WGS84 polygons and generation metadata, including per-feature synthetic status.

Metadata includes threshold, travel mode, catchment direction, both-directions grouping rule and routing source. GeoJSON retains its own generation settings. CSV formula-like values are escaped for safer spreadsheet opening. Downloaded files are saved by your browser.

## Connect an approved routing backend

By default all routing is local and synthetic. To use actual road-network travel times and isochrones, configure a **fixed approved internal gateway** before starting Python:

Mac/Linux:

```bash
export ROUTING_URL='https://routing.internal.example/geostudy'
export ROUTING_SOURCE='Internal road network / dataset version'
export ROUTING_MODES='driving,walking,cycling'
# Optional ROUTING_TOKEN: provision through your approved secret mechanism.
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8001
```

For Windows PowerShell, set the same values with `$env:ROUTING_URL = 'https://...'`, etc. Configure only modes actually supported by your gateway.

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

A fixed set of OpenStreetMap raster tiles for the synthetic Metro Manila extent is bundled in `public/tiles`, with © OpenStreetMap contributors attribution. The interface reads them locally. Outside this extent, neutral map background still supports points and catchments; a worldwide offline basemap is not included. `scripts/bundle_basemap.py` documents a one-time fixed demo download and never accepts case coordinates. Do not run it at every launch. For broader coverage use licensed offline tiles or an approved internal tileserver, respecting the provider's terms.

This unauthenticated MVP binds to loopback. Shared deployment requires your organization's authentication and transport controls, and an approved routing service with appropriate retention practices.

## Verification

API tests:

```bash
python -m pytest -q
```

Browser tests (with the built app running on port 8001):

```bash
npx playwright install chromium
npm run test:browser
```

Or point `CHROMIUM_PATH` to an existing Chromium executable. On the build environment, verification used `CHROMIUM_PATH=/usr/bin/chromium npm run test:browser`. Override `TEST_URL` for another local port. Browser screenshots and downloaded CSV/GeoJSON go to ignored `test-results/`.

Verified with **mock routing**:

- Production TypeScript/Vite build.
- Six API tests: chain grouping, missing/asymmetric times, isolation, threshold splits/merges, exact boundary and missing-versus-zero behavior, invalid payloads, closed mock polygons and export metadata.
- Approved gateway contract via a local stub (not a real road-network service).
- Chromium workflow: location CSV upload, duplicate/invalid coordinate correction and exclusion, coordinate-only paste and manual entry; pairwise CSV upload and paste; chain/asymmetry/missing/isolate checks; threshold changes; mock catchment thresholds/layer toggle/from-to changes; all three download formats and metadata; desktop/mobile layout, no page errors, and zero external browser requests.

**Live road-network verification: none.** No approved internal service or road-network dataset was provided. Basemap imagery is not routing evidence. Validate directed times, modes, inbound routing and polygon accuracy against your approved engine before case use. Candidate clusters are exploratory aids, not a determination of a relevant market.

Example valid locations, flagged rows and a directed matrix are in `examples/`.
