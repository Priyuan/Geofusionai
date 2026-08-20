"""
Advanced Visualization Module for Satellite Data Analysis
"""

import numpy as np
import matplotlib.pyplot as plt
import matplotlib.gridspec as gridspec
from matplotlib.colors import LinearSegmentedColormap
import seaborn as sns
from mpl_toolkits.axes_grid1 import make_axes_locatable
from pathlib import Path
from datetime import datetime
import logging

# Try to import cartopy, but don't fail if not available
try:
    import cartopy.crs as ccrs
    import cartopy.feature as cfeature
    CARTOPY_AVAILABLE = True
    print("Cartopy available for map visualizations")
except ImportError:
    CARTOPY_AVAILABLE = False
    print("Cartopy not available - map visualizations will be disabled")

logger = logging.getLogger(__name__)

class SatelliteVisualizer:
    """
    Comprehensive visualization for satellite data products
    """
    
    def __init__(self, processor, output_dir='visualizations'):
        self.processor = processor
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True)
        
        # Set up plotting style
        try:
            plt.style.use('seaborn-v0_8-darkgrid')
        except:
            plt.style.use('default')
        sns.set_palette("husl")
        print(f"Visualizer initialized. Output directory: {self.output_dir}")
        
    def plot_rgb_composite(self, method='true_color', title=None, save=True):
        """
        Plot RGB composite image
        
        Args:
            method: 'true_color', 'false_color', 'ndvi'
            title: Plot title
            save: Whether to save the figure
        """
        try:
            print(f"Creating {method} composite...")
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            if method == 'ndvi':
                # NDVI with color map
                if 'B04' in data_source and 'B08' in data_source:
                    nir = data_source['B08'].values.astype(float)
                    red = data_source['B04'].values.astype(float)
                    ndvi = (nir - red) / (nir + red + 1e-10)
                    
                    fig, ax = plt.subplots(figsize=(12, 10))
                    im = ax.imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
                    ax.set_title('NDVI Composite', fontsize=16, fontweight='bold')
                    divider = make_axes_locatable(ax)
                    cax = divider.append_axes("right", size="5%", pad=0.05)
                    plt.colorbar(im, cax=cax, label='NDVI')
                    
                    if save:
                        filename = f'ndvi_composite_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
                        plt.savefig(self.output_dir / filename, dpi=300, bbox_inches='tight')
                        print(f"Saved NDVI composite to {filename}")
                    plt.close()
                    return
            
            # Create RGB composite
            if method == 'true_color':
                bands = ['B04', 'B03', 'B02']
                title = title or "True Color Composite (RGB: 4-3-2)"
            elif method == 'false_color':
                bands = ['B08', 'B04', 'B03']
                title = title or "False Color Composite (RGB: 8-4-3)"
            else:
                print(f"Unknown method: {method}")
                return
                
            composite = []
            for band in bands:
                if band in data_source:
                    img = data_source[band].values
                    # Normalize to 0-255
                    img = (img - np.nanmin(img)) / (np.nanmax(img) - np.nanmin(img) + 1e-10) * 255
                    composite.append(img)
                    
            if not composite:
                print("No bands available for composite")
                return
                
            composite = np.stack(composite, axis=-1)
            composite = np.clip(composite, 0, 255).astype(np.uint8)
            
            fig, ax = plt.subplots(figsize=(12, 10))
            ax.imshow(composite)
            ax.set_title(title, fontsize=16, fontweight='bold')
            ax.set_axis_off()
            
            if save:
                filename = f"{method}_composite_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png"
                plt.savefig(self.output_dir / filename, dpi=300, bbox_inches='tight')
                print(f"Saved composite to {filename}")
                
            plt.close()
            
        except Exception as e:
            print(f"Error plotting RGB composite: {e}")
            logger.error(f"Error plotting RGB composite: {e}")
            
    def plot_spectral_signatures(self, n_samples=1000, save=True):
        """
        Plot spectral signatures from the data
        
        Args:
            n_samples: Number of pixels to sample
            save: Whether to save the figure
        """
        try:
            print("Plotting spectral signatures...")
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            # Get available bands and their wavelengths (approximate)
            bands = sorted([b for b in data_source.keys() if b in self.processor.BAND_NAMES])
            wavelengths = {
                'B01': 443, 'B02': 490, 'B03': 560, 'B04': 665,
                'B05': 705, 'B06': 740, 'B07': 783, 'B08': 842,
                'B8A': 865, 'B09': 945, 'B10': 1375, 'B11': 1610,
                'B12': 2190
            }
            
            if not bands:
                print("No bands available for spectral signatures")
                return
                
            # Extract spectra for random pixels
            spectra = []
            for band in bands:
                if band in data_source and hasattr(data_source[band], 'values'):
                    values = data_source[band].values.flatten()
                    # Sample random pixels
                    indices = np.random.choice(len(values), min(n_samples, len(values)), replace=False)
                    spectra.append(values[indices])
                    
            if not spectra:
                print("No spectral data available")
                return
                
            spectra = np.array(spectra)
            wavelengths_values = [wavelengths.get(b, 0) for b in bands]
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
            
            # Plot individual spectra
            for i in range(min(50, spectra.shape[1])):
                ax1.plot(wavelengths_values, spectra[:, i], alpha=0.3, linewidth=0.5)
            ax1.set_xlabel('Wavelength (nm)', fontsize=12)
            ax1.set_ylabel('Reflectance (DN)', fontsize=12)
            ax1.set_title('Random Spectral Signatures', fontsize=14, fontweight='bold')
            ax1.grid(True, alpha=0.3)
            
            # Plot mean and standard deviation
            mean_spectrum = np.mean(spectra, axis=1)
            std_spectrum = np.std(spectra, axis=1)
            
            ax2.plot(wavelengths_values, mean_spectrum, 'b-', linewidth=2, label='Mean')
            ax2.fill_between(wavelengths_values, 
                            mean_spectrum - std_spectrum, 
                            mean_spectrum + std_spectrum, 
                            alpha=0.3, label='±1 Std')
            ax2.set_xlabel('Wavelength (nm)', fontsize=12)
            ax2.set_ylabel('Reflectance (DN)', fontsize=12)
            ax2.set_title('Mean Spectral Signature', fontsize=14, fontweight='bold')
            ax2.legend(loc='best')
            ax2.grid(True, alpha=0.3)
            
            plt.tight_layout()
            
            if save:
                filename = f'spectral_signatures_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
                plt.savefig(self.output_dir / filename, dpi=300, bbox_inches='tight')
                print(f"Saved spectral signatures to {filename}")
                
            plt.close()
            
        except Exception as e:
            print(f"Error plotting spectral signatures: {e}")
            logger.error(f"Error plotting spectral signatures: {e}")
            
    def plot_classification_results(self, classification_results, save=True):
        """
        Plot classification results
        
        Args:
            classification_results: Results from SpectralAnalyzer.classify_pixels()
            save: Whether to save the figure
        """
        try:
            if not classification_results or 'labels' not in classification_results:
                print("No classification results to plot")
                return
                
            print("Plotting classification results...")
            labels = classification_results['labels']
            n_classes = classification_results['n_classes']
            
            fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(16, 6))
            
            # Plot class distribution
            class_counts = np.bincount(labels)
            class_percentages = class_counts / len(labels) * 100
            
            bars = ax1.bar(range(len(class_counts)), class_counts, color=sns.color_palette("husl", len(class_counts)))
            ax1.set_xlabel('Class ID', fontsize=12)
            ax1.set_ylabel('Number of Pixels', fontsize=12)
            ax1.set_title('Class Distribution', fontsize=14, fontweight='bold')
            ax1.set_xticks(range(len(class_counts)))
            
            # Add percentage labels on bars
            for i, bar in enumerate(bars):
                height = bar.get_height()
                ax1.text(bar.get_x() + bar.get_width()/2., height + height*0.01,
                        f'{class_percentages[i]:.1f}%', ha='center', va='bottom')
            
            # Plot class statistics (mean spectra per class)
            if 'class_statistics' in classification_results:
                stats = classification_results['class_statistics']
                wavelengths = [443, 490, 560, 665, 705, 740, 783, 842, 865, 945, 1375, 1610, 2190]
                
                for class_id, class_stats in stats.items():
                    if 'mean_spectra' in class_stats:
                        ax2.plot(wavelengths[:len(class_stats['mean_spectra'])], 
                                class_stats['mean_spectra'], 
                                label=f'Class {class_id}', linewidth=2)
                        
                ax2.set_xlabel('Wavelength (nm)', fontsize=12)
                ax2.set_ylabel('Mean Reflectance (DN)', fontsize=12)
                ax2.set_title('Mean Spectral Signatures by Class', fontsize=14, fontweight='bold')
                ax2.legend(loc='best')
                ax2.grid(True, alpha=0.3)
                
            plt.tight_layout()
            
            if save:
                filename = f'classification_results_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
                plt.savefig(self.output_dir / filename, dpi=300, bbox_inches='tight')
                print(f"Saved classification results to {filename}")
                
            plt.close()
            
        except Exception as e:
            print(f"Error plotting classification results: {e}")
            logger.error(f"Error plotting classification results: {e}")
            
    def create_comprehensive_report(self):
        """
        Create a comprehensive visualization report
        """
        try:
            print("Creating comprehensive report...")
            # Create a multi-panel figure
            fig = plt.figure(figsize=(20, 20))
            gs = gridspec.GridSpec(3, 3, figure=fig, hspace=0.3, wspace=0.3)
            
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            # Plot RGB composite
            ax1 = fig.add_subplot(gs[0, 0])
            composite = []
            for band in ['B04', 'B03', 'B02']:
                if band in data_source:
                    img = data_source[band].values
                    img = (img - np.nanmin(img)) / (np.nanmax(img) - np.nanmin(img) + 1e-10) * 255
                    composite.append(img)
            if composite:
                composite = np.stack(composite, axis=-1)
                composite = np.clip(composite, 0, 255).astype(np.uint8)
                ax1.imshow(composite)
                ax1.set_title('True Color', fontsize=12, fontweight='bold')
            ax1.set_axis_off()
            
            # Plot False color
            ax2 = fig.add_subplot(gs[0, 1])
            composite = []
            for band in ['B08', 'B04', 'B03']:
                if band in data_source:
                    img = data_source[band].values
                    img = (img - np.nanmin(img)) / (np.nanmax(img) - np.nanmin(img) + 1e-10) * 255
                    composite.append(img)
            if composite:
                composite = np.stack(composite, axis=-1)
                composite = np.clip(composite, 0, 255).astype(np.uint8)
                ax2.imshow(composite)
                ax2.set_title('False Color', fontsize=12, fontweight='bold')
            ax2.set_axis_off()
            
            # Plot NDVI
            ax3 = fig.add_subplot(gs[0, 2])
            if 'B04' in data_source and 'B08' in data_source:
                nir = data_source['B08'].values.astype(float)
                red = data_source['B04'].values.astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                im = ax3.imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
                ax3.set_title('NDVI', fontsize=12, fontweight='bold')
                divider = make_axes_locatable(ax3)
                cax = divider.append_axes("right", size="5%", pad=0.05)
                plt.colorbar(im, cax=cax)
            ax3.set_axis_off()
            
            # Spectral analysis plots
            ax4 = fig.add_subplot(gs[1, 0])
            bands = sorted([b for b in data_source.keys() if b in ['B02', 'B03', 'B04', 'B08']])
            spectra = []
            for band in bands:
                if band in data_source and hasattr(data_source[band], 'values'):
                    values = data_source[band].values.flatten()
                    spectra.append(np.nanmedian(values))
            if spectra:
                ax4.bar(bands, spectra, color='skyblue')
                ax4.set_title('Band Medians', fontsize=12, fontweight='bold')
                ax4.tick_params(axis='x', rotation=45)
                
            # Quality metrics
            ax5 = fig.add_subplot(gs[1, 1])
            quality_data = self.processor.quality_indicators
            if quality_data:
                metrics = []
                values = []
                for key, val in quality_data.items():
                    if isinstance(val, dict):
                        for k, v in val.items():
                            try:
                                metrics.append(f"{key}_{k[:10]}")
                                values.append(float(v))
                            except:
                                pass
                if values:
                    ax5.bar(range(len(values)), values, color='lightcoral')
                    ax5.set_title('Quality Metrics', fontsize=12, fontweight='bold')
                    ax5.set_xticks(range(len(values)))
                    ax5.set_xticklabels(metrics, rotation=45, ha='right')
                    
            # Statistics
            ax6 = fig.add_subplot(gs[1, 2])
            if 'B02' in data_source:
                values = data_source['B02'].values.flatten()
                values = values[~np.isnan(values)]
                if len(values) > 0:
                    ax6.hist(values, bins=50, color='purple', alpha=0.7)
                    ax6.set_title('Blue Band Histogram', fontsize=12, fontweight='bold')
                    ax6.set_xlabel('DN')
                    ax6.set_ylabel('Frequency')
                    
            # Classification results placeholder
            ax7 = fig.add_subplot(gs[2, 0])
            ax7.text(0.5, 0.5, 'Classification Results\n(Run --classify)', 
                    ha='center', va='center', fontsize=12, transform=ax7.transAxes)
            ax7.set_axis_off()
            
            # PCA results placeholder
            ax8 = fig.add_subplot(gs[2, 1])
            ax8.text(0.5, 0.5, 'PCA Analysis\n(Run spectral analysis)', 
                    ha='center', va='center', fontsize=12, transform=ax8.transAxes)
            ax8.set_axis_off()
            
            # Metadata
            ax9 = fig.add_subplot(gs[2, 2])
            metadata_text = f"Product: {self.processor.safe_path.name}\n"
            if 'acquisition' in self.processor.metadata:
                metadata_text += f"Acquisition: {str(self.processor.metadata.get('acquisition', {}))[:50]}\n"
            metadata_text += f"Bands: {len(self.processor.band_data)}\n"
            metadata_text += f"Cartopy: {'Available' if CARTOPY_AVAILABLE else 'Not Available'}"
            ax9.text(0.1, 0.9, metadata_text, fontsize=10, va='top', transform=ax9.transAxes)
            ax9.set_title('Metadata', fontsize=12, fontweight='bold')
            ax9.set_axis_off()
            
            plt.suptitle('Sentinel-2 Data Analysis Report', fontsize=20, fontweight='bold', y=0.98)
            
            # Save report
            filename = f'comprehensive_report_{datetime.now().strftime("%Y%m%d_%H%M%S")}.png'
            plt.savefig(self.output_dir / filename, dpi=300, bbox_inches='tight')
            print(f"Saved comprehensive report to {filename}")
            
            plt.close()
            
        except Exception as e:
            print(f"Error creating comprehensive report: {e}")
            logger.error(f"Error creating comprehensive report: {e}")