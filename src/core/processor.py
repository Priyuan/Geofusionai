"""
Core Sentinel-2 Data Processor
Advanced satellite image processing for research applications
"""

import os
import sys
import numpy as np
import xarray as xr
import rioxarray
import rasterio
from rasterio.warp import calculate_default_transform, reproject, Resampling
from rasterio.enums import Resampling
from rasterio.mask import mask
from rasterio.plot import show
import geopandas as gpd
from shapely.geometry import box
import xml.etree.ElementTree as ET
from pathlib import Path
from datetime import datetime
from typing import Dict, List, Tuple, Optional, Union
import warnings
warnings.filterwarnings('ignore')

import logging
logger = logging.getLogger(__name__)

class Sentinel2Processor:
    """
    Advanced Sentinel-2 Level 1C Processor with comprehensive capabilities
    for research-grade satellite data analysis.
    """
    
    BAND_NAMES = {
        'B01': 'Aerosol_60m',
        'B02': 'Blue_10m',
        'B03': 'Green_10m',
        'B04': 'Red_10m',
        'B05': 'RedEdge1_20m',
        'B06': 'RedEdge2_20m',
        'B07': 'RedEdge3_20m',
        'B08': 'NIR_10m',
        'B8A': 'NIR_20m',
        'B09': 'WaterVapor_60m',
        'B10': 'Cirrus_60m',
        'B11': 'SWIR1_20m',
        'B12': 'SWIR2_20m'
    }
    
    RESAMPLING_MAP = {
        '10m': {'B02', 'B03', 'B04', 'B08'},
        '20m': {'B05', 'B06', 'B07', 'B8A', 'B11', 'B12'},
        '60m': {'B01', 'B09', 'B10'}
    }
    
    def __init__(self, safe_path: Union[str, Path], output_dir: Optional[str] = None):
        """
        Initialize the Sentinel-2 processor
        
        Args:
            safe_path: Path to the .SAFE directory
            output_dir: Directory for output files
        """
        self.safe_path = Path(safe_path)
        self.output_dir = Path(output_dir) if output_dir else Path.cwd() / 'output'
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        self.band_data = {}
        self.metadata = {}
        self.quality_indicators = {}
        self.resampled_data = {}
        
        self._setup_logging()
        self._validate_input()
        self._parse_structure()
        self._load_metadata()
        
    def _setup_logging(self):
        """Configure logging for the processor"""
        log_file = self.output_dir / 'processing.log'
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(logging.Formatter('%(asctime)s - %(levelname)s - %(message)s'))
        logger.addHandler(file_handler)
        
    def _validate_input(self):
        """Validate the input SAFE directory"""
        if not self.safe_path.exists():
            raise FileNotFoundError(f"SAFE directory not found: {self.safe_path}")
            
        if not self.safe_path.suffix == '.SAFE':
            logger.warning(f"Directory does not have .SAFE extension: {self.safe_path}")
            
        # Check for required subdirectories
        required_dirs = ['GRANULE', 'DATASTRIP']
        for req_dir in required_dirs:
            if not any((self.safe_path / req_dir).exists() for _ in [True]):
                logger.warning(f"Could not find {req_dir} directory")
                
    def _parse_structure(self):
        """
        Parse the SAFE directory structure to locate all needed files
        """
        logger.info("Parsing SAFE directory structure...")
        
        # Find granule directory
        granule_dirs = list(self.safe_path.rglob("GRANULE"))
        if not granule_dirs:
            raise FileNotFoundError("No GRANULE directory found")
        self.granule_dir = granule_dirs[0]
        
        # Find image data directory
        img_dirs = list(self.granule_dir.rglob("IMG_DATA"))
        if not img_dirs:
            raise FileNotFoundError("No IMG_DATA directory found")
        self.img_dir = img_dirs[0]
        
        # Locate all band files
        self.band_files = {}
        for band in self.BAND_NAMES:
            band_pattern = f"*{band}.jp2"
            band_files = list(self.img_dir.glob(band_pattern))
            if band_files:
                self.band_files[band] = band_files[0]
                logger.info(f"Found band {band}: {band_files[0].name}")
            else:
                logger.warning(f"Band {band} not found")
                
        # Find quality files
        qi_dirs = list(self.safe_path.rglob("QI_DATA"))
        if qi_dirs:
            self.qi_dir = qi_dirs[0]
            self._load_quality_data()
            
    def _load_metadata(self):
        """Load and parse metadata from the SAFE file"""
        try:
            # Find MTD file
            mtd_files = list(self.safe_path.glob("*.xml"))
            if not mtd_files:
                logger.warning("No metadata XML file found")
                return
                
            mtd_file = mtd_files[0]
            tree = ET.parse(mtd_file)
            root = tree.getroot()
            
            # Extract key metadata
            namespace = {'n': 'http://www.esa.int/safe/sentinel-1.0'}
            
            # Get product info
            product_elem = root.find('.//n:Product_Info', namespace)
            if product_elem is not None:
                self.metadata['product'] = {}
                for child in product_elem:
                    self.metadata['product'][child.tag.split('}')[-1]] = child.text
                    
            # Get acquisition info
            acq_elem = root.find('.//n:Acquisition_Info', namespace)
            if acq_elem is not None:
                self.metadata['acquisition'] = {}
                for child in acq_elem:
                    self.metadata['acquisition'][child.tag.split('}')[-1]] = child.text
                    
            # Get geographic info
            geo_elem = root.find('.//n:Geographic_Info', namespace)
            if geo_elem is not None:
                self.metadata['geographic'] = {}
                self._parse_geographic(geo_elem, namespace)
                
            logger.info("Metadata loaded successfully")
            
        except Exception as e:
            logger.error(f"Error loading metadata: {e}")
            
    def _parse_geographic(self, geo_elem, namespace):
        """Parse geographic information from metadata"""
        # Parse coordinates
        coords = geo_elem.findall('.//n:COORDINATE', namespace)
        if coords:
            coordinates = []
            for coord in coords:
                lat = float(coord.find('.//n:LAT', namespace).text)
                lon = float(coord.find('.//n:LON', namespace).text)
                coordinates.append((lon, lat))
            self.metadata['geographic']['corners'] = coordinates
            
    def _load_quality_data(self):
        """Load quality assessment data"""
        quality_files = list(self.qi_dir.glob("*_QUALITY.xml"))
        for qf in quality_files:
            try:
                tree = ET.parse(qf)
                root = tree.getroot()
                
                # Extract quality metrics
                quality_type = qf.stem.split('_')[0]
                self.quality_indicators[quality_type] = {}
                
                for elem in root.iter():
                    if elem.text and elem.tag not in root.tag:
                        self.quality_indicators[quality_type][elem.tag.split('}')[-1]] = elem.text
                        
                logger.info(f"Loaded quality data from {qf.name}")
            except Exception as e:
                logger.error(f"Error loading quality file {qf.name}: {e}")
                
    def load_bands(self, bands: Optional[List[str]] = None, 
                   target_resolution: Optional[str] = None) -> Dict[str, xr.DataArray]:
        """
        Load specified bands from the SAFE file
        
        Args:
            bands: List of band names to load (e.g., ['B02', 'B03', 'B04', 'B08'])
            target_resolution: Target resolution ('10m', '20m', '60m')
            
        Returns:
            Dictionary of xarray DataArrays
        """
        if bands is None:
            bands = list(self.band_files.keys())
            
        logger.info(f"Loading bands: {bands}")
        
        for band in bands:
            if band not in self.band_files:
                logger.warning(f"Band {band} not available")
                continue
                
            try:
                # Open with rioxarray for better handling
                ds = rioxarray.open_rasterio(self.band_files[band], masked=True)
                
                # Convert to DataArray and store
                self.band_data[band] = ds
                logger.info(f"Loaded band {band}: shape {ds.shape}")
                
            except Exception as e:
                logger.error(f"Error loading band {band}: {e}")
                
        # Resample if target resolution specified
        if target_resolution and self.band_data:
            self._resample_bands(target_resolution)
            
        return self.band_data
        
    def _resample_bands(self, target_resolution: str):
        """
        Resample bands to target resolution
        
        Args:
            target_resolution: '10m', '20m', or '60m'
        """
        logger.info(f"Resampling bands to {target_resolution}")
        
        # Determine target bands for this resolution
        target_bands = self.RESAMPLING_MAP.get(target_resolution, set())
        if not target_bands:
            logger.warning(f"Unknown resolution: {target_resolution}")
            return
            
        # Get reference band (same resolution)
        ref_band = next(iter(target_bands))
        if ref_band not in self.band_data:
            logger.warning(f"Reference band {ref_band} not loaded")
            return
            
        ref_data = self.band_data[ref_band]
        
        for band, data in self.band_data.items():
            if band in target_bands:
                # Already correct resolution
                self.resampled_data[band] = data
                continue
                
            try:
                # Resample to match reference band
                resampled = data.rio.reproject_match(ref_data, 
                                                     resampling=Resampling.bilinear)
                self.resampled_data[band] = resampled
                logger.info(f"Resampled band {band} to {target_resolution}")
            except Exception as e:
                logger.error(f"Error resampling band {band}: {e}")
                
    def compute_vegetation_indices(self) -> Dict[str, xr.DataArray]:
        """
        Compute common vegetation indices for environmental monitoring
        
        Returns:
            Dictionary of computed indices
        """
        indices = {}
        
        try:
            # Get required bands (ensure they're loaded)
            required_bands = ['B04', 'B08', 'B02', 'B03', 'B11', 'B12']
            self.load_bands(required_bands)
            
            # Use resampled data if available
            data_source = self.resampled_data if self.resampled_data else self.band_data
            
            # NDVI (Normalized Difference Vegetation Index)
            if 'B04' in data_source and 'B08' in data_source:
                nir = data_source['B08'].astype(float)
                red = data_source['B04'].astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                indices['NDVI'] = ndvi
                logger.info("Computed NDVI")
                
            # NDWI (Normalized Difference Water Index)
            if 'B03' in data_source and 'B08' in data_source:
                green = data_source['B03'].astype(float)
                nir = data_source['B08'].astype(float)
                ndwi = (green - nir) / (green + nir + 1e-10)
                indices['NDWI'] = ndwi
                logger.info("Computed NDWI")
                
            # EVI (Enhanced Vegetation Index)
            if all(b in data_source for b in ['B04', 'B08', 'B02']):
                nir = data_source['B08'].astype(float)
                red = data_source['B04'].astype(float)
                blue = data_source['B02'].astype(float)
                evi = 2.5 * ((nir - red) / (nir + 6 * red - 7.5 * blue + 1))
                indices['EVI'] = evi
                logger.info("Computed EVI")
                
            # NDMI (Normalized Difference Moisture Index)
            if 'B08' in data_source and 'B11' in data_source:
                nir = data_source['B08'].astype(float)
                swir1 = data_source['B11'].astype(float)
                ndmi = (nir - swir1) / (nir + swir1 + 1e-10)
                indices['NDMI'] = ndmi
                logger.info("Computed NDMI")
                
            # SAVI (Soil Adjusted Vegetation Index)
            if 'B04' in data_source and 'B08' in data_source:
                nir = data_source['B08'].astype(float)
                red = data_source['B04'].astype(float)
                L = 0.5
                savi = ((nir - red) / (nir + red + L)) * (1 + L)
                indices['SAVI'] = savi
                logger.info("Computed SAVI")
                
        except Exception as e:
            logger.error(f"Error computing vegetation indices: {e}")
            
        return indices
        
    def compute_atmospheric_indices(self) -> Dict[str, xr.DataArray]:
        """
        Compute atmospheric and water quality indices
        
        Returns:
            Dictionary of atmospheric indices
        """
        indices = {}
        
        try:
            data_source = self.resampled_data if self.resampled_data else self.band_data
            
            # Aerosol Index
            if 'B01' in data_source:
                indices['Aerosol'] = data_source['B01']
                logger.info("Computed Aerosol index")
                
            # Water Vapor
            if 'B09' in data_source:
                indices['WaterVapor'] = data_source['B09']
                logger.info("Computed Water Vapor index")
                
            # Cirrus Cloud
            if 'B10' in data_source:
                indices['Cirrus'] = data_source['B10']
                logger.info("Computed Cirrus index")
                
        except Exception as e:
            logger.error(f"Error computing atmospheric indices: {e}")
            
        return indices
        
    def create_composite(self, bands: List[str], method: str = 'RGB') -> np.ndarray:
        """
        Create image composites for visualization
        
        Args:
            bands: List of band names to composite
            method: 'RGB', 'FalseColor', 'NDVI', or custom
            
        Returns:
            Composite image as numpy array
        """
        try:
            data_source = self.resampled_data if self.resampled_data else self.band_data
            
            if method == 'RGB':
                # True color: R, G, B
                rgb_bands = ['B04', 'B03', 'B02']
                composite = []
                for band in rgb_bands:
                    if band in data_source:
                        img = data_source[band].values
                        # Stretch to 0-255 for visualization
                        img = (img - img.min()) / (img.max() - img.min()) * 255
                        composite.append(img)
                composite = np.stack(composite, axis=-1) if composite else None
                
            elif method == 'FalseColor':
                # False color: NIR, R, G
                fc_bands = ['B08', 'B04', 'B03']
                composite = []
                for band in fc_bands:
                    if band in data_source:
                        img = data_source[band].values
                        img = (img - img.min()) / (img.max() - img.min()) * 255
                        composite.append(img)
                composite = np.stack(composite, axis=-1) if composite else None
                
            else:
                # Custom band combination
                composite = []
                for band in bands:
                    if band in data_source:
                        img = data_source[band].values
                        img = (img - img.min()) / (img.max() - img.min()) * 255
                        composite.append(img)
                composite = np.stack(composite, axis=-1) if composite else None
                
            return composite
            
        except Exception as e:
            logger.error(f"Error creating composite: {e}")
            return None
            
    def export_data(self, data, filename: str, format: str = 'tiff'):
        """
        Export processed data to file
        
        Args:
            data: Data to export
            filename: Output filename
            format: Output format ('tiff', 'netcdf', 'npy')
        """
        output_path = self.output_dir / filename
        
        try:
            if format == 'tiff':
                # Export as GeoTIFF
                if hasattr(data, 'rio'):
                    data.rio.to_raster(output_path.with_suffix('.tif'))
                else:
                    logger.warning("Data is not georeferenced, saving as numpy array")
                    np.save(output_path.with_suffix('.npy'), data)
                    
            elif format == 'netcdf':
                if hasattr(data, 'to_netcdf'):
                    data.to_netcdf(output_path.with_suffix('.nc'))
                else:
                    logger.warning("Cannot export to NetCDF, saving as numpy")
                    np.save(output_path.with_suffix('.npy'), data)
                    
            elif format == 'npy':
                np.save(output_path.with_suffix('.npy'), data)
                
            logger.info(f"Exported data to {output_path}")
            
        except Exception as e:
            logger.error(f"Error exporting data: {e}")
            
    def generate_report(self) -> Dict:
        """
        Generate a comprehensive processing report
        
        Returns:
            Dictionary containing processing statistics and metadata
        """
        report = {
            'timestamp': datetime.now().isoformat(),
            'input_file': str(self.safe_path),
            'metadata': self.metadata,
            'quality_assessment': self.quality_indicators,
            'bands_loaded': list(self.band_data.keys()),
            'bands_resampled': list(self.resampled_data.keys()),
            'statistics': {}
        }
        
        # Calculate basic statistics for loaded bands
        for band, data in self.band_data.items():
            if hasattr(data, 'values'):
                values = data.values.flatten()
                values = values[~np.isnan(values)]
                if len(values) > 0:
                    report['statistics'][band] = {
                        'min': float(np.min(values)),
                        'max': float(np.max(values)),
                        'mean': float(np.mean(values)),
                        'std': float(np.std(values)),
                        'percentile_25': float(np.percentile(values, 25)),
                        'percentile_75': float(np.percentile(values, 75))
                    }
                    
        # Save report
        report_path = self.output_dir / 'processing_report.json'
        with open(report_path, 'w') as f:
            json.dump(report, f, indent=2, default=str)
            
        logger.info(f"Report saved to {report_path}")
        return report