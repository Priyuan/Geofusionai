"""
Main GUI Window for Sentinel-2 Processor
"""

import sys
import os
from pathlib import Path
from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar

from ..src.core.processor import Sentinel2Processor
from ..src.core.quality_analysis import QualityAnalyzer
from ..src.core.spectral_analysis import SpectralAnalyzer
from .image_viewer import ImageViewer
from .analysis_panel import AnalysisPanel

class MainWindow(QMainWindow):
    """Main application window"""
    
    def __init__(self):
        super().__init__()
        self.processor = None
        self.current_image = None
        self.band_data = {}
        self.init_ui()
        
    def init_ui(self):
        """Initialize the user interface"""
        self.setWindowTitle("Sentinel-2 Data Processor")
        self.setGeometry(100, 100, 1400, 900)
        
        # Set icon
        self.setWindowIcon(QIcon(self.create_icon()))
        
        # Create central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Create main layout
        main_layout = QHBoxLayout()
        central_widget.setLayout(main_layout)
        
        # Create left panel (controls)
        left_panel = self.create_left_panel()
        main_layout.addWidget(left_panel, 1)
        
        # Create right panel (display)
        right_panel = self.create_right_panel()
        main_layout.addWidget(right_panel, 3)
        
        # Create status bar
        self.statusBar = QStatusBar()
        self.setStatusBar(self.statusBar)
        self.statusBar.showMessage("Ready")
        
        # Create menu bar
        self.create_menu_bar()
        
        # Apply styles
        self.apply_styles()
        
    def create_left_panel(self):
        """Create the left control panel"""
        panel = QWidget()
        panel.setMaximumWidth(350)
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # File selection group
        file_group = QGroupBox("File Selection")
        file_layout = QVBoxLayout()
        
        self.file_path_edit = QLineEdit()
        self.file_path_edit.setPlaceholderText("Select SAFE directory...")
        self.file_path_edit.setReadOnly(True)
        
        browse_btn = QPushButton("Browse SAFE Directory")
        browse_btn.clicked.connect(self.browse_safe)
        
        file_layout.addWidget(QLabel("SAFE Directory:"))
        file_layout.addWidget(self.file_path_edit)
        file_layout.addWidget(browse_btn)
        file_group.setLayout(file_layout)
        layout.addWidget(file_group)
        
        # Band selection group
        band_group = QGroupBox("Band Selection")
        band_layout = QVBoxLayout()
        
        self.band_list = QListWidget()
        self.band_list.setSelectionMode(QListWidget.MultiSelection)
        bands = ['B01', 'B02', 'B03', 'B04', 'B05', 'B06', 'B07', 
                 'B08', 'B8A', 'B09', 'B10', 'B11', 'B12']
        for band in bands:
            self.band_list.addItem(band)
        self.band_list.selectAll()
        
        band_layout.addWidget(QLabel("Select bands to load:"))
        band_layout.addWidget(self.band_list)
        band_group.setLayout(band_layout)
        layout.addWidget(band_group)
        
        # Analysis options
        analysis_group = QGroupBox("Analysis Options")
        analysis_layout = QVBoxLayout()
        
        self.resolution_combo = QComboBox()
        self.resolution_combo.addItems(['10m', '20m', '60m', 'None'])
        
        self.analysis_combo = QComboBox()
        self.analysis_combo.addItems(['Vegetation Indices', 'Quality Assessment', 
                                      'Spectral Analysis', 'All'])
        
        self.classify_check = QCheckBox("Perform Classification")
        self.classify_check.setChecked(False)
        
        self.class_count_spin = QSpinBox()
        self.class_count_spin.setRange(2, 10)
        self.class_count_spin.setValue(5)
        self.class_count_spin.setEnabled(False)
        self.classify_check.toggled.connect(self.class_count_spin.setEnabled)
        
        analysis_layout.addWidget(QLabel("Target Resolution:"))
        analysis_layout.addWidget(self.resolution_combo)
        analysis_layout.addWidget(QLabel("Analysis Type:"))
        analysis_layout.addWidget(self.analysis_combo)
        analysis_layout.addWidget(self.classify_check)
        analysis_layout.addWidget(QLabel("Number of Classes:"))
        analysis_layout.addWidget(self.class_count_spin)
        
        analysis_group.setLayout(analysis_layout)
        layout.addWidget(analysis_group)
        
        # Process button
        process_btn = QPushButton("▶ Process Data")
        process_btn.setStyleSheet("""
            QPushButton {
                background-color: #4CAF50;
                color: white;
                font-weight: bold;
                padding: 10px;
                border-radius: 5px;
            }
            QPushButton:hover {
                background-color: #45a049;
            }
        """)
        process_btn.clicked.connect(self.process_data)
        layout.addWidget(process_btn)
        
        # Progress bar
        self.progress_bar = QProgressBar()
        layout.addWidget(self.progress_bar)
        
        # Export options
        export_group = QGroupBox("Export Options")
        export_layout = QVBoxLayout()
        
        self.export_check = QCheckBox("Export Results")
        self.export_check.setChecked(True)
        
        self.export_format = QComboBox()
        self.export_format.addItems(['GeoTIFF', 'NetCDF', 'NumPy'])
        
        export_layout.addWidget(self.export_check)
        export_layout.addWidget(QLabel("Export Format:"))
        export_layout.addWidget(self.export_format)
        
        export_group.setLayout(export_layout)
        layout.addWidget(export_group)
        
        # Add spacer
        layout.addStretch()
        
        return panel
        
    def create_right_panel(self):
        """Create the right display panel"""
        panel = QWidget()
        layout = QVBoxLayout()
        panel.setLayout(layout)
        
        # Create tab widget
        self.tab_widget = QTabWidget()
        
        # Image viewer tab
        self.image_viewer = ImageViewer()
        self.tab_widget.addTab(self.image_viewer, "Image Viewer")
        
        # Analysis results tab
        self.analysis_panel = AnalysisPanel()
        self.tab_widget.addTab(self.analysis_panel, "Analysis Results")
        
        # Console output tab
        self.console_output = QTextEdit()
        self.console_output.setReadOnly(True)
        self.console_output.setStyleSheet("""
            QTextEdit {
                background-color: #1e1e1e;
                color: #d4d4d4;
                font-family: 'Consolas', monospace;
                font-size: 10pt;
            }
        """)
        self.tab_widget.addTab(self.console_output, "Console")
        
        layout.addWidget(self.tab_widget)
        
        return panel
        
    def create_menu_bar(self):
        """Create menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        open_action = QAction("Open SAFE", self)
        open_action.triggered.connect(self.browse_safe)
        open_action.setShortcut("Ctrl+O")
        file_menu.addAction(open_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        exit_action.setShortcut("Ctrl+Q")
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        reset_view = QAction("Reset View", self)
        reset_view.triggered.connect(self.reset_view)
        view_menu.addAction(reset_view)
        
        # Help menu
        help_menu = menubar.addMenu("Help")
        
        about_action = QAction("About", self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)
        
    def browse_safe(self):
        """Browse for SAFE directory"""
        directory = QFileDialog.getExistingDirectory(
            self, 
            "Select Sentinel-2 SAFE Directory",
            "",
            QFileDialog.ShowDirsOnly
        )
        if directory:
            self.file_path_edit.setText(directory)
            self.statusBar.showMessage(f"Loaded: {os.path.basename(directory)}")
            self.console_output.append(f"Loaded SAFE directory: {directory}")
            
    def process_data(self):
        """Process the satellite data"""
        if not self.file_path_edit.text():
            QMessageBox.warning(self, "Error", "Please select a SAFE directory first!")
            return
            
        # Disable UI during processing
        self.set_ui_enabled(False)
        self.progress_bar.setValue(0)
        self.statusBar.showMessage("Processing data...")
        self.console_output.append("\n" + "="*50)
        self.console_output.append("Starting processing...")
        
        try:
            # Get selected bands
            selected_bands = [item.text() for item in self.band_list.selectedItems()]
            if not selected_bands:
                selected_bands = None
                
            # Get resolution
            resolution = self.resolution_combo.currentText()
            if resolution == 'None':
                resolution = None
                
            # Get analysis type
            analysis_type = self.analysis_combo.currentText()
            
            # Initialize processor
            self.statusBar.showMessage("Loading data...")
            self.progress_bar.setValue(10)
            self.console_output.append("Initializing processor...")
            
            self.processor = Sentinel2Processor(
                self.file_path_edit.text(),
                './output'
            )
            
            # Load bands
            self.statusBar.showMessage(f"Loading bands: {selected_bands or 'all'}")
            self.progress_bar.setValue(20)
            self.console_output.append(f"Loading bands: {selected_bands or 'all'}")
            
            self.processor.load_bands(selected_bands, resolution)
            self.progress_bar.setValue(40)
            
            # Perform analysis
            results = {}
            
            if analysis_type in ['Vegetation Indices', 'All']:
                self.statusBar.showMessage("Computing vegetation indices...")
                self.progress_bar.setValue(50)
                self.console_output.append("Computing vegetation indices...")
                results['vegetation'] = self.processor.compute_vegetation_indices()
                self.console_output.append(f"Computed: {list(results['vegetation'].keys())}")
                
            if analysis_type in ['Quality Assessment', 'All']:
                self.statusBar.showMessage("Performing quality assessment...")
                self.progress_bar.setValue(60)
                self.console_output.append("Performing quality assessment...")
                qa = QualityAnalyzer(self.processor)
                results['quality'] = qa.assess_radiometric_quality()
                results['cloud_mask'] = qa.detect_clouds()
                self.console_output.append("Quality assessment complete")
                
            if analysis_type in ['Spectral Analysis', 'All']:
                self.statusBar.showMessage("Performing spectral analysis...")
                self.progress_bar.setValue(70)
                self.console_output.append("Performing spectral analysis...")
                sa = SpectralAnalyzer(self.processor)
                results['spectral'] = sa.extract_spectral_signatures()
                results['pca'] = sa.perform_pca_analysis()
                self.console_output.append("Spectral analysis complete")
                
                if self.classify_check.isChecked():
                    self.statusBar.showMessage("Performing classification...")
                    self.progress_bar.setValue(80)
                    self.console_output.append(f"Performing classification with {self.class_count_spin.value()} classes...")
                    results['classification'] = sa.classify_pixels(
                        n_classes=self.class_count_spin.value()
                    )
                    self.console_output.append("Classification complete")
                    
            # Export results
            if self.export_check.isChecked():
                self.statusBar.showMessage("Exporting results...")
                self.progress_bar.setValue(90)
                self.console_output.append("Exporting results...")
                
                format_map = {
                    'GeoTIFF': 'tiff',
                    'NetCDF': 'netcdf',
                    'NumPy': 'npy'
                }
                export_format = format_map[self.export_format.currentText()]
                
                # Export bands
                for band_name, band_data in self.processor.band_data.items():
                    self.processor.export_data(
                        band_data,
                        f'band_{band_name}',
                        export_format
                    )
                    
                # Export indices
                if 'vegetation' in results:
                    for idx_name, idx_data in results['vegetation'].items():
                        self.processor.export_data(
                            idx_data,
                            f'vegetation_index_{idx_name}',
                            export_format
                        )
                        
                self.console_output.append(f"Exported to {export_format} format")
                
            # Update display
            self.statusBar.showMessage("Updating display...")
            self.progress_bar.setValue(95)
            self.console_output.append("Updating display...")
            
            # Display RGB composite
            self.display_rgb_composite()
            
            # Update analysis panel
            self.analysis_panel.update_results(results)
            
            # Generate report
            self.processor.generate_report()
            
            # Complete
            self.progress_bar.setValue(100)
            self.statusBar.showMessage("Processing complete!")
            self.console_output.append("="*50)
            self.console_output.append("PROCESSING COMPLETE!")
            self.console_output.append("="*50)
            
            QMessageBox.information(
                self, 
                "Success", 
                "Data processing completed successfully!\nCheck the output directory for results."
            )
            
        except Exception as e:
            self.console_output.append(f"ERROR: {str(e)}")
            QMessageBox.critical(self, "Error", f"An error occurred:\n{str(e)}")
            
        finally:
            self.set_ui_enabled(True)
            
    def display_rgb_composite(self):
        """Display RGB composite in image viewer"""
        try:
            if not self.processor:
                return
                
            # Create RGB composite
            composite = self.processor.create_composite(['B04', 'B03', 'B02'], 'RGB')
            
            if composite is not None:
                self.image_viewer.display_image(composite, "True Color RGB")
                
            # Also display NDVI
            data_source = self.processor.resampled_data if self.processor.resampled_data else self.processor.band_data
            if 'B04' in data_source and 'B08' in data_source:
                nir = data_source['B08'].values.astype(float)
                red = data_source['B04'].values.astype(float)
                ndvi = (nir - red) / (nir + red + 1e-10)
                
                # Add NDVI as overlay or new image
                self.image_viewer.display_ndvi(ndvi)
                
        except Exception as e:
            self.console_output.append(f"Error displaying RGB: {str(e)}")
            
    def set_ui_enabled(self, enabled):
        """Enable/disable UI elements during processing"""
        for widget in self.findChildren(QWidget):
            if widget != self.console_output:
                widget.setEnabled(enabled)
                
    def reset_view(self):
        """Reset the image view"""
        self.image_viewer.reset_view()
        
    def show_about(self):
        """Show about dialog"""
        QMessageBox.about(
            self,
            "About Sentinel-2 Processor",
            """
            <h2>Sentinel-2 Data Processor</h2>
            <p>Version 1.0.0</p>
            <p>Advanced satellite data processing system for research applications.</p>
            <p>Features:</p>
            <ul>
                <li>Load and process all 13 Sentinel-2 bands</li>
                <li>Compute vegetation indices (NDVI, EVI, NDWI, etc.)</li>
                <li>Quality assessment and cloud detection</li>
                <li>Spectral analysis and classification</li>
                <li>Interactive image visualization</li>
            </ul>
            <p><b>Conference:</b> IGARSS 2026 / CVPR 2026</p>
            <p><b>License:</b> MIT</p>
            """
        )
        
    def create_icon(self):
        """Create application icon"""
        # Create a simple icon using matplotlib
        fig, ax = plt.subplots(figsize=(1, 1))
        ax.imshow([[0, 1], [1, 0]], cmap='viridis')
        ax.axis('off')
        
        # Save to temporary file
        import tempfile
        temp_file = tempfile.NamedTemporaryFile(suffix='.png', delete=False)
        plt.savefig(temp_file.name, dpi=32, bbox_inches='tight')
        plt.close()
        
        return temp_file.name
        
    def apply_styles(self):
        """Apply custom styles to the application"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #2b2b2b;
            }
            QGroupBox {
                font-weight: bold;
                border: 2px solid #555;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
            QPushButton {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QPushButton:hover {
                background-color: #4a4a4a;
            }
            QLineEdit {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QListWidget {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 3px;
            }
            QComboBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QSpinBox {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-radius: 3px;
                padding: 5px;
            }
            QProgressBar {
                border: 1px solid #555;
                border-radius: 3px;
                text-align: center;
            }
            QProgressBar::chunk {
                background-color: #4CAF50;
                border-radius: 3px;
            }
            QStatusBar {
                background-color: #2b2b2b;
                color: #d4d4d4;
            }
            QTabWidget::pane {
                border: 1px solid #555;
                background-color: #2b2b2b;
            }
            QTabBar::tab {
                background-color: #3c3c3c;
                border: 1px solid #555;
                border-bottom: none;
                padding: 5px 10px;
            }
            QTabBar::tab:selected {
                background-color: #4a4a4a;
            }
        """)