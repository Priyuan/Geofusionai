"""
GeoFusionAI + Sentinel-2 Data
Complete Geospatial Intelligence Pipeline
"""

import numpy as np
import matplotlib.pyplot as plt
from pathlib import Path
import sys

# Add project to path
sys.path.insert(0, str(Path(__file__).parent))

# Import Sentinel-2 processor
from src.core.processor import Sentinel2Processor

# Import GeoFusionAI
from geofusionai import (
    QuantumAnomalyDetector,
    MultiSensorFusion,
    TemporalPredictor,
    LandscapeAnalyzer,
    GeoVisualizer,
    HybridChangeDetector,
    SpectralSignatureNet,
    TerrainGenerator
)

def analyze_sentinel2_data(safe_path):
    """
    Complete analysis pipeline with GeoFusionAI
    """
    print("="*70)
    print("🚀 SENTINEL-2 + GEOSFUSIONAI ANALYSIS")
    print("="*70)
    
    # 1. Load Sentinel-2 data
    print("\n1️⃣ Loading Sentinel-2 Data...")
    processor = Sentinel2Processor(safe_path, './output')
    processor.load_bands(['B02', 'B03', 'B04', 'B08'])
    
    # Get data as numpy array (bands, height, width)
    data = np.stack([
        processor.band_data['B02'].values[0],
        processor.band_data['B03'].values[0],
        processor.band_data['B04'].values[0],
        processor.band_data['B08'].values[0]
    ], axis=0)
    
    # Subsample for speed (optional)
    if data.shape[1] > 500:
        data = data[:, ::5, ::5]  # 5x subsampling
        print(f"   Subsampled to: {data.shape}")
    
    print(f"   ✅ Data loaded: {data.shape}")
    
    # 2. Quantum Anomaly Detection
    print("\n2️⃣ Quantum Anomaly Detection...")
    detector = QuantumAnomalyDetector(n_qubits=4)
    detector.fit(data)
    anomaly_mask, anomaly_score = detector.detect(threshold=0.7)
    print(f"   ✅ Anomalies detected: {np.sum(anomaly_mask)} pixels ({np.mean(anomaly_mask)*100:.1f}%)")
    print(detector.explain_anomalies())
    
    # 3. Landscape Analysis
    print("\n3️⃣ Landscape Analysis...")
    analyzer = LandscapeAnalyzer()
    description = analyzer.analyze(data)
    print(description)
    
    # 4. Create Visualizations
    print("\n4️⃣ Creating Visualizations...")
    
    # Create output directory
    output_dir = Path('./output/geofusionai')
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Plot 1: RGB Composite
    fig, axes = plt.subplots(2, 3, figsize=(15, 10))
    
    # RGB
    rgb = np.stack([
        data[2],  # Red
        data[1],  # Green
        data[0]   # Blue
    ], axis=-1)
    for i in range(3):
        band = rgb[:, :, i]
        band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
        rgb[:, :, i] = np.clip(band, 0, 1)
    
    axes[0, 0].imshow(rgb)
    axes[0, 0].set_title('True Color RGB', fontsize=12)
    axes[0, 0].axis('off')
    
    # Anomaly Map
    axes[0, 1].imshow(anomaly_score, cmap='hot')
    axes[0, 1].set_title('Quantum Anomaly Score', fontsize=12)
    axes[0, 1].axis('off')
    
    # Anomaly Mask
    axes[0, 2].imshow(anomaly_mask, cmap='Reds')
    axes[0, 2].set_title(f'Anomaly Mask ({np.mean(anomaly_mask)*100:.1f}%)', fontsize=12)
    axes[0, 2].axis('off')
    
    # NDVI
    if 'B04' in processor.band_data and 'B08' in processor.band_data:
        nir = processor.band_data['B08'].values[0]
        red = processor.band_data['B04'].values[0]
        if nir.shape != red.shape:
            from skimage.transform import resize
            nir = resize(nir, red.shape, preserve_range=True)
        ndvi = (nir - red) / (nir + red + 1e-10)
        axes[1, 0].imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
        axes[1, 0].set_title('NDVI - Vegetation Health', fontsize=12)
        axes[1, 0].axis('off')
    
    # NDWI
    if 'B03' in processor.band_data and 'B08' in processor.band_data:
        green = processor.band_data['B03'].values[0]
        nir = processor.band_data['B08'].values[0]
        if green.shape != nir.shape:
            from skimage.transform import resize
            green = resize(green, nir.shape, preserve_range=True)
        ndwi = (green - nir) / (green + nir + 1e-10)
        axes[1, 1].imshow(ndwi, cmap='Blues', vmin=-1, vmax=1)
        axes[1, 1].set_title('NDWI - Water Detection', fontsize=12)
        axes[1, 1].axis('off')
    
    # False Color Composite
    if all(b in processor.band_data for b in ['B08', 'B04', 'B03']):
        false_color = np.stack([
            processor.band_data['B08'].values[0],
            processor.band_data['B04'].values[0],
            processor.band_data['B03'].values[0]
        ], axis=-1)
        for i in range(3):
            band = false_color[:, :, i]
            band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
            false_color[:, :, i] = np.clip(band, 0, 1)
        axes[1, 2].imshow(false_color)
        axes[1, 2].set_title('False Color (NIR, Red, Green)', fontsize=12)
        axes[1, 2].axis('off')
    
    plt.suptitle('Sentinel-2 + GeoFusionAI Analysis', fontsize=16, fontweight='bold')
    plt.tight_layout()
    
    # Save figure
    fig_path = output_dir / 'sentinel2_geofusionai_analysis.png'
    plt.savefig(fig_path, dpi=150, bbox_inches='tight')
    print(f"   ✅ Saved: {fig_path}")
    plt.close()
    
    # 5. Generate 4D Visualization (if we had time series)
    print("\n5️⃣ Generating 4D Visualization...")
    print("   ℹ️  For 4D visualization, multiple time steps are needed")
    print("   ℹ️  Use TemporalPredictor for future predictions")
    
    print("\n" + "="*70)
    print("✅ ANALYSIS COMPLETE!")
    print("="*70)
    print(f"\n📁 Results saved to: {output_dir}")
    
    return {
        'anomaly_mask': anomaly_mask,
        'anomaly_score': anomaly_score,
        'description': description,
        'data': data
    }

# Example usage
if __name__ == "__main__":
    safe_path = "C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE"
    
    # Check if path exists
    from pathlib import Path
    if not Path(safe_path).exists():
        print(f"⚠️ Path not found: {safe_path}")
        print("Please update the path to your SAFE directory")
    else:
        results = analyze_sentinel2_data(safe_path)
