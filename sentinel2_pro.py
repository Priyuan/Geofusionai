"""
SENTINEL-2 PROFESSIONAL REMOTE SENSING SOFTWARE
Complete Quality Assessment + Vegetation Analysis
"""

import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg
import io
import time
from datetime import datetime
import json

sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2Professional:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        self.image_history = []
        self.history_index = -1
        self.band_data = {}
        self.quality_results = {}
        self.vegetation_indices = {}
        self.current_display = None
        
        # Create context
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Professional Remote Sensing', width=1600, height=950)
        
        # Set theme
        self.set_theme()
        
        # Create GUI
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def set_theme(self):
        """Set professional theme"""
        with dpg.theme() as theme:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (18, 18, 20, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (25, 25, 28, 255))
                dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (35, 35, 40, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Button, (41, 128, 185, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (52, 152, 219, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Text, (220, 220, 220, 255))
        dpg.bind_theme(theme)
    
    def create_gui(self):
        """Create main GUI"""
        with dpg.window(label="##Main", tag="main", no_title_bar=True, width=1580, height=930):
            
            # Title bar
            with dpg.group(horizontal=True):
                dpg.add_text("SENTINEL-2 PROFESSIONAL", color=[41, 128, 185, 255])
                dpg.add_text("| Remote Sensing & Quality Analysis", color=[100, 200, 255, 255])
                dpg.add_spacer(width=850)
                dpg.add_button(label="X", callback=lambda: dpg.stop_dearpygui(), width=30)
            
            dpg.add_spacer(height=5)
            dpg.add_separator()
            dpg.add_spacer(height=5)
            
            # Main layout
            with dpg.group(horizontal=True):
                # Left Panel - Controls
                with dpg.child_window(width=400, height=870):
                    self.create_controls()
                
                # Center Panel - Image
                with dpg.child_window(width=780, height=870):
                    self.create_image_panel()
                
                # Right Panel - Quality & Indices
                with dpg.child_window(width=370, height=870):
                    self.create_quality_panel()
    
    def create_controls(self):
        """Create control panel"""
        dpg.add_text("DATA SOURCE", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            width=380
        )
        
        dpg.add_button(label="LOAD ALL DATA & QUALITY", callback=self.load_all_data, width=380, height=30)
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("ORIGINAL BANDS", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        
        # Band buttons
        bands = [
            ('B01 - Aerosol', 'B01'),
            ('B02 - Blue', 'B02'),
            ('B03 - Green', 'B03'),
            ('B04 - Red', 'B04'),
            ('B05 - RedEdge1', 'B05'),
            ('B06 - RedEdge2', 'B06'),
            ('B07 - RedEdge3', 'B07'),
            ('B08 - NIR', 'B08'),
            ('B8A - Narrow NIR', 'B8A'),
            ('B09 - Water Vapor', 'B09'),
            ('B10 - Cirrus', 'B10'),
            ('B11 - SWIR1', 'B11'),
            ('B12 - SWIR2', 'B12')
        ]
        
        with dpg.group(horizontal=True):
            with dpg.group():
                for name, band in bands[:7]:
                    dpg.add_button(label=name, callback=lambda s,a,u: self.show_original_band(u), 
                                  user_data=band, width=185)
            with dpg.group():
                for name, band in bands[7:]:
                    dpg.add_button(label=name, callback=lambda s,a,u: self.show_original_band(u), 
                                  user_data=band, width=185)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("VEGETATION INDICES", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        
        indices = [
            ('NDVI - Health', 'NDVI'),
            ('NDWI - Water', 'NDWI'),
            ('EVI - Enhanced', 'EVI'),
            ('SAVI - Soil Adjusted', 'SAVI'),
            ('NDMI - Moisture', 'NDMI'),
            ('LAI - Leaf Area', 'LAI')
        ]
        
        for name, idx in indices:
            dpg.add_button(label=name, callback=lambda s,a,u: self.show_vegetation_index(u), 
                          user_data=idx, width=380)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("COMPOSITE IMAGES", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_button(label="True Color RGB", callback=lambda: self.show_composite('RGB'), width=185)
        dpg.add_button(label="False Color (NIR)", callback=lambda: self.show_composite('False'), width=185)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_button(label="RUN COMPLETE ANALYSIS", callback=self.run_complete_analysis, 
                      width=380, height=35)
        dpg.add_progress_bar(tag="progress", width=380, default_value=0)
        dpg.add_text("Ready", tag="status")
    
    def create_image_panel(self):
        """Create image display panel"""
        dpg.add_text("IMAGE VIEWER", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("", tag="image_info", color=[150, 150, 150, 255])
        dpg.add_spacer(height=5)
        
        # Texture for image
        with dpg.texture_registry():
            placeholder = np.ones((500, 600, 4), dtype=np.float32) * 0.08
            placeholder[200:300, 250:350] = [0.2, 0.4, 0.2, 1.0]
            dpg.add_dynamic_texture(600, 500, placeholder.flatten(), tag="image_texture")
        
        dpg.add_image("image_texture", width=760, height=650, tag="image_display")
        
        dpg.add_spacer(height=5)
        with dpg.group(horizontal=True):
            dpg.add_button(label="Previous", callback=self.prev_image, width=100)
            dpg.add_text("", tag="nav_info")
            dpg.add_button(label="Next", callback=self.next_image, width=100)
            dpg.add_button(label="Save", callback=self.save_image, width=100)
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        dpg.add_text("STATISTICS", color=[41, 128, 185, 255])
        dpg.add_text("", tag="stats_display", color=[200, 200, 200, 255])
    
    def create_quality_panel(self):
        """Create quality assessment panel"""
        dpg.add_text("QUALITY ASSESSMENT", color=[41, 128, 185, 255])
        dpg.add_spacer(height=5)
        
        # Sensor Quality
        dpg.add_text("SENSOR QUALITY", color=[100, 200, 255, 255])
        dpg.add_text("", tag="sensor_quality", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        # Geometric Quality
        dpg.add_text("GEOMETRIC QUALITY", color=[100, 200, 255, 255])
        dpg.add_text("", tag="geometric_quality", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        # Radiometric Quality
        dpg.add_text("RADIOMETRIC QUALITY", color=[100, 200, 255, 255])
        dpg.add_text("", tag="radiometric_quality", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        # Vegetation Indices Results
        dpg.add_text("VEGETATION INDICES RESULTS", color=[41, 128, 185, 255])
        dpg.add_text("", tag="indices_results", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        # Console
        dpg.add_text("CONSOLE", color=[41, 128, 185, 255])
        dpg.add_input_text(
            tag="console",
            default_value="Ready for analysis...",
            multiline=True,
            readonly=True,
            width=350,
            height=200
        )
    
    def log(self, message):
        """Log to console"""
        current = dpg.get_value("console")
        timestamp = datetime.now().strftime("%H:%M:%S")
        dpg.set_value("console", current + f"\n[{timestamp}] {message}")
        dpg.set_value("status", message)
        print(message)
    
    def update_progress(self, value, message=""):
        dpg.set_value("progress", value)
        if message:
            self.log(message)
    
    def load_all_data(self):
        """Load all data and perform quality assessment"""
        self.safe_path = dpg.get_value("file_path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Path not found!")
            return
        
        self.log("Loading Sentinel-2 data...")
        self.update_progress(0.1, "Initializing processor...")
        
        try:
            from src.core.processor import Sentinel2Processor
            from src.core.quality_analysis import QualityAnalyzer
            from src.core.spectral_analysis import SpectralAnalyzer
            
            # Initialize processor
            self.processor = Sentinel2Processor(self.safe_path, './output')
            self.update_progress(0.2, "Loading all 13 bands...")
            
            # Load ALL bands
            all_bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
            self.processor.load_bands(all_bands)
            self.update_progress(0.4, "Bands loaded!")
            
            self.band_data = self.processor.band_data
            
            # Quality Analysis
            self.log("Performing quality analysis...")
            qa = QualityAnalyzer(self.processor)
            
            # 1. Sensor Quality (Radiometric)
            self.update_progress(0.5, "Assessing sensor quality...")
            radio_quality = qa.assess_radiometric_quality()
            self.display_sensor_quality(radio_quality)
            
            # 2. Geometric Quality
            self.update_progress(0.6, "Assessing geometric quality...")
            geo_quality = qa.assess_geometric_quality()
            self.display_geometric_quality(geo_quality)
            
            # 3. Radiometric Quality
            self.update_progress(0.7, "Assessing radiometric quality...")
            self.display_radiometric_quality(radio_quality)
            
            # 4. Compute Vegetation Indices
            self.update_progress(0.8, "Computing vegetation indices...")
            self.vegetation_indices = self.processor.compute_vegetation_indices()
            self.display_indices_results()
            
            # Show RGB
            self.show_composite('RGB')
            
            self.update_progress(1.0, "Complete!")
            self.log("All data loaded and analyzed!")
            
        except Exception as e:
            self.log(f"ERROR: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
    
    def display_sensor_quality(self, quality_data):
        """Display sensor quality metrics"""
        text = ""
        if isinstance(quality_data, dict):
            for band, metrics in quality_data.items():
                if isinstance(metrics, dict):
                    text += f"{band}:\n"
                    for key, value in metrics.items():
                        if isinstance(value, (int, float)):
                            text += f"  {key}: {value:.4f}\n"
        dpg.set_value("sensor_quality", text if text else "Sensor quality data available")
    
    def display_geometric_quality(self, quality_data):
        """Display geometric quality metrics"""
        text = ""
        if isinstance(quality_data, dict):
            for band, metrics in quality_data.items():
                if isinstance(metrics, dict):
                    text += f"{band}:\n"
                    for key, value in metrics.items():
                        if isinstance(value, (int, float)):
                            text += f"  {key}: {value:.4f}\n"
        dpg.set_value("geometric_quality", text if text else "Geometric quality data available")
    
    def display_radiometric_quality(self, quality_data):
        """Display radiometric quality metrics"""
        text = ""
        if isinstance(quality_data, dict):
            for band, metrics in quality_data.items():
                if isinstance(metrics, dict):
                    text += f"{band}:\n"
                    for key, value in metrics.items():
                        if isinstance(value, (int, float)):
                            text += f"  {key}: {value:.4f}\n"
        dpg.set_value("radiometric_quality", text if text else "Radiometric quality data available")
    
    def display_indices_results(self):
        """Display vegetation indices results"""
        text = ""
        if self.vegetation_indices:
            for idx_name, idx_data in self.vegetation_indices.items():
                if hasattr(idx_data, 'values'):
                    values = idx_data.values.flatten()
                    values = values[~np.isnan(values)]
                    if len(values) > 0:
                        text += f"{idx_name}:\n"
                        text += f"  Mean: {np.mean(values):.4f}\n"
                        text += f"  Min:  {np.min(values):.4f}\n"
                        text += f"  Max:  {np.max(values):.4f}\n"
                        text += f"  Std:  {np.std(values):.4f}\n\n"
        dpg.set_value("indices_results", text if text else "Compute indices first")
    
    def show_original_band(self, band_name):
        """Display original band"""
        if not self.band_data or band_name not in self.band_data:
            self.log(f"Band {band_name} not available")
            return
        
        self.log(f"Showing original band: {band_name}")
        data = self.band_data[band_name].values[0].copy()
        
        # Normalize
        data = (data - np.nanmin(data)) / (np.nanmax(data) - np.nanmin(data) + 1e-10)
        data = np.clip(data, 0, 1)
        
        # Convert to RGBA
        h, w = data.shape
        if h > 500 or w > 600:
            from skimage.transform import resize
            data = resize(data, (500, 600), preserve_range=True)
            h, w = data.shape
        
        img_rgba = np.zeros((h, w, 4), dtype=np.float32)
        img_rgba[:, :, 0] = data
        img_rgba[:, :, 1] = data
        img_rgba[:, :, 2] = data
        img_rgba[:, :, 3] = 1.0
        
        self.display_image(img_rgba, f"Band {band_name}")
    
    def show_vegetation_index(self, index_name):
        """Display vegetation index"""
        if not self.vegetation_indices or index_name not in self.vegetation_indices:
            self.log(f"Index {index_name} not available. Run analysis first.")
            return
        
        self.log(f"Showing: {index_name}")
        data = self.vegetation_indices[index_name].values[0].copy()
        
        # Normalize
        data = (data - np.nanmin(data)) / (np.nanmax(data) - np.nanmin(data) + 1e-10)
        data = np.clip(data, 0, 1)
        
        # Convert to RGBA with colormap
        h, w = data.shape
        if h > 500 or w > 600:
            from skimage.transform import resize
            data = resize(data, (500, 600), preserve_range=True)
            h, w = data.shape
        
        # Create colormap
        img_rgba = np.zeros((h, w, 4), dtype=np.float32)
        if 'NDVI' in index_name:
            # Red-Green colormap for NDVI
            img_rgba[:, :, 0] = 1.0 - data
            img_rgba[:, :, 1] = data
            img_rgba[:, :, 2] = 0.0
        elif 'NDWI' in index_name:
            # Blue colormap for water
            img_rgba[:, :, 0] = data * 0.3
            img_rgba[:, :, 1] = data * 0.5
            img_rgba[:, :, 2] = data
        else:
            # Default green colormap
            img_rgba[:, :, 1] = data
            img_rgba[:, :, 2] = data * 0.3
        
        img_rgba[:, :, 3] = 1.0
        
        self.display_image(img_rgba, index_name)
    
    def show_composite(self, comp_type):
        """Display composite image"""
        if not self.band_data:
            self.log("No data loaded!")
            return
        
        self.log(f"Showing {comp_type} composite")
        data = self.band_data
        
        try:
            if comp_type == 'RGB' and all(b in data for b in ['B04', 'B03', 'B02']):
                red = data['B04'].values[0]
                green = data['B03'].values[0]
                blue = data['B02'].values[0]
                rgb = np.stack([red, green, blue], axis=-1)
                for i in range(3):
                    band = rgb[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    rgb[:, :, i] = np.clip(band, 0, 1)
                
                # Resize
                h, w = rgb.shape[:2]
                if h > 500 or w > 600:
                    from skimage.transform import resize
                    rgb = resize(rgb, (500, 600), preserve_range=True)
                    h, w = rgb.shape[:2]
                
                img_rgba = np.zeros((h, w, 4), dtype=np.float32)
                img_rgba[:, :, :3] = rgb
                img_rgba[:, :, 3] = 1.0
                
                self.display_image(img_rgba, "True Color RGB")
                
            elif comp_type == 'False' and all(b in data for b in ['B08', 'B04', 'B03']):
                nir = data['B08'].values[0]
                red = data['B04'].values[0]
                green = data['B03'].values[0]
                rgb = np.stack([nir, red, green], axis=-1)
                for i in range(3):
                    band = rgb[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    rgb[:, :, i] = np.clip(band, 0, 1)
                
                h, w = rgb.shape[:2]
                if h > 500 or w > 600:
                    from skimage.transform import resize
                    rgb = resize(rgb, (500, 600), preserve_range=True)
                    h, w = rgb.shape[:2]
                
                img_rgba = np.zeros((h, w, 4), dtype=np.float32)
                img_rgba[:, :, :3] = rgb
                img_rgba[:, :, 3] = 1.0
                
                self.display_image(img_rgba, "False Color (NIR)")
                
        except Exception as e:
            self.log(f"Error showing composite: {str(e)}")
    
    def display_image(self, img_data, title):
        """Display image in GUI"""
        try:
            # Store in history
            self.image_history.append((img_data.copy(), title))
            self.history_index = len(self.image_history) - 1
            
            # Update texture
            dpg.set_value("image_texture", img_data.flatten())
            h, w = img_data.shape[:2]
            dpg.set_value("image_info", f"{title} | {w}x{h}")
            dpg.set_value("nav_info", f"Image {len(self.image_history)}")
            
            # Statistics
            stats = f"Min: {np.min(img_data):.3f}\nMax: {np.max(img_data):.3f}\nMean: {np.mean(img_data):.3f}"
            dpg.set_value("stats_display", stats)
            
            self.log(f"Displayed: {title}")
            
        except Exception as e:
            self.log(f"Display error: {str(e)}")
    
    def prev_image(self):
        if self.history_index > 0:
            self.history_index -= 1
            img_data, title = self.image_history[self.history_index]
            dpg.set_value("image_texture", img_data.flatten())
            dpg.set_value("image_info", f"{title}")
            self.log(f"Previous: {title}")
    
    def next_image(self):
        if self.history_index < len(self.image_history) - 1:
            self.history_index += 1
            img_data, title = self.image_history[self.history_index]
            dpg.set_value("image_texture", img_data.flatten())
            dpg.set_value("image_info", f"{title}")
            self.log(f"Next: {title}")
    
    def save_image(self):
        if self.image_history:
            img_data, title = self.image_history[self.history_index]
            output_dir = Path('./output/visualizations')
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = output_dir / f"{title.replace(' ', '_')}_{int(time.time())}.png"
            from PIL import Image
            img_pil = Image.fromarray((img_data * 255).astype(np.uint8))
            img_pil.save(filename)
            self.log(f"Saved: {filename}")
    
    def run_complete_analysis(self):
        """Run complete analysis pipeline"""
        self.load_all_data()
        self.log("Running complete analysis...")
        
        # Show all visualizations
        self.show_composite('RGB')
        self.update_progress(0.1, "RGB displayed")
        time.sleep(0.5)
        
        self.show_composite('False')
        self.update_progress(0.2, "False color displayed")
        time.sleep(0.5)
        
        for idx in ['NDVI', 'NDWI', 'EVI', 'SAVI']:
            self.show_vegetation_index(idx)
            time.sleep(0.3)
        
        self.update_progress(1.0, "Complete!")
        self.log("All analysis complete!")

if __name__ == "__main__":
    app = Sentinel2Professional()
