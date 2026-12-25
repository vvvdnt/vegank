# VEGANK — Zero-Hardware Highway Speed-Trap Auditor & Perceptual Calming Generator
**Hackathon Theme:** Safer Speeds on Rural Roads and Highways

**VEGANK** is a physics-based highway design-consistency auditor that detects dangerous "geometry speed-traps" across Indian National Highways using 100% free geospatial data—zero LiDAR vans, zero roadside IoT hardware, and zero API keys.

For every flagged blackspot, VEGANK auto-generates a ready-to-print **PWD Engineering Work Order PDF** containing a to-scale **IRC:35-2015 Logarithmic Optical Speed-Bar (Transverse Bar Markings)** layout, chalk-line field placement table, and Bill of Quantities (BOQ).

---

## Why VEGANK?

Conventional highway speed-enforcement systems (radar gantries, ANPR cameras, smart signage) cost ~₹10 Lakh per site, require continuous power and maintenance, and are rarely deployed on rural ghat bends or unlit village ribbon stretches. VEGANK flips the approach:

1. **Detect before crashes happen** using road geometry and terrain physics rather than waiting for 3 years of fatality FIRs.
2. **Design low-cost perceptual interventions** (~₹21k–₹36k per site in thermoplastic paint—over **96% cheaper** than radar gantries) that subconsciously cue drivers to decelerate before entering a hazard.

---

## Architecture & Zero-API-Key Data Pipeline

```text
OpenStreetMap (OSRM Centerline + Overpass Villages/Hospitals)
        +
Open-Meteo Copernicus DEM (Elevation Profile)
        │
        ▼
[ backend/physics.py ]  Uniform 15m Resampling -> Gaussian Smoothing -> R & Grade G%
                        -> IRC:73 Safe Speed Band -> Lamm ΔV85 Kinematic Model
                        -> IRC:35-2015 Logarithmic Bar Spacing + BOQ
        │
        ├──▶ [ backend/blueprint.py ]  ReportLab 1-Page PWD Spec Sheet PDF
        └──▶ [ frontend/ (React) ]     Leaflet Map + Recharts Telemetry + Live Scanner
```

**Tech Stack**
- **Backend:** Python 3, FastAPI, Uvicorn, NumPy, SciPy, Shapely, ReportLab, Pydantic
- **Frontend:** React, Vite, Tailwind CSS, Leaflet (free OpenStreetMap tiles), Recharts, Lucide Icons
- **Data Sources:** OSRM Public API, OpenStreetMap Overpass API, Open-Meteo Copernicus DEM

---

## Core Engineering Methodology

### 1. Geometry Extraction & Noise Filtering
Raw OpenStreetMap nodes are irregularly spaced and chord-jagged. VEGANK projects coordinates into a local planar frame, resamples along arc length at uniform $\Delta s = 15\text{ m}$ intervals, and applies Gaussian smoothing ($\sigma = 2.0$ for planimetry, $\sigma = 5.0$ for elevation) before computing horizontal curvature $\kappa$ and curve radius $R = 1 / \kappa$ alongside longitudinal grade $G\%$.

### 2. IRC:73 Safe Speed & Superelevation Sensitivity Band
Because satellite DEMs and OSM cannot measure physical road banking (superelevation $e$), VEGANK computes an explicit IRC:73 safe curve speed band from flat/adverse camber ($e = 0.00$) to IRC maximum plain/rolling superelevation ($e = 0.07$), using lateral friction $f = 0.15$:

$$V_{\text{safe}}(R, e) = \min\left(V_{\text{design}},\ \sqrt{127 \cdot R \cdot (e + f)}\right)$$

Steep descents ($G < -2.5\%$) apply a downhill braking-momentum penalty, while mapped villages, schools, hospitals, and marketplaces within 420 m enforce rural ribbon-zone safe speed caps (48–58 km/h).

### 3. Lamm's Design Consistency Criteria ($\Delta V_{85}$)
A forward-kinematic operating speed profile ($V_{85}$) models driver acceleration ($0.65\text{ m/s}^2$) along tangents and unalerted deceleration ($0.90\text{ m/s}^2$) into curves. Sites where the 450 m approach $V_{85}$ exceeds physics-safe speed by $\Delta V_{85} \ge 15\text{ km/h}$ are flagged and separated via 1.4 km non-maximum suppression:
- **CRITICAL (Lamm Class III):** $\Delta V_{85} \ge 25\text{ km/h}$
- **HIGH (Lamm Class III):** $20 \le \Delta V_{85} < 25\text{ km/h}$
- **MODERATE (Lamm Class II):** $15 \le \Delta V_{85} < 20\text{ km/h}$

