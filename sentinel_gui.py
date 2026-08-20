import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg
import io
import time

sys.path.insert(0, str(Path(__file__).parent))

class SimpleSentinelGUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_loading = False
        self.current_image_data = None
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Viewer', width=1200, height=800)
        
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def create_gui(self):
        with dpg.window(label="Main", tag="main", width=1180, height=780):
            
            dpg.add_text("Sentinel-2 Data Viewer", color=[0, 255, 0, 255])
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            with dpg.group(horizontal=True):
                # Left panel
                with dpg.child_window(width=350, height=700):
                    self.create_controls()
                
                # Right panel - Image
                with dpg.child_window(width=800, height=700):
                    self.create_image_panel()
    
    def create_controls(self):
        dpg.add_text("File", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            width=330
        )
        
        dpg.add_button(label="Load Data", callback=self.load_data, width=330)
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("Visualization", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_button(label="True Color RGB", callback=lambda: self.show_vis("rgb"), width=330)
        dpg.add_button(label="False Color", callback=lambda: self.show_vis("false"), width=330)
        dpg.add_button(label="NDVI", callback=lambda: self.show_vis("ndvi"), width=330)
        dpg.add_button(label="NDWI", callback=lambda: self.show_vis("ndwi"), width=330)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_button(label="Process All", callback=self.process_all, width=330, height=35)
        dpg.add_progress_bar(tag="progress", width=330, default_value=0)
        dpg.add_text("Ready", tag="status")
    
    def create_image_panel(self):
        dpg.add_text("Image Viewer", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("No image loaded", tag="image_info")
        dpg.add_spacer(height=5)
        
        # Create texture
        with dpg.texture_registry():
            # Create a placeholder texture
            placeholder = np.ones((400, 400, 4), dtype=np.float32) * 0.1
            placeholder[100:300, 100:300, :] = [0.2, 0.4, 0.2, 1.0]
            dpg.add_dynamic_texture(400, 400, placeholder.flatten(), tag="image_texture")
        
        dpg.add_image("image_texture", width=780, height=600, tag="image_display")
        
        dpg.add_spacer(height=5)
        dpg.add_text("", tag="stats")
    
    def log(self, message):
        dpg.set_value("status", message)
        print(message)
    
    def update_progress(self, value, message=""):
        dpg.set_value("progress", value)
        if message:
            self.log(message)
    
    def load_data(self):
        self.safe_path = dpg.get_value("file_path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Path not found!")
            return
        
        self.log("Loading data...")
        try:
            from src.core.processor import Sentinel2Processor
            self.processor = Sentinel2Processor(self.safe_path, './output')
            self.processor.load_bands(['B02', 'B03', 'B04', 'B08'])
            self.log("Data loaded successfully!")
            
            # Show RGB
            self.show_vis("rgb")
            
        except Exception as e:
            self.log(f"Error: {str(e)}")
    
    def show_vis(self, vis_type):
        if not self.processor:
            self.log("Please load data first!")
            return
        
        self.log(f"Generating {vis_type}...")
        data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
        
        try:
            fig = None
            
            if vis_type == "rgb" and all(b in data_source for b in ['B04', 'B03', 'B02']):
                # True Color RGB
                red = data_source['B04'].values[0].copy()
                green = data_source['B03'].values[0].copy()
                blue = data_source['B02'].values[0].copy()
                
                # Normalize
                for band in [red, green, blue]:
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    band = np.clip(band, 0, 1)
                
                rgb = np.stack([red, green, blue], axis=-1)
                title = "True Color RGB"
                
            elif vis_type == "false" and all(b in data_source for b in ['B08', 'B04', 'B03']):
                # False Color
                nir = data_source['B08'].values[0].copy()
                red = data_source['B04'].values[0].copy()
                green = data_source['B03'].values[0].copy()
                
                for band in [nir, red, green]:
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    band = np.clip(band, 0, 1)
                
                rgb = np.stack([nir, red, green], axis=-1)
                title = "False Color"
                
            elif vis_type == "ndvi" and all(b in data_source for b in ['B04', 'B08']):
                # NDVI
                nir = data_source['B08'].values[0].astype(float)
                red = data_source['B04'].values[0].astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                
                fig = plt.figure(figsize=(8, 6))
                plt.imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
                plt.colorbar(label='NDVI')
                plt.title('NDVI - Vegetation Health')
                plt.axis('off')
                plt.tight_layout()
                title = "NDVI"
                
            elif vis_type == "ndwi" and all(b in data_source for b in ['B03', 'B08']):
                # NDWI
                green = data_source['B03'].values[0].astype(float)
                nir = data_source['B08'].values[0].astype(float)
                ndwi = (green - nir) / (green + nir + 1e-10)
                
                fig = plt.figure(figsize=(8, 6))
                plt.imshow(ndwi, cmap='Blues', vmin=-1, vmax=1)
                plt.colorbar(label='NDWI')
                plt.title('NDWI - Water Detection')
                plt.axis('off')
                plt.tight_layout()
                title = "NDWI"
            
            # Display the image
            if fig:
                self.display_matplotlib_figure(fig, title)
            elif 'rgb' in locals():
                self.display_rgb_image(rgb, title)
            else:
                self.log(f"Visualization {vis_type} not available")
                
        except Exception as e:
            self.log(f"Error: {str(e)}")
            import traceback
            self.log(traceback.format_exc())
    
    def display_rgb_image(self, rgb, title):
        """Display RGB image directly"""
        try:
            # Resize for display if too large
            if rgb.shape[0] > 600 or rgb.shape[1] > 800:
                from skimage.transform import resize
                rgb = resize(rgb, (600, 800), preserve_range=True)
            
            # Convert to RGBA
            h, w = rgb.shape[:2]
            img_rgba = np.zeros((h, w, 4))
            img_rgba[:, :, :3] = rgb
            img_rgba[:, :, 3] = 1.0
            
            # Store
            self.current_image_data = img_rgba
            
            # Update texture
            dpg.set_value("image_texture", img_rgba.flatten())
            dpg.set_value("image_info", f"{title} | {w}x{h}")
            
            # Stats
            stats = f"Min: {np.min(rgb):.3f} | Max: {np.max(rgb):.3f} | Mean: {np.mean(rgb):.3f}"
            dpg.set_value("stats", stats)
            
            self.log(f"Displayed: {title}")
            
        except Exception as e:
            self.log(f"Display error: {str(e)}")
    
    def display_matplotlib_figure(self, fig, title):
        """Display matplotlib figure"""
        try:
            canvas = FigureCanvasAgg(fig)
            buf = io.BytesIO()
            canvas.print_rgba(buf)
            buf.seek(0)
            
            img_data = np.frombuffer(buf.getvalue(), dtype=np.uint8)
            img_data = img_data.reshape((int(fig.bbox.height), int(fig.bbox.width), 4))
            img_data = img_data.astype(np.float32) / 255.0
            
            # Store
            self.current_image_data = img_data
            
            # Update texture
            dpg.set_value("image_texture", img_data.flatten())
            h, w = img_data.shape[:2]
            dpg.set_value("image_info", f"{title} | {w}x{h}")
            
            # Stats
            stats = f"Min: {np.min(img_data):.3f} | Max: {np.max(img_data):.3f} | Mean: {np.mean(img_data):.3f}"
            dpg.set_value("stats", stats)
            
            plt.close(fig)
            self.log(f"Displayed: {title}")
            
        except Exception as e:
            self.log(f"Display error: {str(e)}")
    
    def process_all(self):
        self.safe_path = dpg.get_value("file_path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Invalid path!")
            return
        
        if self.is_loading:
            return
        
        self.is_loading = True
        dpg.configure_item("process", label="PROCESSING...", enabled=False)
        
        def process_thread():
            try:
                self.update_progress(0.1, "Loading data...")
                from src.core.processor import Sentinel2Processor
                self.processor = Sentinel2Processor(self.safe_path, './output')
                self.processor.load_bands(['B02', 'B03', 'B04', 'B08'])
                self.update_progress(0.3, "Data loaded")
                
                self.update_progress(0.4, "Generating visualizations...")
                vis_types = ["rgb", "false", "ndvi", "ndwi"]
                titles = ["True Color RGB", "False Color", "NDVI", "NDWI"]
                
                for i, (vis, title) in enumerate(zip(vis_types, titles)):
                    self.show_vis(vis)
                    self.update_progress(0.4 + (i + 1) * 0.1, f"{title} done")
                
                self.update_progress(0.9, "Computing indices...")
                indices = self.processor.compute_vegetation_indices()
                self.log(f"Indices: {list(indices.keys())}")
                
                self.update_progress(1.0, "COMPLETE!")
                self.log("All done! Check the output directory.")
                
            except Exception as e:
                self.log(f"ERROR: {str(e)}")
            
            finally:
                self.is_loading = False
                dpg.configure_item("process", label="Process All", enabled=True)
                dpg.set_value("status", "Ready")
        
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = SimpleSentinelGUI()
