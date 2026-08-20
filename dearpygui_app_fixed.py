import dearpygui.dearpygui as dpg
import os
import sys
from pathlib import Path
import numpy as np
import threading
import time
import subprocess

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2DesktopGUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        self.output_text = ""
        
        # Create context
        dpg.create_context()
        
        # Set up viewport
        dpg.create_viewport(
            title='Sentinel-2 Data Processor',
            width=1200, 
            height=800,
            resizable=True,
            decorated=True
        )
        
        # Create GUI
        self.create_gui()
        
        # Setup render
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        # Run
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
            
        dpg.destroy_context()
    
    def browse_safe(self):
        """Browse for SAFE directory using Windows native dialog"""
        try:
            # Method 1: Using ctypes (Windows API)
            import ctypes
            from ctypes import wintypes
            
            # Define the BROWSEINFO structure
            class BROWSEINFO(ctypes.Structure):
                _fields_ = [
                    ("hwndOwner", wintypes.HWND),
                    ("pidlRoot", ctypes.c_void_p),
                    ("pszDisplayName", ctypes.c_wchar_p),
                    ("lpszTitle", ctypes.c_wchar_p),
                    ("ulFlags", ctypes.c_uint),
                    ("lpfn", ctypes.c_void_p),
                    ("lParam", ctypes.c_void_p),
                    ("iImage", ctypes.c_int),
                ]
            
            # Get the handle of the main window
            hwnd = dpg.get_viewport_pos()
            
            # Create the dialog
            SHBrowseForFolder = ctypes.windll.shell32.SHBrowseForFolderW
            SHGetPathFromIDList = ctypes.windll.shell32.SHGetPathFromIDListW
            
            # Allocate buffer for the selected path
            path_buffer = ctypes.create_unicode_buffer(260)
            
            # Set up BROWSEINFO
            bi = BROWSEINFO()
            bi.hwndOwner = None
            bi.pszDisplayName = path_buffer
            bi.lpszTitle = "Select Sentinel-2 SAFE Directory"
            bi.ulFlags = 0x00000001  # BIF_RETURNONLYFSDIRS
            
            # Show the dialog
            pidl = SHBrowseForFolder(ctypes.byref(bi))
            
            if pidl:
                # Get the path from the PIDL
                SHGetPathFromIDList(pidl, path_buffer)
                directory = path_buffer.value
                
                if directory:
                    self.safe_path = directory
                    dpg.set_value("file_path", directory)
                    self.log_message(f"Loaded: {directory}")
                    
        except Exception as e:
            # Fallback: Use PowerShell to open folder dialog
            try:
                self.log_message("Using PowerShell fallback...")
                ps_script = @'
Add-Type -AssemblyName System.Windows.Forms
 = New-Object System.Windows.Forms.FolderBrowserDialog
