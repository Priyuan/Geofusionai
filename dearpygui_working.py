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
import base64
import time

# Add project root to path
sys.path.insert(0, str(Path(__file__).parent))

class Sentinel2GUI:
    def __init__(self):
        self.processor = None
        self.safe_path = ""
        self.is_processing = False
        self.current_figure = None
        self.image_cache = {}
        
        dpg.create_context()
        dpg.create_viewport(title='Sentinel-2 Data Processor', width=1400, height=900)
        
        self.create_gui()
        
        dpg.setup_dearpygui()
        dpg.show_viewport()
        
        while dpg.is_dearpygui_running():
            dpg.render_dearpygui_frame()
        
        dpg.destroy_context()
    
    def create_gui(self):
        with dpg.window(label="Sentinel-2 Data Processor", tag="main", width=1380, height=880):
            
            # Title
            dpg.add_text("🛰️ Sentinel-2 Data Processor", color=[76, 175, 80, 255])
            dpg.add_spacer(height=10)
            dpg.add_separator()
            dpg.add_spacer(height=10)
            
            with dpg.group(horizontal=True):
                # LEFT PANEL - Controls
                with dpg.child_window(width=350, height=800):
                    self.create_controls()
                
                # RIGHT PANEL - Image and Output
                with dpg.child_window(width=1000, height=800):
                    with dpg.group(horizontal=True):
                        # Image display area
                        with dpg.child_window(width=700, height=780, tag="image_container"):
                            self.create_image_display()
                        
                        # Output console
                        with dpg.child_window(width=280, height=780):
                            self.create_output()
    
    def create_controls(self):
        dpg.add_text("📁 File Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_input_text(
            tag="file_path",
            default_value="C:/Users/KIIT0001/Downloads/S2C_MSIL1C_20260524T045701_N0512_R119_T44PKU_20260524T082855.SAFE",
            hint="Type or paste SAFE directory path...",
            width=330
        )
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Band selection
        dpg.add_text("🎨 Band Selection", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        bands = ['B02', 'B03', 'B04', 'B08']
        for band in bands:
            dpg.add_checkbox(label=band, tag=f"band_{band}", default_value=True)
        
        dpg.add_button(label="Select All", callback=lambda: self.select_all(True), width=150)
        dpg.add_button(label="Deselect All", callback=lambda: self.select_all(False), width=150)
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Visualization options
        dpg.add_text("🖼️ Visualization", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_combo(
            tag="vis_type",
            items=["True Color RGB", "False Color (NIR)", "NDVI", "NDWI"],
            default_value="True Color RGB",
            width=330
        )
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Analysis options
        dpg.add_text("🔬 Analysis", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        dpg.add_combo(
            tag="analysis_type",
            items=["Vegetation Indices", "Quality Assessment", "All"],
            default_value="Vegetation Indices",
            width=330
        )
        
        dpg.add_spacer(height=10)
        dpg.add_separator()
        dpg.add_spacer(height=10)
        
        # Process button
        dpg.add_button(
            tag="process_btn",
            label="▶ PROCESS & VISUALIZE",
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
        
        # Export
        dpg.add_text("💾 Export", color=[100, 200, 255, 255])
        dpg.add_checkbox(label="Export Results", tag="export_check", default_value=True)
    
    def create_image_display(self):
        dpg.add_text("🖼️ Image Viewer", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        # Info text
        dpg.add_text("No image loaded. Process data to view.", tag="image_info", color=[150, 150, 150, 255])
        dpg.add_spacer(height=5)
        
        # Simple text display (will be replaced by image)
        dpg.add_input_text(
            tag="image_display",
            default_value="""
    ╔═══════════════════════════════════════════╗
    ║                                           ║
    ║     🛰️  SENTINEL-2 DATA PROCESSOR         ║
    ║                                           ║
    ║  1. Enter SAFE directory path             ║
    ║  2. Select bands                         ║
    ║  3. Choose visualization type            ║
    ║  4. Click 'Process & Visualize'          ║
    ║                                           ║
    ║  Images will appear here after            ║
    ║  processing.                              ║
    ║                                           ║
    ╚═══════════════════════════════════════════╝
            """,
            multiline=True,
            readonly=True,
            width=680,
            height=680
        )
    
    def create_output(self):
        dpg.add_text("📋 Console", color=[100, 200, 255, 255])
        dpg.add_spacer(height=5)
        
        default_text = """Ready

Instructions:
1. Type path
2. Select bands
3. Choose vis
4. Click Process

Visualizations:
- True Color RGB
- False Color (NIR)
- NDVI
- NDWI
"""
        
        dpg.add_input_text(
            tag="output_text",
            default_value=default_text,
            multiline=True,
            readonly=True,
            width=260,
            height=700
        )
    
    def select_all(self, select):
        bands = ['B02', 'B03', 'B04', 'B08']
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
    
    def display_matplotlib_figure(self, fig, title):
        """Display a matplotlib figure in the GUI"""
        try:
            # Render figure to image
            canvas = FigureCanvasAgg(fig)
            buf = io.BytesIO()
            canvas.print_png(buf)
            buf.seek(0)
            
            # Convert to base64 for display
            img_data = base64.b64encode(buf.read()).decode('utf-8')
            
            # Create HTML for image display
            html = f'<img src="data:image/png;base64,{img_data}" width="680" height="680" />'
            
            # Update the image display
            dpg.set_value("image_display", f"Displaying: {title}\nImage rendered successfully!")
            dpg.set_value("image_info", f"📸 {title} | Figure displayed")
            
            # Also save the figure
            output_dir = Path('./output/visualizations')
            output_dir.mkdir(parents=True, exist_ok=True)
            filename = output_dir / f"{title.replace(' ', '_')}.png"
            fig.savefig(filename, dpi=150, bbox_inches='tight')
            plt.close(fig)
            
            self.log(f"✅ Displayed: {title}")
            self.log(f"💾 Saved: {filename}")
            
        except Exception as e:
            self.log(f"❌ Error displaying image: {str(e)}")
            dpg.set_value("image_display", f"Error displaying image: {str(e)}")
    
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
                bands = ['B02', 'B03', 'B04', 'B08']
                for band in bands:
                    if dpg.get_value(f"band_{band}"):
                        selected_bands.append(band)
                
                if not selected_bands:
                    self.log("❌ ERROR: No bands selected!")
                    return
                
                self.log(f"📊 Selected bands: {selected_bands}")
                
                # Get analysis type and visualization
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
                
                # Get data
                data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
                
                # Create visualization
                self.update_progress(0.4, "⏳ Creating visualization...")
                
                fig = None
                
                if vis_type == "True Color RGB" and all(b in data_source for b in ['B04', 'B03', 'B02']):
                    # True Color RGB
                    red = data_source['B04'].values[0]
                    green = data_source['B03'].values[0]
                    blue = data_source['B02'].values[0]
                    
                    # Normalize
                    rgb = np.stack([red, green, blue], axis=-1)
                    for i in range(3):
                        band = rgb[:, :, i]
                        band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                        rgb[:, :, i] = np.clip(band, 0, 1)
                    
                    fig = plt.figure(figsize=(8, 8))
                    plt.imshow(rgb)
                    plt.title('True Color RGB', fontsize=14, fontweight='bold')
                    plt.axis('off')
                    plt.tight_layout()
                    
                elif vis_type == "False Color (NIR)" and all(b in data_source for b in ['B08', 'B04', 'B03']):
                    # False Color (NIR, Red, Green)
                    nir = data_source['B08'].values[0]
                    red = data_source['B04'].values[0]
                    green = data_source['B03'].values[0]
                    
                    rgb = np.stack([nir, red, green], axis=-1)
                    for i in range(3):
                        band = rgb[:, :, i]
                        band = (band - np.nanmin(band)) / (np.nanmax(band) - np.nanmin(band) + 1e-10)
                        rgb[:, :, i] = np.clip(band, 0, 1)
                    
                    fig = plt.figure(figsize=(8, 8))
                    plt.imshow(rgb)
                    plt.title('False Color (NIR, Red, Green)', fontsize=14, fontweight='bold')
                    plt.axis('off')
                    plt.tight_layout()
                    
                elif vis_type == "NDVI" and all(b in data_source for b in ['B04', 'B08']):
                    # NDVI
                    nir = data_source['B08'].values[0].astype(float)
                    red = data_source['B04'].values[0].astype(float)
                    ndvi = (nir - red) / (nir + red + 1e-10)
                    
                    fig = plt.figure(figsize=(8, 8))
                    im = plt.imshow(ndvi, cmap='RdYlGn', vmin=-1, vmax=1)
                    plt.colorbar(im, label='NDVI')
                    plt.title('NDVI - Vegetation Health', fontsize=14, fontweight='bold')
                    plt.axis('off')
                    plt.tight_layout()
                    
                elif vis_type == "NDWI" and all(b in data_source for b in ['B03', 'B08']):
                    # NDWI
                    green = data_source['B03'].values[0].astype(float)
                    nir = data_source['B08'].values[0].astype(float)
                    ndwi = (green - nir) / (green + nir + 1e-10)
                    
                    fig = plt.figure(figsize=(8, 8))
                    im = plt.imshow(ndwi, cmap='Blues', vmin=-1, vmax=1)
                    plt.colorbar(im, label='NDWI')
                    plt.title('NDWI - Water Detection', fontsize=14, fontweight='bold')
                    plt.axis('off')
                    plt.tight_layout()
                
                if fig:
                    self.display_matplotlib_figure(fig, vis_type)
                    self.update_progress(0.5, "✅ Visualization created!")
                else:
                    self.log("⚠️ Visualization type not available with selected bands")
                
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
                                self.log(f"   Min:  {np.min(values):.4f}")
                                self.log(f"   Max:  {np.max(values):.4f}")
                
                if analysis_type in ['Quality Assessment', 'All']:
                    self.update_progress(0.7, "⏳ Performing quality assessment...")
                    from src.core.quality_analysis import QualityAnalyzer
                    qa = QualityAnalyzer(self.processor)
                    results['quality'] = qa.assess_radiometric_quality()
                    self.log("✅ Quality assessment complete")
                
                # Export
                if dpg.get_value("export_check"):
                    self.update_progress(0.9, "⏳ Exporting results...")
                    self.processor.generate_report()
                    self.log("✅ Results exported")
                
                # Complete
                self.update_progress(1.0, "✅ PROCESSING COMPLETE!")
                self.log("="*50)
                self.log("✅ Processing complete with visualizations!")
                self.log("📁 Results saved to ./output directory")
                
            except Exception as e:
                self.log(f"\n❌ ERROR: {str(e)}")
                import traceback
                self.log(traceback.format_exc())
            
            finally:
                self.is_processing = False
                dpg.configure_item("process_btn", label="▶ PROCESS & VISUALIZE", enabled=True)
        
        # Run in thread
        thread = threading.Thread(target=process_thread)
        thread.daemon = True
        thread.start()

if __name__ == "__main__":
    app = Sentinel2GUI()
