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

sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2GUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        self.image_history = []
        self.history_index = -1
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Interactive GUI', width=1400, height=900)
        
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def create_gui(self):
        with dpg.window(label="Sentinel-2 Processor", tag="main", width=1380, height=880):
            
            dpg.add_text("Sentinel-2 Interactive Data Processor", color=[76, 175, 80, 255])
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            with dpg.group(horizontal=True):
                # Left Panel - Controls
                with dpg.child_window(width=380, height=830):
                    self.create_controls()
                
                # Right Panel - Image and Output
                with dpg.child_window(width=980, height=830):
                    with dpg.group(horizontal=True):
                        # Image display
                        with dpg.child_window(width=680, height=810):
                            self.create_image_display()
                        
                        # Console
                        with dpg.child_window(width=280, height=810):
                            self.create_console()
    
    def create_controls(self):
        dpg.add_text("FILE", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            width=360
        )
        
        dpg.add_button(label="Load Data", callback=self.load_data, width=360)
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("BANDS", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        bands = ['B02', 'B03', 'B04', 'B08']
        for band in bands:
            dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
        
        dpg.add_button(label="Select All", callback=lambda: self.select_all(True), width=170)
        dpg.add_button(label="Deselect All", callback=lambda: self.select_all(False), width=170)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_text("VISUALIZATION", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        vis_types = ["True Color RGB", "False Color (NIR)", "NDVI", "NDWI"]
        for vis in vis_types:
            dpg.add_button(label=vis, callback=lambda s, a, u: self.show_visualization(u), user_data=vis, width=360)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_button(label="PROCESS & VISUALIZE", callback=self.process_data, width=360, height=40)
        dpg.add_progress_bar(tag="progress_bar", width=360, default_value=0)
        dpg.add_text("Ready", tag="status_text")
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        dpg.add_checkbox(label="Save Images", tag="save_images", default_value=True)
        dpg.add_button(label="Save Current Image", callback=self.save_current, width=360)
    
    def create_image_display(self):
        dpg.add_text("IMAGE VIEWER", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("", tag="image_info", color=[150, 150, 150, 255])
        dpg.add_spacer(height=5)
        
        with dpg.texture_registry():
            dpg.add_dynamic_texture(600, 500, [0.1, 0.1, 0.12, 1.0], tag="image_texture")
        
        dpg.add_image("image_texture", width=650, height=550, tag="image_display")
        
        with dpg.group(horizontal=True):
            dpg.add_button(label="Previous", callback=self.prev_image, width=100)
            dpg.add_text("", tag="nav_info")
            dpg.add_button(label="Next", callback=self.next_image, width=100)
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        dpg.add_text("STATISTICS", color=[100, 200, 255, 255])
        dpg.add_text("", tag="stats_display")
    
    def create_console(self):
        dpg.add_text("CONSOLE", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="output_text",
            default_value="Ready for processing...\n\nInstructions:\n1. Enter SAFE path\n2. Click Load Data\n3. Click Process & Visualize",
            multiline=True,
            readonly=True,
            width=260,
            height=740
        )
    
    def select_all(self, select):
        for band in ['B02', 'B03', 'B04', 'B08']:
            dpg.set_value(f"band_{band}", select)
    
    def log(self, message):
        current = dpg.get_value("output_text")
        dpg.set_value("output_text", current + "\n" + message)
        dpg.set_value("status_text", message)
    
    def update_progress(self, value, message=""):
        dpg.set_value("progress_bar", value)
        if message:
            self.log(message)
    
    def load_data(self):
        self.safe_path = dpg.get_value("file_path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Directory not found")
            return
        
        self.log("Loading data...")
        try:
            from src.core.processor import Sentinel2Processor
            self.processor = Sentinel2Processor(self.safe_path, './output')
            self.processor.load_bands(['B02', 'B03', 'B04', 'B08'])
            self.log("Data loaded successfully!")
            self.show_visualization("True Color RGB")
        except Exception as e:
            self.log(f"Error: {str(e)}")
    
    def show_visualization(self, vis_type):
        if not self.processor:
            self.log("Please load data first!")
            return
        
        self.log(f"Generating: {vis_type}")
        data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
        
        try:
            fig = None
            
            if vis_type == "True Color RGB" and all(b in data_source for b in ['B04', 'B03', 'B02']):
                red = data_source['B04'].values[0]
                green = data_source['B03'].values[0]
                blue = data_source['B02'].values[0]
                rgb = np.stack([red, green, blue], axis=-1)
                for i in range(3):
                    band = rgb[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    rgb[:, :, i] = np.clip(band, 0, 1)
                
                fig = plt.figure(figsize=(8, 7))
                plt.imshow(rgb)
                plt.title('True Color RGB', fontsize=14, fontweight='bold')
                plt.axis('off')
                plt.tight_layout()
            
            elif vis_type == "False Color (NIR)" and all(b in data_source for b in ['B08', 'B04', 'B03']):
                nir = data_source['B08'].values[0]
                red = data_source['B04'].values[0]
                green = data_source['B03'].values[0]
                rgb = np.stack([nir, red, green], axis=-1)
                for i in range(3):
                    band = rgb[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    rgb[:, :, i] = np.clip(band, 0, 1)
                
                fig = plt.figure(figsize=(8, 7))
                plt.imshow(rgb)
                plt.title('False Color (NIR, Red, Green)', fontsize=14, fontweight='bold')
                plt.axis('off')
                plt.tight_layout()
            
            elif vis_type == "NDVI" and all(b in data_source for b in ['B04', 'B08']):
                nir = data_source['B08'].values[0].astype(float)
                red = data_source['B04'].values[0].astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                
                fig = plt.figure(figsize=(8, 7))
                im = plt.imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
                plt.colorbar(im, label='NDVI', shrink=0.7)
                plt.title('NDVI - Vegetation Health', fontsize=14, fontweight='bold')
                plt.axis('off')
                plt.tight_layout()
            
            elif vis_type == "NDWI" and all(b in data_source for b in ['B03', 'B08']):
                green = data_source['B03'].values[0].astype(float)
                nir = data_source['B08'].values[0].astype(float)
                ndwi = (green - nir) / (green + nir + 1e-10)
                
                fig = plt.figure(figsize=(8, 7))
                im = plt.imshow(ndwi, cmap='Blues', vmin=-1, vmax=1)
                plt.colorbar(im, label='NDWI', shrink=0.7)
                plt.title('NDWI - Water Detection', fontsize=14, fontweight='bold')
                plt.axis('off')
                plt.tight_layout()
            
            if fig:
                self.display_figure(fig, vis_type)
                self.log(f"Displayed: {vis_type}")
            else:
                self.log(f"Warning: {vis_type} not available")
                
        except Exception as e:
            self.log(f"Error: {str(e)}")
    
    def display_figure(self, fig, title):
        try:
            canvas = FigureCanvasAgg(fig)
            buf = io.BytesIO()
            canvas.print_rgba(buf)
            buf.seek(0)
            
            img_data = np.frombuffer(buf.getvalue(), dtype=np.uint8)
            img_data = img_data.reshape((int(fig.bbox.height), int(fig.bbox.width), 4))
            
            self.image_history.append((img_data, title))
            self.history_index = len(self.image_history) - 1
            
            img_flat = img_data.flatten() / 255.0
            dpg.set_value("image_texture", img_flat)
            dpg.set_value("image_info", f"Showing: {title} | {img_data.shape[1]}x{img_data.shape[0]}")
            dpg.set_value("nav_info", f"Image {len(self.image_history)}")
            
            # Show stats
            stats = f"Min: {np.min(img_data):.1f}\nMax: {np.max(img_data):.1f}\nMean: {np.mean(img_data):.1f}"
            dpg.set_value("stats_display", stats)
            
            # Save if enabled
            if dpg.get_value("save_images"):
                output_dir = Path('./output/visualizations')
                output_dir.mkdir(parents=True, exist_ok=True)
                filename = output_dir / f"{title.replace(' ', '_')}_{int(time.time())}.png"
                fig.savefig(filename, dpi=150, bbox_inches='tight')
                self.log(f"Saved: {filename.name}")
            
            plt.close(fig)
            
        except Exception as e:
            self.log(f"Display error: {str(e)}")
    
    def prev_image(self):
        if self.history_index > 0:
            self.history_index -= 1
            img_data, title = self.image_history[self.history_index]
            img_flat = img_data.flatten() / 255.0
            dpg.set_value("image_texture", img_flat)
            dpg.set_value("image_info", f"Showing: {title}")
            self.log(f"Previous: {title}")
    
    def next_image(self):
        if self.history_index < len(self.image_history) - 1:
            self.history_index += 1
            img_data, title = self.image_history[self.history_index]
            img_flat = img_data.flatten() / 255.0
            dpg.set_value("image_texture", img_flat)
            dpg.set_value("image_info", f"Showing: {title}")
            self.log(f"Next: {title}")
    
    def save_current(self):
        if self.image_history:
            img_data, title = self.image_history[self.history_index]
            output_dir = Path('./output/visualizations')
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = output_dir / f"{title.replace(' ', '_')}_{int(time.time())}.png"
            from PIL import Image
            img_pil = Image.fromarray(img_data.astype(np.uint8))
            img_pil.save(filename)
            self.log(f"Saved: {filename}")
    
    def process_data(self):
        self.safe_path = dpg.get_value("file_path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Invalid path")
            return
        
        if self.is_processing:
            return
        
        self.is_processing = True
        dpg.configure_item("process_btn", label="PROCESSING...", enabled=False)
        self.log("\n" + "="*50)
        self.log("Starting processing...")
        
        def process_thread():
            try:
                selected_bands = []
                for band in ['B02', 'B03', 'B04', 'B08']:
                    if dpg.get_value(f"band_{band}"):
                        selected_bands.append(band)
                
                self.update_progress(0.1, "Initializing...")
                from src.core.processor import Sentinel2Processor
                self.processor = Sentinel2Processor(self.safe_path, './output')
                
                self.update_progress(0.2, "Loading bands...")
                self.processor.load_bands(selected_bands)
                self.update_progress(0.3, "Bands loaded")
                
                self.update_progress(0.4, "Generating visualizations...")
                vis_types = ["True Color RGB", "False Color (NIR)", "NDVI", "NDWI"]
                for i, vis in enumerate(vis_types):
                    self.show_visualization(vis)
                    self.update_progress(0.4 + (i + 1) * 0.1, f"{vis} done")
                
                self.update_progress(0.9, "Computing indices...")
                indices = self.processor.compute_vegetation_indices()
                self.log(f"Indices: {list(indices.keys())}")
                
                self.update_progress(1.0, "COMPLETE!")
                self.log("="*50)
                self.log("Processing complete!")
                
            except Exception as e:
                self.log(f"ERROR: {str(e)}")
            
            finally:
                self.is_processing = False
                dpg.configure_item("process_btn", label="PROCESS & VISUALIZE", enabled=True)
                dpg.set_value("status_text", "Ready")
        
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = Sentinel2GUI()
