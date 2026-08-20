#!/usr/bin/env python
"""
Example usage of Sentinel-2 Data Processing System
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.append(str(Path(__file__).parent.parent))

from src.core.processor import Sentinel2Processor
from src.core.quality_analysis import QualityAnalyzer
from src.core.spectral_analysis import SpectralAnalyzer
from src.core.visualization import SatelliteVisualizer
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def process_satellite_data():
    """
    Complete example of processing Sentinel-2 data
    """
    # Path to your SAFE file
    safe_path = "C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE"
    output_dir = "./output_example"
    
    logger.info("Starting Sentinel-2 Data Processing Example")
    logger.info("=" * 60)
    
    # Initialize processor
    processor = Sentinel2Processor(safe_path, output_dir)
    
    # Load all bands with resampling to 10m
    logger.info("Loading bands...")
    processor.load_bands(target_resolution='10m')
    
    # Quality analysis
    logger.info("Performing quality analysis...")
    quality_analyzer = QualityAnalyzer(processor)
    radiometric_quality = quality_analyzer.assess_radiometric_quality()
    logger.info(f"Radiometric quality assessed for {len(radiometric_quality)} bands")
    
    # Vegetation indices
    logger.info("Computing vegetation indices...")
    veg_indices = processor.compute_vegetation_indices()
    logger.info(f"Computed {len(veg_indices)} vegetation indices: {list(veg_indices.keys())}")
    
    # Spectral analysis
    logger.info("Performing spectral analysis...")
    spectral_analyzer = SpectralAnalyzer(processor)
    spectral_analyzer.extract_spectral_signatures()
    pca_results = spectral_analyzer.perform_pca_analysis(n_components=3)
    logger.info(f"PCA: {pca_results.get('explained_variance_cumulative', [0])[0]:.2%} variance explained")
    
    # Classification
    logger.info("Performing classification...")
    classification = spectral_analyzer.classify_pixels(method='kmeans', n_classes=5)
    logger.info(f"Classification: {classification.get('n_classes', 0)} classes found")
    
    # Visualizations
    logger.info("Generating visualizations...")
    visualizer = SatelliteVisualizer(processor, f"{output_dir}/visualizations")
    visualizer.plot_rgb_composite('true_color')
    visualizer.plot_rgb_composite('false_color')
    visualizer.plot_rgb_composite('ndvi')
    visualizer.plot_spectral_signatures()
    visualizer.plot_classification_results(classification)
    visualizer.create_comprehensive_report()
    
    # Generate final report
    logger.info("Generating final report...")
    report = processor.generate_report()
    
    logger.info("=" * 60)
    logger.info("Processing completed successfully!")
    logger.info(f"Results saved to: {output_dir}")
    logger.info(f"Report: {output_dir}/processing_report.json")
    logger.info(f"Visualizations: {output_dir}/visualizations/")
    logger.info("=" * 60)

if __name__ == "__main__":
    process_satellite_data()