### 4. IRC:35-2015 Logarithmic Optical Speed Bars
For each flagged site, VEGANK calculates a transverse bar sequence (300 mm wide, 3.0 mm hot-applied retro-reflective thermoplastic with glass beads) spaced for a constant perceived crossing frequency (~1.6 Hz) under smooth deceleration. If a driver maintains excessive speed, the progressively shrinking inter-bar gaps create a strong optical illusion of acceleration, prompting voluntary braking.

---

## Audited Indian Highway Presets

| Corridor | Length | Elevation Range | Flagged Sites | Peak $\Delta V_{85}$ | Total Calming BOQ | vs. Radar Gantries |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **NH-66** Mumbai–Goa (Poladpur → Chiplun) | 65.77 km | 3 m – 360 m | 8 Critical | +63.0 km/h | ₹1,96,400 | -97.5% (vs. ₹80L) |
| **NH-16** Odisha (Khordha → Tangi) | 39.00 km | 11 m – 76 m | 8 Critical | +73.3 km/h | ₹2,77,040 | -96.5% (vs. ₹80L) |
| **NH-48** Pune–Satara (Nasrapur → Surur) | 65.27 km | 579 m – 926 m | 8 Critical | +79.6 km/h | ₹2,88,380 | -96.4% (vs. ₹80L) |

Users can also audit **any Indian highway stretch on demand** via GPS coordinates or 2-click map picking using the **Scan Any Highway** drawer.

---

## Engineering Limitations & Field Verification Protocol

VEGANK is designed as a rapid network-level screening tool paired with a mandatory 10-minute PWD field check:
- **Superelevation ($e$):** Cannot be observed from satellite/OSM data; field engineers must confirm cross-slope with a digital inclinometer before painting.
- **OSM Node Sparsity:** Sparse mapping on minor village roads can under-sample tight bends; every site reports local OSM vertex spacing and a confidence rating.
- **Dynamic Obstructions:** Static geometry cannot detect parked trucks, monsoon foliage, or faded shoulders blocking stopping sight distance.
- **Monsoon Glare & Habituation:** Glass-bead retro-reflective coating (IRC:35-2015) and companion IRC:67 warning signage are recommended to counter wet-night glare and daily commuter habituation.

---

## Quick Start (Local Development)

### 1. Start the Backend (Port 8000)
```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS / Linux:
# source venv/bin/activate

pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

*(Optional: refresh cached OSM + DEM JSON files with `python fetcher.py`.)*

### 2. Start the Frontend (Port 5173)
```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## API Reference

| Method | Endpoint | Description |
| :--- | :--- | :--- |
| `GET` | `/api/health` | Health check and preset count |
| `GET` | `/api/corridors` | List pre-configured Indian highway presets |
| `GET` | `/api/audit/{corridor_id}` | Full physics audit, speed profile, settlements, and calming BOQ |
| `POST` | `/api/audit/custom` | Live on-demand audit for custom `(start_lat, start_lon, end_lat, end_lon)` |
| `GET` | `/api/blueprint/{corridor_id}/{trap_id}` | Download 1-page PWD Engineering Spec Sheet PDF (`?inline=1` to preview) |

---

## Demo Video & Pitch Deck

- **Demo Video (2 min):** [Watch on Google Drive](https://drive.google.com/file/d/1G5Pckysa9fS5t1QJdU6qD3G4-5MmJZHN/view?usp=drive_link)
- **Pitch Deck (PDF):** [View on Google Drive](https://drive.google.com/file/d/1dehJ52NNa3zd4Y1erUYHoOmj1robpcIJ/view?usp=drive_link)

---

## Team

- **Vedant Divekar** — 1st-Year B.Tech (CSBS), Ramrao Adik Institute of Technology (RAIT), D.Y. Patil University, Navi Mumbai
  - **Contributions:** System architecture, OpenStreetMap/OSRM/Copernicus DEM ingestion pipeline (`fetcher.py`), IRC:73 & Lamm $\Delta V_{85}$ physics and IRC:35-2015 optical calming engine (`physics.py`), ReportLab PWD spec-sheet PDF generator (`blueprint.py`), FastAPI backend (`main.py`), and React/Leaflet/Recharts dashboard (`frontend/`).