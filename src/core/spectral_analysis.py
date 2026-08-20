"""
Spectral Analysis Module for Hyperspectral Satellite Data
"""

import numpy as np
from scipy import interpolate
from scipy.signal import savgol_filter
from sklearn.decomposition import PCA
from sklearn.preprocessing import StandardScaler
from sklearn.cluster import KMeans, DBSCAN
import logging
logger = logging.getLogger(__name__)

class SpectralAnalyzer:
    """
    Advanced spectral analysis for multi-spectral satellite data
    """
    
    def __init__(self, processor):
        self.processor = processor
        self.spectral_signatures = {}
        self.pca_results = {}
        
    def extract_spectral_signatures(self, regions='all'):
        """
        Extract spectral signatures from regions of interest
        
        Args:
            regions: 'all', or numpy array of region labels
            
        Returns:
            Dictionary of spectral signatures
        """
        try:
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            # Get all available bands and their wavelengths
            bands = sorted([b for b in data_source.keys() if b in self.processor.BAND_NAMES])
            
            if not bands:
                logger.warning("No bands available for spectral analysis")
                return {}
                
            # Extract pixel values for each band
            signatures = {}
            for band in bands:
                if hasattr(data_source[band], 'values'):
                    signatures[band] = data_source[band].values.flatten()
                    
            # Create spectral matrix
            spectral_matrix = np.stack([signatures[b] for b in bands], axis=1)
            
            # Remove NaN values
            mask = ~np.any(np.isnan(spectral_matrix), axis=1)
            spectral_matrix_clean = spectral_matrix[mask]
            
            if len(spectral_matrix_clean) == 0:
                logger.warning("No valid pixels for spectral analysis")
                return {}
                
            # Store results
            self.spectral_signatures = {
                'matrix': spectral_matrix_clean,
                'bands': bands,
                'shape': spectral_matrix_clean.shape
            }
            
            logger.info(f"Spectral signature matrix shape: {spectral_matrix_clean.shape}")
            return self.spectral_signatures
            
        except Exception as e:
            logger.error(f"Error extracting spectral signatures: {e}")
            return {}
            
    def perform_pca_analysis(self, n_components=5):
        """
        Perform Principal Component Analysis on spectral data
        
        Args:
            n_components: Number of PCA components to extract
            
        Returns:
            PCA results dictionary
        """
        try:
            if not self.spectral_signatures:
                self.extract_spectral_signatures()
                
            if not self.spectral_signatures:
                return {}
                
            # Standardize the data
            scaler = StandardScaler()
            spectral_scaled = scaler.fit_transform(self.spectral_signatures['matrix'])
            
            # Perform PCA
            pca = PCA(n_components=min(n_components, spectral_scaled.shape[1]))
            pca_result = pca.fit_transform(spectral_scaled)
            
            self.pca_results = {
                'components': pca_result,
                'explained_variance': pca.explained_variance_ratio_,
                'explained_variance_cumulative': np.cumsum(pca.explained_variance_ratio_),
                'components_weights': pca.components_,
                'n_components': len(pca.explained_variance_ratio_)
            }
            
            logger.info(f"PCA completed: {len(pca.explained_variance_ratio_)} components")
            return self.pca_results
            
        except Exception as e:
            logger.error(f"Error performing PCA: {e}")
            return {}
            
    def classify_pixels(self, method='kmeans', n_classes=5):
        """
        Perform unsupervised classification of pixels
        
        Args:
            method: 'kmeans' or 'dbscan'
            n_classes: Number of classes for KMeans
            
        Returns:
            Class labels and statistics
        """
        try:
            if not self.spectral_signatures:
                self.extract_spectral_signatures()
                
            if not self.spectral_signatures:
                return {}
                
            data = self.spectral_signatures['matrix']
            
            if method == 'kmeans':
                kmeans = KMeans(n_clusters=n_classes, random_state=42, n_init=10)
                labels = kmeans.fit_predict(data)
                
                results = {
                    'method': 'kmeans',
                    'labels': labels,
                    'n_classes': n_classes,
                    'cluster_centers': kmeans.cluster_centers_,
                    'inertia': kmeans.inertia_
                }
                
            elif method == 'dbscan':
                # Normalize data first
                scaler = StandardScaler()
                data_scaled = scaler.fit_transform(data)
                
                dbscan = DBSCAN(eps=0.5, min_samples=5)
                labels = dbscan.fit_predict(data_scaled)
                
                results = {
                    'method': 'dbscan',
                    'labels': labels,
                    'n_classes': len(np.unique(labels)),
                    'clusters': np.unique(labels)
                }
                
            else:
                logger.warning(f"Unknown classification method: {method}")
                return {}
                
            # Calculate class statistics
            class_stats = {}
            for class_id in np.unique(labels):
                class_data = data[labels == class_id]
                if len(class_data) > 0:
                    class_stats[int(class_id)] = {
                        'n_pixels': len(class_data),
                        'percentage': len(class_data) / len(data) * 100,
                        'mean_spectra': np.mean(class_data, axis=0).tolist(),
                        'std_spectra': np.std(class_data, axis=0).tolist()
                    }
                    
            results['class_statistics'] = class_stats
            logger.info(f"Classification completed: {len(np.unique(labels))} classes")
            
            return results
            
        except Exception as e:
            logger.error(f"Error in classification: {e}")
            return {}
            
    def detect_anomalies(self, method='statistical', threshold=3.0):
        """
        Detect anomalies in spectral data
        
        Args:
            method: 'statistical' or 'pca'
            threshold: Anomaly detection threshold
            
        Returns:
            Anomaly indices and scores
        """
        try:
            if not self.spectral_signatures:
                self.extract_spectral_signatures()
                
            if not self.spectral_signatures:
                return {}
                
            data = self.spectral_signatures['matrix']
            
            if method == 'statistical':
                # Mahalanobis distance based anomaly detection
                mean_vector = np.mean(data, axis=0)
                cov_matrix = np.cov(data.T)
                inv_cov = np.linalg.pinv(cov_matrix)
                
                # Calculate Mahalanobis distance
                distances = np.array([(x - mean_vector).T @ inv_cov @ (x - mean_vector) 
                                     for x in data])
                
                # Find anomalies based on chi-square distribution
                from scipy.stats import chi2
                threshold_value = chi2.ppf(0.999, data.shape[1])
                anomalies = distances > threshold_value
                
                results = {
                    'anomaly_indices': np.where(anomalies)[0].tolist(),
                    'anomaly_scores': distances.tolist(),
                    'threshold': threshold_value,
                    'n_anomalies': int(np.sum(anomalies)),
                    'method': 'statistical'
                }
                
            elif method == 'pca':
                # PCA-based anomaly detection
                if not self.pca_results:
                    self.perform_pca_analysis()
                    
                if not self.pca_results:
                    return {}
                    
                # Reconstruction error based anomaly detection
                components = self.pca_results['components']
                weights = self.pca_results['components_weights']
                
                # Reconstruct data using PCA components
                reconstruction = components @ weights[:components.shape[1]]
                reconstruction_error = np.mean((data - reconstruction) ** 2, axis=1)
                
                # Find anomalies
                threshold_value = np.percentile(reconstruction_error, 99)
                anomalies = reconstruction_error > threshold_value
                
                results = {
                    'anomaly_indices': np.where(anomalies)[0].tolist(),
                    'anomaly_scores': reconstruction_error.tolist(),
                    'threshold': threshold_value,
                    'n_anomalies': int(np.sum(anomalies)),
                    'method': 'pca'
                }
                
            else:
                logger.warning(f"Unknown anomaly detection method: {method}")
                return {}
                
            logger.info(f"Anomaly detection completed: {results['n_anomalies']} anomalies found")
            return results
            
        except Exception as e:
            logger.error(f"Error in anomaly detection: {e}")
            return {}