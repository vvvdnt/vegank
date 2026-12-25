PRESET_CORRIDORS = {
    "nh66_ghat": {
        "id": "nh66_ghat",
        "highway": "NH-66",
        "name": "NH-66 Mumbai-Goa (Poladpur -> Chiplun)",
        "region": "Maharashtra (Kashedi & Parshuram Ghats)",
        "hazard_profile": "Steep downhill grades dumping traffic into tight ghat hairpins",
        "start": [17.9729, 73.4640],  # Poladpur
        "end": [17.5334, 73.5094],    # Chiplun
        "bbox": [17.52, 73.42, 17.99, 73.55],
        "osm_ref": "NH66",
        "design_speed_kmh": 80,
        "lanes": 4,
    },
    "nh16_odisha": {
        "id": "nh16_odisha",
        "highway": "NH-16",
        "name": "NH-16 Odisha (Khordha -> Tangi)",
        "region": "Odisha (Rural Ribbon Corridor)",
        "hazard_profile": "High-speed flat straightaways abruptly entering dense village settlements",
        "start": [20.1827, 85.6163],  # Khordha
        "end": [19.9246, 85.3966],    # Tangi
        "bbox": [19.90, 85.37, 20.20, 85.64],
        "osm_ref": "NH16",
        "design_speed_kmh": 100,
        "lanes": 6,
    },
    "nh48_khambatki": {
        "id": "nh48_khambatki",
        "highway": "NH-48",
        "name": "NH-48 Pune-Satara (Nasrapur -> Surur)",
        "region": "Maharashtra (Khambatki Ghat)",
        "hazard_profile": "Expressway approach speeds colliding with sharp ghat curvature drops",
        "start": [18.2493, 73.8798],  # Nasrapur
        "end": [17.9634, 73.9848],    # Surur
        "bbox": [17.95, 73.85, 18.26, 74.01],
        "osm_ref": "NH48",
        "design_speed_kmh": 100,
        "lanes": 6,
    },
}