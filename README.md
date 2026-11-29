# GeoFusionAI

Open-source Sentinel-2 processing workflow with a cloud-aware dual-branch model, and a 7-day root-zone soil-moisture forecasting benchmark for Eastern India.

**Authors:** Priyanshi Kumari (KIIT University, Bhubaneswar) · Razia Sulthana Abdul Kareem (University of Greenwich, London)
**Contact:** 2305797@kiit.ac.in

## Overview

GeoFusionAI loads a Sentinel-2 Level-1C `.SAFE` product and produces True-Color, False-Color, NDVI and NDWI outputs from the 10 m bands B02, B03, B04 and B08. A dual-branch CNN + MLP model then scores 64×64 patches for land condition and flags cloud-contaminated ones. A separate benchmark covers 7-day-ahead soil-moisture forecasting over 431 grid cells.

> The land-condition score is a heuristic surrogate, not a field-validated suitability label, and the optical case study uses one scene.

## Dashboard

![GeoFusionAI pipeline dashboard](assets/fig3_dashboard.jpg)

*Pipeline dashboard for the coastal Odisha tile (24 May 2026): true colour, NDVI, cloud probability, predicted score, prediction vs heuristic target, and score distribution. Agreement is measured against the heuristic target, not independent ground truth.*

Key numbers: 29,241 patches, 86.8% cloud-flagged (≥ 40% cloud probability), model vs heuristic r = 0.997.

## Video guide

![Video guide preview](assets/demo_preview.gif)

▶ [Watch the full video guide](assets/demo.mp4)

The video shows how to:
1. Launch the app and paste the path to your `.SAFE` folder.
2. Click **Load & Analyze** to read bands, subsample and compute indices and quality.
3. Use **Quick View** (RGB, False colour, NDVI, NDWI, EVI, SAVI) and the per-band buttons.
4. Read the Quality, Indices and Log panels on the right.

## Installation

```bash
git clone https://github.com/Priyuan/Geofusionai.git
cd Geofusionai
pip install -r requirements.txt
```

## Quick start

```bash
python run_gui.py          # Sentinel-2 Interactive Data Processor
python fast_sentinel2.py   # Fast interface with instant results
```

Download a Sentinel-2 Level-1C product from the [Copernicus Browser](https://browser.dataspace.copernicus.eu/), unzip it to a `.SAFE` folder, and point the app to it.

## Citation

```bibtex
@misc{kumari2026geofusionai,
  title  = {An Open-Source Sentinel-2 Processing Workflow and a Complementary Benchmark
            for Root-Zone Soil-Moisture Forecasting over Eastern India},
  author = {Kumari, Priyanshi and Abdul Kareem, Razia Sulthana},
  year   = {2026},
  url    = {https://github.com/Priyuan/Geofusionai}
}
```
