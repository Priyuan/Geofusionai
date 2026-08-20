"""
SENTINEL-2 FAST PROFESSIONAL
Instant loading with subsampling
"""

import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading
import time
from datetime import datetime

sys.path.insert(0, str(Path(__file__).parent))

class FastSentinel2:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_loading = False
        self.image_history = []
        self.history_index = -1
        self.cache = {}
        self.vegetation_indices = {}
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Fast', width=1400, height=850)
        self.set_theme()
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def set_theme(self):
        with dpg.theme() as theme:
            with dpg.theme_component(dpg.mvAll):
                dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (18, 18, 20, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (25, 25, 28, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Button, (46, 204, 113, 255))
                dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (52, 215, 120, 255))
                dpg.add_theme_color(dpg.mvThemeCol_Text, (220, 220, 220, 255))
        dpg.bind_theme(theme)
    
    def create_gui(self):
        with dpg.window(label="##Main", tag="main", no_title_bar=True, width=1380, height=830):
            with dpg.group(horizontal=True):
                dpg.add_text("SENTINEL-2 FAST", color=[46, 204, 113, 255])
                dpg.add_text("| Instant Results", color=[100, 200, 255, 255])
                dpg.add_spacer(width=950)
                dpg.add_button(label="X", callback=lambda: dpg.stop_dearpygui(), width=30)
            
            dpg.add_spacer(height=5)
            dpg.add_separator()
            dpg.add_spacer(height=5)
            
            with dpg.group(horizontal=True):
                with dpg.child_window(width=300, height=780):
                    self.create_controls()
                with dpg.child_window(width=750, height=780):
                    self.create_image_panel()
                with dpg.child_window(width=300, height=780):
                    self.create_results_panel()
    
    def create_controls(self):
        dpg.add_text("DATA", color=[46, 204, 113, 255])
        dpg.add_spacer(height=5)
        dpg.add_input_text(tag="path", default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE", width=280)
        dpg.add_button(label="LOAD & ANALYZE", callback=self.fast_load, width=280, height=30)
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        dpg.add_text("QUICK VIEW", color=[46, 204, 113, 255])
        dpg.add_spacer(height=5)
        
        btns = ['RGB', 'False', 'NDVI', 'NDWI', 'EVI', 'SAVI']
        for btn in btns:
            dpg.add_button(label=btn, callback=lambda s,a,u: self.show_fast(u), user_data=btn.lower(), width=280)
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        dpg.add_text("BANDS", color=[46, 204, 113, 255])
        dpg.add_spacer(height=5)
        for band in ['B02', 'B03', 'B04', 'B08', 'B11', 'B12']:
            dpg.add_button(label=band, callback=lambda s,a,u: self.show_band(u), user_data=band, width=280)
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        
        dpg.add_button(label="ALL RESULTS", callback=self.show_all, width=280)
        dpg.add_progress_bar(tag="progress", width=280, default_value=0)
        dpg.add_text("Ready", tag="status")
    
    def create_image_panel(self):
        dpg.add_text("IMAGE VIEWER", color=[46, 204, 113, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("", tag="image_info", color=[150, 150, 150, 255])
        dpg.add_spacer(height=5)
        
        with dpg.texture_registry():
            placeholder = np.ones((400, 600, 4), dtype=np.float32) * 0.08
            dpg.add_dynamic_texture(600, 400, placeholder.flatten(), tag="image_texture")
        
        dpg.add_image("image_texture", width=730, height=500, tag="image_display")
        
        dpg.add_spacer(height=5)
        with dpg.group(horizontal=True):
            dpg.add_button(label="Prev", callback=self.prev_image, width=60)
            dpg.add_text("", tag="nav_info")
            dpg.add_button(label="Next", callback=self.next_image, width=60)
            dpg.add_button(label="Save", callback=self.save_image, width=60)
        
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        dpg.add_text("STATISTICS", color=[46, 204, 113, 255])
        dpg.add_text("", tag="stats_display", color=[200, 200, 200, 255])
    
    def create_results_panel(self):
        dpg.add_text("QUALITY", color=[46, 204, 113, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("Sensor:", color=[100, 200, 255, 255])
        dpg.add_text("", tag="sensor_q", color=[200, 200, 200, 255])
        dpg.add_spacer(height=5)
        dpg.add_text("Geometric:", color=[100, 200, 255, 255])
        dpg.add_text("", tag="geo_q", color=[200, 200, 200, 255])
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        dpg.add_text("INDICES", color=[46, 204, 113, 255])
        dpg.add_text("", tag="indices_q", color=[200, 200, 200, 255])
        dpg.add_spacer(height=5)
        dpg.add_separator()
        dpg.add_spacer(height=5)
        dpg.add_text("LOG", color=[46, 204, 113, 255])
        dpg.add_input_text(tag="console", default_value="Ready...", multiline=True, readonly=True, width=280, height=200)
    
    def log(self, msg):
        current = dpg.get_value("console")
        ts = datetime.now().strftime("%H:%M:%S")
        dpg.set_value("console", current + f"\n[{ts}] {msg}")
        dpg.set_value("status", msg)
        print(msg)
    
    def update_progress(self, val, msg=""):
        dpg.set_value("progress", val)
        if msg: self.log(msg)
    
    def fast_load(self):
        self.safe_path = dpg.get_value("path")
        if not os.path.exists(self.safe_path):
            self.log("ERROR: Path not found!")
            return
        
        if self.is_loading: return
        self.is_loading = True
        self.log("Loading data...")
        
        def load_thread():
            try:
                from src.core.processor import Sentinel2Processor
                from src.core.quality_analysis import QualityAnalyzer
                
                self.update_progress(0.1, "Initializing...")
                self.processor = Sentinel2Processor(self.safe_path, './output')
                
                self.update_progress(0.2, "Loading bands...")
                essential = ['B02', 'B03', 'B04', 'B08', 'B11', 'B12']
                self.processor.load_bands(essential)
                
                self.update_progress(0.3, "Subsampling...")
                for band in self.processor.band_data:
                    data = self.processor.band_data[band].values[0]
                    if data.shape[0] > 1000:
                        data = data[::5, ::5]
                    self.cache[band] = data
                
                self.update_progress(0.5, "Computing indices...")
                # NDVI
                if 'B04' in self.cache and 'B08' in self.cache:
                    nir = self.cache['B08'].astype(float)
                    red = self.cache['B04'].astype(float)
                    self.vegetation_indices['NDVI'] = (nir - red) / (nir + red + 1e-10)
                
                # NDWI
                if 'B03' in self.cache and 'B08' in self.cache:
                    green = self.cache['B03'].astype(float)
                    nir = self.cache['B08'].astype(float)
                    self.vegetation_indices['NDWI'] = (green - nir) / (green + nir + 1e-10)
                
                # EVI
                if all(b in self.cache for b in ['B04', 'B08', 'B02']):
                    nir = self.cache['B08'].astype(float)
                    red = self.cache['B04'].astype(float)
                    blue = self.cache['B02'].astype(float)
                    self.vegetation_indices['EVI'] = 2.5 * ((nir - red) / (nir + 6*red - 7.5*blue + 1))
                
                # SAVI
                if 'B04' in self.cache and 'B08' in self.cache:
                    nir = self.cache['B08'].astype(float)
                    red = self.cache['B04'].astype(float)
                    L = 0.5
                    self.vegetation_indices['SAVI'] = ((nir - red) / (nir + red + L)) * (1 + L)
                
                self.update_progress(0.7, "Quality...")
                qa = QualityAnalyzer(self.processor)
                quality = qa.assess_radiometric_quality()
                
                # Show summary
                sensor_text = ""
                geo_text = ""
                for band, metrics in quality.items():
                    if isinstance(metrics, dict):
                        for k, v in metrics.items():
                            if isinstance(v, (int, float)):
                                if 'snr' in k.lower():
                                    sensor_text += f'{band}: {v:.2f}\n'
                dpg.set_value('sensor_q', sensor_text if sensor_text else 'OK')
                dpg.set_value('geo_q', 'Quality assessed')
                
                # Show indices summary
                idx_text = ""
                for name, data in self.vegetation_indices.items():
                    vals = data.flatten()
                    vals = vals[~np.isnan(vals)]
                    if len(vals) > 0:
                        idx_text += f'{name}: {np.mean(vals):.3f}\n'
                dpg.set_value('indices_q', idx_text)
                
                self.show_fast('rgb')
                self.update_progress(1.0, "Complete!")
                self.log("Ready! Click any button for instant view.")
                
            except Exception as e:
                self.log(f"ERROR: {str(e)}")
            finally:
                self.is_loading = False
        
        threading.Thread(target=load_thread, daemon=True).start()
    
    def show_fast(self, vis_type):
        if not self.cache:
            self.log("Load data first!")
            return
        
        try:
            img = None
            title = ""
            
            if vis_type == 'rgb':
                if all(b in self.cache for b in ['B04', 'B03', 'B02']):
                    rgb = np.stack([self.cache['B04'], self.cache['B03'], self.cache['B02']], axis=-1)
                    for i in range(3):
                        band = rgb[:, :, i]
                        band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                        rgb[:, :, i] = np.clip(band, 0, 1)
                    img = rgb
                    title = 'True Color RGB'
            
            elif vis_type == 'false':
                if all(b in self.cache for b in ['B08', 'B04', 'B03']):
                    rgb = np.stack([self.cache['B08'], self.cache['B04'], self.cache['B03']], axis=-1)
                    for i in range(3):
                        band = rgb[:, :, i]
                        band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                        rgb[:, :, i] = np.clip(band, 0, 1)
                    img = rgb
                    title = 'False Color'
            
            elif vis_type in self.vegetation_indices:
                data = self.vegetation_indices[vis_type]
                data = (data - np.nanmin(data)) / (np.nanmax(data) - np.nanmin(data) + 1e-10)
                data = np.clip(data, 0, 1)
                h, w = data.shape
                img = np.zeros((h, w, 3))
                if vis_type == 'NDVI':
                    img[:, :, 0] = 1 - data
                    img[:, :, 1] = data
                elif vis_type == 'NDWI':
                    img[:, :, 2] = data
                else:
                    img[:, :, 1] = data
                title = vis_type
            
            if img is not None:
                # Resize
                h, w = img.shape[:2]
                if h > 400 or w > 600:
                    from skimage.transform import resize
                    img = resize(img, (400, 600), preserve_range=True)
                
                h, w = img.shape[:2]
                img_rgba = np.zeros((h, w, 4), dtype=np.float32)
                if len(img.shape) == 2:
                    img_rgba[:, :, :3] = np.stack([img, img, img], axis=-1)
                else:
                    img_rgba[:, :, :3] = img
                img_rgba[:, :, 3] = 1.0
                
                self.image_history.append((img_rgba.copy(), title))
                self.history_index = len(self.image_history) - 1
                dpg.set_value('image_texture', img_rgba.flatten())
                dpg.set_value('image_info', f'{title} | {w}x{h}')
                dpg.set_value('nav_info', f'Image {len(self.image_history)}')
                
                stats = f'Min: {np.min(img):.3f}\nMax: {np.max(img):.3f}\nMean: {np.mean(img):.3f}'
                dpg.set_value('stats_display', stats)
                self.log(f'Showing: {title}')
                
        except Exception as e:
            self.log(f'Error: {str(e)}')
    
    def show_band(self, band):
        if band not in self.cache:
            self.log(f'Band {band} not loaded')
            return
        
        data = self.cache[band]
        data = (data - np.nanmin(data)) / (np.nanmax(data) - np.nanmin(data) + 1e-10)
        data = np.clip(data, 0, 1)
        
        h, w = data.shape
        if h > 400 or w > 600:
            from skimage.transform import resize
            data = resize(data, (400, 600), preserve_range=True)
            h, w = data.shape
        
        img_rgba = np.zeros((h, w, 4), dtype=np.float32)
        img_rgba[:, :, 0] = data
        img_rgba[:, :, 1] = data
        img_rgba[:, :, 2] = data
        img_rgba[:, :, 3] = 1.0
        
        self.image_history.append((img_rgba.copy(), f'Band {band}'))
        self.history_index = len(self.image_history) - 1
        dpg.set_value('image_texture', img_rgba.flatten())
        dpg.set_value('image_info', f'Band {band} | {w}x{h}')
        self.log(f'Band {band}')
    
    def show_all(self):
        self.log('Showing all...')
        for vis in ['rgb', 'false', 'ndvi', 'ndwi', 'evi']:
            self.show_fast(vis)
            time.sleep(0.1)
    
    def prev_image(self):
        if self.history_index > 0:
            self.history_index -= 1
            img_data, title = self.image_history[self.history_index]
            dpg.set_value('image_texture', img_data.flatten())
            dpg.set_value('image_info', title)
    
    def next_image(self):
        if self.history_index < len(self.image_history) - 1:
            self.history_index += 1
            img_data, title = self.image_history[self.history_index]
            dpg.set_value('image_texture', img_data.flatten())
            dpg.set_value('image_info', title)
    
    def save_image(self):
        if self.image_history:
            img_data, title = self.image_history[self.history_index]
            output_dir = Path('./output/visualizations')
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = output_dir / f'{title.replace(" ", "_")}_{int(time.time())}.png'
            from PIL import Image
            img_pil = Image.fromarray((img_data * 255).astype(np.uint8))
            img_pil.save(filename)
            self.log(f'Saved: {filename}')

if __name__ == '__main__':
    app = FastSentinel2()