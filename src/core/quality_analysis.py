"""
Quality Assessment and Analysis Module for Sentinel-2 Data
"""

import numpy as np
import xarray as xr
import matplotlib.pyplot as plt
import seaborn as sns
from scipy import stats
from scipy.ndimage import convolve
from sklearn.metrics import mean_squared_error
import logging
logger = logging.getLogger(__name__)

class QualityAnalyzer:
    """
    Comprehensive quality analysis for satellite imagery
    """
    
    def __init__(self, processor):
        self.processor = processor
        self.quality_metrics = {}
        
    def assess_radiometric_quality(self):
        """
        Assess radiometric quality of the image
        """
        results = {}
        
        for band, data in self.processor.band_data.items():
            if hasattr(data, 'values'):
                values = data.values.flatten()
                values = values[~np.isnan(values)]
                
                if len(values) > 0:
                    # Basic statistics
                    results[band] = {
                        'dynamic_range': float(np.max(values) - np.min(values)),
                        'signal_to_noise': float(np.mean(values) / (np.std(values) + 1e-10)),
                        'coefficient_variation': float(np.std(values) / (np.mean(values) + 1e-10)),
                        'skewness': float(stats.skew(values)),
                        'kurtosis': float(stats.kurtosis(values))
                    }
                    
        self.quality_metrics['radiometric'] = results
        return results
        
    def assess_geometric_quality(self, reference_band='B02'):
        """
        Assess geometric quality using band-to-band registration
        """
        results = {}
        
        if reference_band not in self.processor.band_data:
            logger.warning(f"Reference band {reference_band} not found")
            return results
            
        ref_data = self.processor.band_data[reference_band].values
        
        for band, data in self.processor.band_data.items():
            if band == reference_band:
                continue
                
            if hasattr(data, 'values'):
                test_data = data.values
                
                # Resample to match reference if needed
                if test_data.shape != ref_data.shape:
                    # Simple resize using interpolation
                    from scipy.ndimage import zoom
                    zoom_factors = (ref_data.shape[0] / test_data.shape[0],
                                   ref_data.shape[1] / test_data.shape[1])
                    test_data = zoom(test_data, zoom_factors, order=1)
                    
                # Calculate correlation
                if test_data.shape == ref_data.shape:
                    # Flatten and remove NaN
                    ref_flat = ref_data.flatten()
                    test_flat = test_data.flatten()
                    mask = ~(np.isnan(ref_flat) | np.isnan(test_flat))
                    
                    if np.any(mask):
                        correlation = np.corrcoef(ref_flat[mask], test_flat[mask])[0, 1]
                        rmse = np.sqrt(mean_squared_error(ref_flat[mask], test_flat[mask]))
                        
                        results[band] = {
                            'correlation': float(correlation),
                            'rmse': float(rmse),
                            'shape_match': test_data.shape == ref_data.shape
                        }
                        
        self.quality_metrics['geometric'] = results
        return results
        
    def detect_clouds(self, method='threshold'):
        """
        Detect clouds using various methods
        
        Args:
            method: 'threshold', 'tci', or 'cirrus'
            
        Returns:
            Cloud mask as numpy array
        """
        try:
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            if method == 'threshold':
                # Simple threshold method using visible bands
                if 'B04' in data_source and 'B03' in data_source:
                    red = data_source['B04'].values
                    green = data_source['B03'].values
                    
                    # Cloud detection using visible band ratios
                    cloud_score = (red + green) / 2
                    threshold = np.percentile(cloud_score, 90)
                    cloud_mask = cloud_score > threshold
                    
                    logger.info("Cloud detection completed using threshold method")
                    return cloud_mask
                    
            elif method == 'cirrus':
                # Using cirrus band
                if 'B10' in data_source:
                    cirrus = data_source['B10'].values
                    threshold = np.percentile(cirrus, 95)
                    cloud_mask = cirrus > threshold
                    
                    logger.info("Cloud detection completed using cirrus band")
                    return cloud_mask
                    
        except Exception as e:
            logger.error(f"Error in cloud detection: {e}")
            return None
            
    def calculate_surface_reflectance_quality(self):
        """
        Calculate quality indicators for surface reflectance
        """
        results = {}
        
        try:
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            if all(b in data_source for b in ['B01', 'B09', 'B10']):
                # Aerosol optical depth indicator
                aerosol = data_source['B01'].values
                water_vapor = data_source['B09'].values
                cirrus = data_source['B10'].values
                
                # Combine quality indicators
                quality_score = 1.0 / (1 + aerosol + water_vapor + cirrus)
                quality_score = np.clip(quality_score, 0, 1)
                
                results['surface_quality'] = {
                    'mean_quality': float(np.mean(quality_score)),
                    'good_pixels': float(np.sum(quality_score > 0.7) / quality_score.size * 100),
                    'poor_pixels': float(np.sum(quality_score < 0.3) / quality_score.size * 100)
                }
                
        except Exception as e:
            logger.error(f"Error calculating surface quality: {e}")
            
        return results