.Description = "Select Sentinel-2 SAFE Directory"
.ShowNewFolderButton = False
if (.ShowDialog() -eq [System.Windows.Forms.DialogResult]::OK) {
    Write-Output .SelectedPath
}
'@
                result = subprocess.run(
                    ['powershell', '-Command', ps_script],
                    capture_output=True,
                    text=True
                )
                directory = result.stdout.strip()
                if directory:
                    self.safe_path = directory
                    dpg.set_value("file_path", directory)
                    self.log_message(f"Loaded: {directory}")
            except Exception as e2:
                self.log_message(f"ERROR: Could not open file dialog: {str(e2)}")
                self.log_message("Please manually enter the path in the text field.")
    
    def create_gui(self):
        # Main window
        with dpg.window(label="Sentinel-2 Data Processor", tag="main_window", 
                       width=1180, height=760, pos=(10, 10)):
            
            # Title
            dpg.add_text("🛰️ Sentinel-2 Data Processor", tag="title", 
                        color=[76, 175, 80, 255], wrap=0)
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            # Left panel
            with dpg.group(horizontal=True):
                # Left column - Controls
                with dpg.child_window(width=350, height=680, tag="left_panel"):
                    self.create_controls()
                
                # Right column - Output
                with dpg.child_window(width=800, height=680, tag="right_panel"):
                    self.create_output_panel()
    
    def create_controls(self):
        # File selection
        dpg.add_text("File Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="",
            hint="Select SAFE directory...",
            width=330,
            readonly=False  # Allow manual entry
        )
        
        dpg.add_button(
            tag="browse_btn",
            label="Browse SAFE Directory",
            callback=self.browse_safe,
            width=330
        )
        
        # Add manual entry hint
        dpg.add_text("Or type path manually above", color=[150, 150, 150, 255], wrap=300)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Band selection
        dpg.add_text("Band Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 
                 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        
        with dpg.group(horizontal=True):
            # Left column of bands
            with dpg.group():
                for band in bands[:7]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
            # Right column of bands
            with dpg.group():
                for band in bands[7:]:
                    dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
        
        dpg.add_button(
            label="Select All",
            callback=lambda: self.select_all_bands(True),
            width=160
        )
        dpg.add_button(
            label="Deselect All",
            callback=lambda: self.select_all_bands(False),
            width=160
        )
        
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
        
        dpg.add_combo(
            tag="resolution",
            items=["10m", "20m", "60m", "None"],
            default_value="None",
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
        
        # Progress bar
        dpg.add_progress_bar(tag="progress_bar", width=330, default_value=0)
        dpg.add_text("Ready", tag="status_text", color=[200, 200, 200, 255])
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Export options
        dpg.add_text("Export Options", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_checkbox(label="Export Results", tag="export_check", default_value=True)
        
        dpg.add_combo(
            tag="export_format",
            items=["GeoTIFF", "NetCDF", "NumPy"],
            default_value="GeoTIFF",
            width=330
        )
    
    def create_output_panel(self):
        dpg.add_text("Console Output", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        # Default output text
        default_text = """Sentinel-2 Data Processor
==================================================

Instructions:
1. Click 'Browse SAFE Directory' or type the path manually
2. Select bands to process (default: all bands selected)
3. Choose analysis type
4. Click 'Process Data'

Results will appear here after processing.

TIP: You can type the SAFE directory path directly in the text field above.
"""
        
        dpg.add_input_text(
            tag="output_text",
            default_value=default_text,
            multiline=True,
            readonly=True,
            width=780,
            height=600
        )
    
    def select_all_bands(self, select):
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 
                 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        for band in bands:
            dpg.set_value(f"band_{band}", select)
    
    def log_message(self, message):
        current = dpg.get_value("output_text")
        dpg.set_value("output_text", current + "\n" + message)
        dpg.set_value("status_text", message)
    
    def update_progress(self, value, message=""):
        dpg.set_value("progress_bar", value)
        if message:
            self.log_message(message)
    
    def process_data(self):
        # Get path from text field
        self.safe_path = dpg.get_value("file_path")
        
        if not self.safe_path:
            self.log_message("ERROR: Please select a SAFE directory or type the path!")
            return
        
        if not os.path.exists(self.safe_path):
            self.log_message(f"ERROR: Directory not found: {self.safe_path}")
            return
        
        if self.is_processing:
            return
        
        self.is_processing = True
        dpg.configure_item("process_btn", label="⏳ PROCESSING...", enabled=False)
        self.log_message("\n" + "="*50)
        self.log_message("Starting processing...")
        self.log_message(f"SAFE Directory: {self.safe_path}")
        
        def process_thread():
            try:
                # Get selected bands
                selected_bands = []
                bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 
                         'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
                for band in bands:
                    if dpg.get_value(f"band_{band}"):
                        selected_bands.append(band)
                
                if not selected_bands:
                    self.log_message("ERROR: No bands selected!")
                    return
                
                self.log_message(f"Selected bands: {selected_bands}")
                
                # Get resolution
                resolution = dpg.get_value("resolution")
                if resolution == "None":
                    resolution = None
                
                # Get analysis type
                analysis_type = dpg.get_value("analysis_type")
                self.log_message(f"Analysis type: {analysis_type}")
                
                # Initialize processor
                self.update_progress(0.1, "Initializing processor...")
                from src.core.processor import Sentinel2Processor
                self.processor = Sentinel2Processor(self.safe_path, './output')
                
                # Load bands
                self.update_progress(0.2, f"Loading bands...")
                self.processor.load_bands(selected_bands, resolution)
                self.update_progress(0.4, "Bands loaded successfully!")
                
                results = {}
                
                # Analysis
                if analysis_type in ['Vegetation Indices', 'All']:
                    self.update_progress(0.5, "Computing vegetation indices...")
                    results['vegetation'] = self.processor.compute_vegetation_indices()
                    self.log_message(f"Computed: {list(results['vegetation'].keys())}")
                    
                    # Show statistics
                    for idx_name, idx_data in results['vegetation'].items():
                        if hasattr(idx_data, 'values'):
                            values = idx_data.values.flatten()
                            values = values[~np.isnan(values)]
                            if len(values) > 0:
                                self.log_message(f"\n{idx_name}:")
                                self.log_message(f"  Mean: {np.mean(values):.4f}")
                                self.log_message(f"  Std:  {np.std(values):.4f}")
                                self.log_message(f"  Min:  {np.min(values):.4f}")
                                self.log_message(f"  Max:  {np.max(values):.4f}")
                
                if analysis_type in ['Quality Assessment', 'All']:
                    self.update_progress(0.6, "Performing quality assessment...")
                    from src.core.quality_analysis import QualityAnalyzer
                    qa = QualityAnalyzer(self.processor)
                    results['quality'] = qa.assess_radiometric_quality()
                    self.log_message("Quality assessment complete")
                
                if analysis_type in ['Spectral Analysis', 'All']:
                    self.update_progress(0.7, "Performing spectral analysis...")
                    from src.core.spectral_analysis import SpectralAnalyzer
                    sa = SpectralAnalyzer(self.processor)
                    results['spectral'] = sa.extract_spectral_signatures()
                    self.log_message("Spectral analysis complete")
                
                # Export
                if dpg.get_value("export_check"):
                    self.update_progress(0.9, "Exporting results...")
                    format_map = {'GeoTIFF': 'tiff', 'NetCDF': 'netcdf', 'NumPy': 'npy'}
                    export_format = format_map[dpg.get_value("export_format")]
                    
                    for band_name, band_data in self.processor.band_data.items():
                        self.processor.export_data(band_data, f'band_{band_name}', export_format)
                    
                    self.log_message(f"Exported to {export_format} format")
                
                # Generate report
                self.update_progress(0.95, "Generating report...")
                self.processor.generate_report()
                
                # Complete
                self.update_progress(1.0, "✓ PROCESSING COMPLETE!")
                self.log_message("="*50)
                self.log_message("Results saved to ./output directory")
                
            except Exception as e:
                self.log_message(f"\n✗ ERROR: {str(e)}")
                import traceback
                self.log_message(traceback.format_exc())
            
            finally:
                self.is_processing = False
                dpg.configure_item("process_btn", label="▶ PROCESS DATA", enabled=True)
        
        # Run in thread
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = Sentinel2DesktopGUI()
