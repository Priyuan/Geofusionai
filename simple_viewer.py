import dearpygui.dearpygui as dpg
import numpy as np
import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

class SimpleViewer:
    def __init__(self):
        self.processor = None
        self.image_data = None
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Viewer', width=1000, height=700)
        
        with dpg.window(label='Main', tag='main', width=980, height=680):
            dpg.add_text('Sentinel-2 Data Viewer', color=[0,255,0,255])
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            with dpg.group(horizontal=True):
                # Left panel - controls
                with dpg.child_window(width=300, height=600):
                    dpg.add_text('Controls', color=[100,200,255,255])
                    dpg.add_spacer(height=5)
                    
                    dpg.add_input_text(
                        tag='path',
                        default_value='C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE',
                        width=280
                    )
                    
                    dpg.add_button(label='Load Data', callback=self.load_data, width=280)
                    dpg.add_spacer(height=10)
                    
                    dpg.add_button(label='Show RGB', callback=self.show_rgb, width=280)
                    dpg.add_button(label='Show NDVI', callback=self.show_ndvi, width=280)
                    
                    dpg.add_spacer(height=10)
                    dpg.add_progress_bar(tag='progress', width=280, default_value=0)
                    dpg.add_text('Ready', tag='status')
                
                # Right panel - image
                with dpg.child_window(width=650, height=600):
                    dpg.add_text('Image Viewer', color=[100,200,255,255])
                    dpg.add_spacer(height=5)
                    dpg.add_text('', tag='info')
                    dpg.add_spacer(height=5)
                    
                    # Create texture
                    with dpg.texture_registry():
                        placeholder = np.ones((400, 400, 4), dtype=np.float32) * 0.1
                        placeholder[150:250, 150:250] = [0.2, 0.4, 0.2, 1.0]
                        dpg.add_dynamic_texture(400, 400, placeholder.flatten(), tag='texture')
                    
                    dpg.add_image('texture', width=630, height=500, tag='image')
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        dpg.start_dearpygui()
        dpg.destroy_context()
    
    def log(self, msg):
        dpg.set_value('status', msg)
        print(msg)
    
    def update_progress(self, val, msg=''):
        dpg.set_value('progress', val)
        if msg:
            self.log(msg)
    
    def load_data(self):
        path = dpg.get_value('path')
        if not os.path.exists(path):
            self.log('ERROR: Path not found!')
            return
        
        self.log('Loading data...')
        self.update_progress(0.2, 'Loading bands...')
        
        try:
            from src.core.processor import Sentinel2Processor
            self.processor = Sentinel2Processor(path, './output')
            self.processor.load_bands(['B02', 'B03', 'B04', 'B08'])
            self.update_progress(0.5, 'Data loaded!')
            self.log('Data loaded successfully!')
            self.show_rgb()
        except Exception as e:
            self.log(f'Error: {str(e)}')
    
    def show_rgb(self):
        if not self.processor:
            self.log('Please load data first!')
            return
        
        self.log('Showing RGB...')
        try:
            data = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            if all(b in data for b in ['B04', 'B03', 'B02']):
                red = data['B04'].values[0]
                green = data['B03'].values[0]
                blue = data['B02'].values[0]
                
                # Normalize
                rgb = np.stack([red, green, blue], axis=-1)
                for i in range(3):
                    band = rgb[:, :, i]
                    band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                    rgb[:, :, i] = np.clip(band, 0, 1)
                
                # Resize for display
                h, w = rgb.shape[:2]
                if h > 500 or w > 630:
                    from skimage.transform import resize
                    rgb = resize(rgb, (500, 630), preserve_range=True)
                
                # Convert to RGBA
                h, w = rgb.shape[:2]
                img_rgba = np.zeros((h, w, 4), dtype=np.float32)
                img_rgba[:, :, :3] = rgb
                img_rgba[:, :, 3] = 1.0
                
                dpg.set_value('texture', img_rgba.flatten())
                dpg.set_value('info', f'RGB Image | {w}x{h}')
                self.log('RGB displayed!')
                
        except Exception as e:
            self.log(f'Error: {str(e)}')
    
    def show_ndvi(self):
        if not self.processor:
            self.log('Please load data first!')
            return
        
        self.log('Showing NDVI...')
        try:
            data = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            
            if all(b in data for b in ['B04', 'B08']):
                nir = data['B08'].values[0].astype(float)
                red = data['B04'].values[0].astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                
                # Normalize for display
                ndvi = (ndvi - np.nanmin(ndvi)) / (np.nanmax(ndvi) - np.nanmin(ndvi) + 1e-10)
                ndvi = np.clip(ndvi, 0, 1)
                
                # Resize for display
                h, w = ndvi.shape
                if h > 500 or w > 630:
                    from skimage.transform import resize
                    ndvi = resize(ndvi, (500, 630), preserve_range=True)
                
                # Convert to RGBA
                h, w = ndvi.shape
                img_rgba = np.zeros((h, w, 4), dtype=np.float32)
                img_rgba[:, :, 0] = ndvi
                img_rgba[:, :, 1] = ndvi * 0.5
                img_rgba[:, :, 2] = 1.0 - ndvi
                img_rgba[:, :, 3] = 1.0
                
                dpg.set_value('texture', img_rgba.flatten())
                dpg.set_value('info', f'NDVI Image | {w}x{h}')
                self.log('NDVI displayed!')
                
        except Exception as e:
            self.log(f'Error: {str(e)}')

if __name__ == '__main__':
    app = SimpleViewer()
