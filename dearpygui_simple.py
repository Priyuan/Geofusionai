import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2GUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Data Processor', width=1200, height=800)
        
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def create_gui(self):
        with dpg.window(label="Sentinel-2 Data Processor", tag="main", width=1180, height=760):
            
            # Title
            dpg.add_text("🛰️ Sentinel-2 Data Processor", color=[76, 175, 80, 255])
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            # Left and right panels
            with dpg.group(horizontal=True):
                # LEFT PANEL - Controls
                with dpg.child_window(width=350, height=680):
                    self.create_controls()
                
                # RIGHT PANEL - Output
                with dpg.child_window(width=800, height=680):
                    self.create_output()
    
    def create_controls(self):
        # File selection
        dpg.add_text("File Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        # Path input (manual entry)
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            hint="Type or paste SAFE directory path...",
            width=330
        )
        
        dpg.add_text("📝 Type the path manually above", color=[150, 150, 150, 255])
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Band selection
        dpg.add_text("Band Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        
        # Create two columns for bands
        with dpg.group(horizontal=True):
            with dpg.group():
                for band in bands[:7]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
            with dpg.group():
                for band in bands[7:]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
        
        # Select All / Deselect All buttons
        with dpg.group(horizontal=True):
            dpg.add_button(label="Select All", callback=lambda: self.select_all(True), width=160)
            dpg.add_button(label="Deselect All", callback=lambda: self.select_all(False), width=160)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Analysis options
        dpg.add_text("Analysis Options", color=[100, 200, 255, 255])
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
            label="▶ PROCESS DATA",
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
        dpg.add_text("Export Options", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_checkbox(label="Export Results", tag="export_check", default_value=True)
        dpg.add_combo(tag="export_format", items=["GeoTIFF", "NetCDF", "NumPy"], default_value="GeoTIFF", width=330)
    
    def create_output(self):
        dpg.add_text("Console Output", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        default_text = """SENTINEL-2 DATA PROCESSOR
==================================================

✅ Instructions:
1. Type your SAFE directory path in the field above
2. Select bands to process (default: all bands)
3. Choose analysis type
4. Click 'Process Data'

📁 Default path:
C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE

Results will appear here after processing.
"""
        
        dpg.add_input_text(
            tag="output_text",
            default_value=default_text,
            multiline=True,
            readonly=True,
            width=780,
            height=600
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
                self.log(f"🔬 Analysis: {analysis_type}")
                
                # Initialize processor
                self.update_progress(0.1, "⏳ Initializing processor...")
                from src.core.processor import Sentinel2Processor
                self.processor = Sentinel2Processor(self.safe_path, './output')
                
                # Load bands
                self.update_progress(0.2, "⏳ Loading bands...")
                self.processor.load_bands(selected_bands)
                self.update_progress(0.4, "✅ Bands loaded successfully!")
                
                results = {}
                
                # Analysis
                if analysis_type in ['Vegetation Indices', 'All']:
                    self.update_progress(0.5, "⏳ Computing vegetation indices...")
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
                    self.update_progress(0.6, "⏳ Performing quality assessment...")
                    from src.core.quality_analysis import QualityAnalyzer
                    qa = QualityAnalyzer(self.processor)
                    results['quality'] = qa.assess_radiometric_quality()
                    self.log("✅ Quality assessment complete")
                
                if analysis_type in ['Spectral Analysis', 'All']:
                    self.update_progress(0.7, "⏳ Performing spectral analysis...")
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
                self.log("✅ Results saved to ./output directory")
                self.log("📁 Check the output folder for your files!")
                
            except Exception as e:
                self.log(f"\n❌ ERROR: {str(e)}")
                import traceback
                self.log(traceback.format_exc())
            
            finally:
                self.is_processing = False
                dpg.configure_item("process_btn", label="▶ PROCESS DATA", enabled=True)
        
        # Run in thread
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = Sentinel2GUI()
