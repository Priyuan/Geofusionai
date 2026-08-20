"""
Sentinel-2 Data Processing System
Main entry point for satellite data analysis
"""

import argparse
import sys
from pathlib import Path
import logging
from datetime import datetime

# Add src to path
sys.path.append(str(Path(__file__).parent / 'src'))

from core.processor import Sentinel2Processor
from core.quality_analysis import QualityAnalyzer
from core.spectral_analysis import SpectralAnalyzer
from core.visualization import SatelliteVisualizer

def setup_logging():
    """Setup logging configuration"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(f'processing_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log')
        ]
    )
    return logging.getLogger(__name__)

def main():
    """Main execution function"""
    parser = argparse.ArgumentParser(
        description='Sentinel-2 Data Processing System',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py -i /path/to/S2A_*.SAFE -o ./output
  python main.py -i /path/to/S2A_*.SAFE -o ./output --bands B02 B03 B04 B08
  python main.py -i /path/to/S2A_*.SAFE -o ./output --analysis all --visualize
        """
    )
    
    parser.add_argument('-i', '--input', required=True, 
                       help='Path to Sentinel-2 .SAFE directory')
    parser.add_argument('-o', '--output', default='./output',
                       help='Output directory for results')
    parser.add_argument('--bands', nargs='+',
                       help='Specific bands to process (e.g., B02 B03 B04 B08)')
    parser.add_argument('--resolution', choices=['10m', '20m', '60m'],
                       help='Target resolution for resampling')
    parser.add_argument('--analysis', choices=['all', 'vegetation', 'quality', 'spectral'],
                       default='all', help='Type of analysis to perform')
    parser.add_argument('--visualize', action='store_true',
                       help='Generate visualizations')
    parser.add_argument('--export', choices=['tiff', 'netcdf', 'npy'],
                       help='Export format for processed data')
    parser.add_argument('--classify', action='store_true',
                       help='Perform unsupervised classification')
    parser.add_argument('--n_classes', type=int, default=5,
                       help='Number of classes for classification')
    
    args = parser.parse_args()
    
    # Setup logging
    logger = setup_logging()
    logger.info("=" * 60)
    logger.info("Sentinel-2 Data Processing System")
    logger.info("=" * 60)
    logger.info(f"Input: {args.input}")
    logger.info(f"Output: {args.output}")
    
    try:
        # Initialize processor
        logger.info("Initializing Sentinel-2 processor...")
        processor = Sentinel2Processor(args.input, args.output)
        
        # Load bands
        bands = args.bands if args.bands else None
        logger.info(f"Loading bands: {bands if bands else 'all'}")
        processor.load_bands(bands, args.resolution)
        
        # Initialize analyzers
        quality_analyzer = QualityAnalyzer(processor)
        spectral_analyzer = SpectralAnalyzer(processor)
        visualizer = SatelliteVisualizer(processor, args.output)
        
        # Perform analyses
        results = {}
        
        if args.analysis in ['all', 'quality']:
            logger.info("Performing quality analysis...")
            results['quality'] = quality_analyzer.assess_radiometric_quality()
            results['geometric_quality'] = quality_analyzer.assess_geometric_quality()
            results['cloud_mask'] = quality_analyzer.detect_clouds()
            logger.info("Quality analysis completed")
            
        if args.analysis in ['all', 'vegetation']:
            logger.info("Computing vegetation indices...")
            results['vegetation_indices'] = processor.compute_vegetation_indices()
            logger.info("Vegetation analysis completed")
            
        if args.analysis in ['all', 'spectral']:
            logger.info("Performing spectral analysis...")
            results['spectral_signatures'] = spectral_analyzer.extract_spectral_signatures()
            results['pca'] = spectral_analyzer.perform_pca_analysis()
            
            if args.classify:
                logger.info(f"Performing classification with {args.n_classes} classes...")
                results['classification'] = spectral_analyzer.classify_pixels(n_classes=args.n_classes)
                
            results['anomalies'] = spectral_analyzer.detect_anomalies()
            logger.info("Spectral analysis completed")
            
        # Generate visualizations
        if args.visualize:
            logger.info("Generating visualizations...")
            visualizer.plot_rgb_composite('true_color')
            visualizer.plot_rgb_composite('false_color')
            visualizer.plot_rgb_composite('ndvi')
            visualizer.plot_spectral_signatures()
            
            if args.classify and 'classification' in results:
                visualizer.plot_classification_results(results['classification'])
                
            visualizer.create_comprehensive_report()
            logger.info("Visualizations completed")
            
        # Export data
        if args.export:
            logger.info(f"Exporting data to {args.export} format...")
            processor.export_data(processor.band_data, 'all_bands', args.export)
            
            if 'vegetation_indices' in results:
                for idx_name, idx_data in results['vegetation_indices'].items():
                    processor.export_data(idx_data, f'vegetation_index_{idx_name}', args.export)
                    
            logger.info("Export completed")
            
        # Generate report
        logger.info("Generating final report...")
        report = processor.generate_report()
        
        # Print summary
        logger.info("=" * 60)
        logger.info("Processing Complete!")
        logger.info("=" * 60)
        logger.info(f"Processed {len(processor.band_data)} bands")
        logger.info(f"Output directory: {args.output}")
        logger.info(f"Report: {args.output}/processing_report.json")
        
        if args.visualize:
            logger.info(f"Visualizations: {args.output}/visualizations/")
            
        logger.info("=" * 60)
        
    except Exception as e:
        logger.error(f"Error during processing: {e}", exc_info=True)
        sys.exit(1)

if __name__ == "__main__":
    main()