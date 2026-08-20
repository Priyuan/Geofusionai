import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
import io
import base64

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2GUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        self.current_images = {}
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Data Processor - Geospatial Visualization', width=1400, height=900)
        
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def create_gui(self):
        with dpg.window(label="Sentinel-2 Data Processor", tag="main", width=1380, height=880):
            
            # Title
            dpg.add_text("🛰️ Sentinel-2 Data Processor - Geospatial Analysis", color=[76, 175, 80, 255], tag="title")
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            # Main layout with 3 columns
            with dpg.group(horizontal=True):
                # LEFT PANEL - Controls (350px)
                with dpg.child_window(width=350, height=820, tag="left_panel"):
                    self.create_controls()
                
                # MIDDLE PANEL - Image Display (600px)
                with dpg.child_window(width=600, height=820, tag="image_panel"):
                    self.create_image_display()
                
                # RIGHT PANEL - Output Console (400px)
                with dpg.child_window(width=400, height=820, tag="output_panel"):
                    self.create_output()
    
    def create_controls(self):
        # File selection
        dpg.add_text("📁 File Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            hint="Type or paste SAFE directory path...",
            width=330
        )
        
        dpg.add_text("📝 Type path above", color=[150, 150, 150, 255])
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Band selection
        dpg.add_text("🎨 Band Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        
        with dpg.group(horizontal=True):
            with dpg.group():
                for band in bands[:7]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
            with dpg.group():
                for band in bands[7:]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
        
        with dpg.group(horizontal=True):
            dpg.add_button(label="Select All", callback=lambda: self.select_all(True), width=160)
            dpg.add_button(label="Deselect All", callback=lambda: self.select_all(False), width=160)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Visualization options
        dpg.add_text("🖼️ Visualization Options", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_combo(
            tag="vis_type",
            items=["True Color RGB", "False Color (NIR)", "NDVI", "NDWI", "EVI", "All"],
            default_value="True Color RGB",
            width=330
        )
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Analysis options
        dpg.add_text("🔬 Analysis Options", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_combo(
            tag="analysis_type",
            items=["Vegetation Indices", "Quality Assessment", "Spectral Analysis", "All"],
            default_value="Vegetation Indices",
            width=330
        )
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Process button
        dpg.add_button(
            tag="process_btn",
            label="▶ PROCESS DATA & VISUALIZE",
            callback=self.process_data,
            width=330,
            height=40
        )
        
        dpg.add_spacer(height=10)
        
        # Progress
        dpg.add_progress_bar(tag="progress_bar", width=330, default_value=0)
        dpg.add_text("Ready", tag="status_text", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Export options
        dpg.add_text("💾 Export Options", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_checkbox(label="Export Results", tag="export_check", default_value=True)
        dpg.add_combo(tag="export_format", items=["GeoTIFF", "NetCDF", "NumPy"], default_value="GeoTIFF", width=330)
        dpg.add_checkbox(label="Save Visualizations", tag="save_vis", default_value=True)
    
    def create_image_display(self):
        dpg.add_text("🖼️ Geospatial Image Viewer", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        # Image display area
        dpg.add_text("No image loaded", tag="image_info", color=[150, 150, 150, 255])
        
        # Create a dynamic texture for image display
        with dpg.texture_registry():
            dpg.add_dynamic_texture(800, 600, [0.2, 0.2, 0.2, 1.0], tag="image_texture")
        
        # Image display
        dpg.add_image("image_texture", width=580, height=550, tag="image_display")
        
        # Image controls
        dpg.add_spacer(height=5)
        with dpg.group(horizontal=True):
            dpg.add_button(label="↺ Reset View", callback=self.reset_view, width=140)
            dpg.add_button(label="📊 Show Statistics", callback=self.show_stats, width=140)
            dpg.add_button(label="💾 Save Image", callback=self.save_image, width=140)
        
        dpg.add_text("", tag="stats_text", color=[200, 200, 200, 255])
    
    def create_output(self):
        dpg.add_text("📋 Console Output", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        default_text = """SENTINEL-2 DATA PROCESSOR
==================================================

✅ Instructions:
1. Type your SAFE directory path
2. Select bands to process
3. Choose visualization type
4. Click 'Process Data & Visualize'

📊 Visualization Types:
- True Color RGB: Natural colors
- False Color (NIR): Vegetation analysis
- NDVI: Vegetation health
- NDWI: Water detection
- EVI: Enhanced vegetation

Results will appear here and in the image viewer.
"""
        
        dpg.add_input_text(
            tag="output_text",
            default_value=default_text,
            multiline=True,
            readonly=True,
            width=380,
            height=730
        )
    
    def select_all(self, select):
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        for band in bands:
            dpg.set_value(f"band_{band}", select)
    
    def log(self, message):
        current = dpg.get_value("output_text")
        dpg.set_value("output_text", current + "\n" + message)
        dpg.set_value("status_text", message)
    
    def update_progress(self, value, message=""):
        dpg.set_value("progress_bar", value)
        if message:
            self.log(message)
    
    def display_image(self, image_array, title, cmap=None):
        """Display image in the GUI using dynamic texture"""
        try:
            if image_array is None or len(image_array) == 0:
                self.log("⚠️ No image data to display")
                return
            
            # Normalize image for display
            if len(image_array.shape) == 2:
                # Grayscale or single band
                img = image_array.copy()
                img = (img - np.nanmin(img)) / (np.nanmax(img) - np.nanmin(img) + 1e-10)
                img = np.clip(img, 0, 1)
                
                # Apply colormap if specified
                if cmap:
                    import matplotlib.cm as cm
                    cmap_func = cm.get_cmap(cmap)
                    img = cmap_func(img)[:, :, :3]  # RGB
                else:
                    img = np.stack([img, img, img], axis=-1)
            
            elif len(image_array.shape) == 3 and image_array.shape[2] >= 3:
                # RGB image
                img = image_array.copy()
                for i in range(3):
                    band = img[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    img[:, :, i] = np.clip(band, 0, 1)
            
            else:
                self.log(f"⚠️ Unsupported image shape: {image_array.shape}")
                return
            
            # Resize for display if needed
            if img.shape[0] > 600 or img.shape[1] > 800:
                from skimage.transform import resize
                img = resize(img, (600, 800), preserve_range=True)
            
            # Store for later use
            self.current_images[title] = img
            
            # Update texture (convert to 0-255 and make 4-channel RGBA)
            img_display = (img * 255).astype(np.uint8)
            if img_display.shape[2] == 3:
                # Add alpha channel
                img_display = np.dstack([img_display, np.ones(img_display.shape[:2], dtype=np.uint8) * 255])
            
            # Reshape for texture (flatten)
            img_flat = img_display.flatten() / 255.0
            
            # Update texture
            dpg.set_value("image_texture", img_flat)
            dpg.set_value("image_info", f"📸 {title} | Size: {img.shape[1]}x{img.shape[0]} pixels")
            
            self.log(f"✅ Displayed: {title}")
            
        except Exception as e:
            self.log(f"❌ Error displaying image: {str(e)}")
    
    def reset_view(self):
        """Reset image view"""
        if self.current_images:
            last_title = list(self.current_images.keys())[-1]
            self.display_image(self.current_images[last_title], last_title)
    
    def show_stats(self):
        """Show image statistics"""
        if self.current_images:
            last_title = list(self.current_images.keys())[-1]
            img = self.current_images[last_title]
            stats = f"📊 Statistics for {last_title}:\n"
            stats += f"  Shape: {img.shape}\n"
            stats += f"  Min: {np.nanmin(img):.4f}\n"
            stats += f"  Max: {np.nanmax(img):.4f}\n"
            stats += f"  Mean: {np.nanmean(img):.4f}\n"
            stats += f"  Std: {np.nanstd(img):.4f}"
            dpg.set_value("stats_text", stats)
            self.log(stats)
    
    def save_image(self):
        """Save current image to file"""
        if self.current_images:
            last_title = list(self.current_images.keys())[-1]
            img = self.current_images[last_title]
            
            # Save to output directory
            output_dir = Path('./output/visualizations')
            output_dir.mkdir(parents=True, exist_ok=True)
            
            filename = output_dir / f"{last_title.replace(' ', '_')}.png"
            
            import matplotlib.pyplot as plt
            plt.figure(figsize=(10, 8))
            if len(img.shape) == 3 and img.shape[2] == 3:
                plt.imshow(img)
            else:
                plt.imshow(img, cmap='viridis')
            plt.title(last_title)
            plt.axis('off')
            plt.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close()
            
            self.log(f"✅ Image saved: {filename}")
    
    def process_data(self):
        # Get path from text field
        self.safe_path = dpg.get_value("file_path")
        
        if not self.safe_path:
            self.log("❌ ERROR: Please type a SAFE directory path!")
            return
        
        if not os.path.exists(self.safe_path):
            self.log(f"❌ ERROR: Directory not found: {self.safe_path}")
            return
        
        if self.is_processing:
            return
        
        self.is_processing = True
        dpg.configure_item("process_btn", label="⏳ PROCESSING...", enabled=False)
        self.log("\n" + "="*50)
        self.log("▶ Starting processing...")
        self.log(f"📁 Path: {self.safe_path}")
        
        def process_thread():
            try:
                # Get selected bands
                selected_bands = []
                bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
                for band in bands:
                    if dpg.get_value(f"band_{band}"):
                        selected_bands.append(band)
                
                if not selected_bands:
                    self.log("❌ ERROR: No bands selected!")
                    return
                
                self.log(f"📊 Selected bands: {selected_bands}")
                
                # Get analysis type
                analysis_type = dpg.get_value("analysis_type")
                vis_type = dpg.get_value("vis_type")
                self.log(f"🔬 Analysis: {analysis_type}")
                self.log(f"🖼️ Visualization: {vis_type}")
                
                # Initialize processor
                self.update_progress(0.1, "⏳ Initializing processor...")
                from src.core.processor import Sentinel2Processor
                self.processor = Sentinel2Processor(self.safe_path, './output')
                
                # Load bands
                self.update_progress(0.2, "⏳ Loading bands...")
                self.processor.load_bands(selected_bands)
                self.update_progress(0.3, "✅ Bands loaded successfully!")
                
                # Create visualizations based on type
                self.update_progress(0.4, "⏳ Creating visualizations...")
                
                # Get data
                data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
                
                # Display RGB
                if vis_type in ["True Color RGB", "All"]:
                    if all(b in data_source for b in ['B04', 'B03', 'B02']):
                        rgb = np.stack([
                            data_source['B04'].values[0],
                            data_source['B03'].values[0],
                            data_source['B02'].values[0]
                        ], axis=-1)
                        self.display_image(rgb, "True Color RGB")
                
                # Display False Color
                if vis_type in ["False Color (NIR)", "All"]:
                    if all(b in data_source for b in ['B08', 'B04', 'B03']):
                        false_color = np.stack([
                            data_source['B08'].values[0],
                            data_source['B04'].values[0],
                            data_source['B03'].values[0]
                        ], axis=-1)
                        self.display_image(false_color, "False Color (NIR)")
                
                # Display NDVI
                if vis_type in ["NDVI", "All"]:
                    if all(b in data_source for b in ['B04', 'B08']):
                        nir = data_source['B08'].values[0].astype(float)
                        red = data_source['B04'].values[0].astype(float)
                        ndvi = (nir - red) / (nir + red + 1e-10)
                        self.display_image(ndvi, "NDVI - Vegetation Health", cmap='RdYlGn')
                
                # Display NDWI
                if vis_type in ["NDWI", "All"]:
                    if all(b in data_source for b in ['B03', 'B08']):
                        green = data_source['B03'].values[0].astype(float)
                        nir = data_source['B08'].values[0].astype(float)
                        ndwi = (green - nir) / (green + nir + 1e-10)
                        self.display_image(ndwi, "NDWI - Water Detection", cmap='Blues')
                
                # Display EVI
                if vis_type in ["EVI", "All"]:
                    if all(b in data_source for b in ['B04', 'B08', 'B02']):
                        nir = data_source['B08'].values[0].astype(float)
                        red = data_source['B04'].values[0].astype(float)
                        blue = data_source['B02'].values[0].astype(float)
                        evi = 2.5 * ((nir - red) / (nir + 6*red - 7.5*blue + 1))
                        self.display_image(evi, "EVI - Enhanced Vegetation", cmap='YlGn')
                
                self.update_progress(0.5, "✅ Visualizations created!")
                
                # Run analysis
                results = {}
                
                if analysis_type in ['Vegetation Indices', 'All']:
                    self.update_progress(0.6, "⏳ Computing vegetation indices...")
                    results['vegetation'] = self.processor.compute_vegetation_indices()
                    self.log(f"✅ Computed: {list(results['vegetation'].keys())}")
                    
                    # Show statistics
                    for idx_name, idx_data in results['vegetation'].items():
                        if hasattr(idx_data, 'values'):
                            values = idx_data.values.flatten()
                            values = values[~np.isnan(values)]
                            if len(values) > 0:
                                self.log(f"\n📊 {idx_name}:")
                                self.log(f"   Mean: {np.mean(values):.4f}")
                                self.log(f"   Std:  {np.std(values):.4f}")
                                self.log(f"   Min:  {np.min(values):.4f}")
                                self.log(f"   Max:  {np.max(values):.4f}")
                
                if analysis_type in ['Quality Assessment', 'All']:
                    self.update_progress(0.7, "⏳ Performing quality assessment...")
                    from src.core.quality_analysis import QualityAnalyzer
                    qa = QualityAnalyzer(self.processor)
                    results['quality'] = qa.assess_radiometric_quality()
                    self.log("✅ Quality assessment complete")
                
                if analysis_type in ['Spectral Analysis', 'All']:
                    self.update_progress(0.8, "⏳ Performing spectral analysis...")
                    from src.core.spectral_analysis import SpectralAnalyzer
                    sa = SpectralAnalyzer(self.processor)
                    results['spectral'] = sa.extract_spectral_signatures()
                    self.log("✅ Spectral analysis complete")
                
                # Export
                if dpg.get_value("export_check"):
                    self.update_progress(0.9, "⏳ Exporting results...")
                    format_map = {'GeoTIFF': 'tiff', 'NetCDF': 'netcdf', 'NumPy': 'npy'}
                    export_format = format_map[dpg.get_value("export_format")]
                    
                    for band_name, band_data in self.processor.band_data.items():
                        self.processor.export_data(band_data, f'band_{band_name}', export_format)
                    
                    self.log(f"✅ Exported to {export_format} format")
                
                # Generate report
                self.update_progress(0.95, "⏳ Generating report...")
                self.processor.generate_report()
                
                # Complete
                self.update_progress(1.0, "✅ PROCESSING COMPLETE!")
                self.log("="*50)
                self.log("✅ Processing complete with geospatial visualizations!")
                self.log("📁 Results saved to ./output directory")
                self.log("🖼️ Visualizations displayed in the image viewer")
                
            except Exception as e:
                self.log(f"\n❌ ERROR: {str(e)}")
                import traceback
                self.log(traceback.format_exc())
            
            finally:
                self.is_processing = False
                dpg.configure_item("process_btn", label="▶ PROCESS DATA & VISUALIZE", enabled=True)
        
        # Run in thread
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = Sentinel2GUI()
