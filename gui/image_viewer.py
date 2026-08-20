"""
Interactive Image Viewer for Satellite Data
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.backends.backend_qt5agg import NavigationToolbar2QT as NavigationToolbar
from matplotlib.figure import Figure

class ImageViewer(QWidget):
    """Interactive image viewer with zoom and pan"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        self.current_image = None
        self.current_title = ""
        
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Create matplotlib figure
        self.figure = Figure(figsize=(10, 8), dpi=100)
        self.canvas = FigureCanvas(self.figure)
        
        # Add navigation toolbar
        self.toolbar = NavigationToolbar(self.canvas, self)
        
        # Add toolbar buttons
        self.toolbar.addSeparator()
        
        # Add custom buttons
        self.rgb_btn = QPushButton("RGB")
        self.rgb_btn.clicked.connect(self.show_rgb)
        self.toolbar.addWidget(self.rgb_btn)
        
        self.ndvi_btn = QPushButton("NDVI")
        self.ndvi_btn.clicked.connect(self.show_ndvi)
        self.toolbar.addWidget(self.ndvi_btn)
        
        self.false_color_btn = QPushButton("False Color")
        self.false_color_btn.clicked.connect(self.show_false_color)
        self.toolbar.addWidget(self.false_color_btn)
        
        self.reset_btn = QPushButton("Reset View")
        self.reset_btn.clicked.connect(self.reset_view)
        self.toolbar.addWidget(self.reset_btn)
        
        # Add widgets to layout
        layout.addWidget(self.toolbar)
        layout.addWidget(self.canvas)
        
        # Create axes
        self.ax = self.figure.add_subplot(111)
        self.ax.set_facecolor('#1e1e1e')
        self.figure.tight_layout()
        
        # Store images
        self.rgb_image = None
        self.ndvi_image = None
        self.false_color_image = None
        
        # Current display mode
        self.current_mode = 'rgb'
        
    def display_image(self, image, title="Image"):
        """Display an image in the viewer"""
        self.current_image = image
        self.current_title = title
        self.rgb_image = image
        
        self.ax.clear()
        self.ax.imshow(image)
        self.ax.set_title(title, color='white', fontsize=12)
        self.ax.axis('off')
        self.ax.set_facecolor('#1e1e1e')
        self.canvas.draw()
        
    def display_ndvi(self, ndvi):
        """Display NDVI image"""
        self.ndvi_image = ndvi
        
    def show_rgb(self):
        """Show RGB composite"""
        if self.rgb_image is not None:
            self.ax.clear()
            self.ax.imshow(self.rgb_image)
            self.ax.set_title("True Color RGB", color='white', fontsize=12)
            self.ax.axis('off')
            self.ax.set_facecolor('#1e1e1e')
            self.canvas.draw()
            
    def show_ndvi(self):
        """Show NDVI"""
        if self.ndvi_image is not None:
            self.ax.clear()
            im = self.ax.imshow(self.ndvi_image, cmap='RdYlGn', vmin=-1, vmax=1)
            self.ax.set_title("NDVI", color='white', fontsize=12)
            self.ax.axis('off')
            self.ax.set_facecolor('#1e1e1e')
            
            # Add colorbar
            cbar = self.figure.colorbar(im, ax=self.ax, shrink=0.8)
            cbar.ax.yaxis.label.set_color('white')
            cbar.ax.tick_params(colors='white')
            
            self.canvas.draw()
            
    def show_false_color(self):
        """Show false color composite"""
        # This would need to be implemented
        QMessageBox.information(self, "Info", "False color display coming soon!")
        
    def reset_view(self):
        """Reset the view to show full image"""
        self.ax.relim()
        self.ax.autoscale()
        self.canvas.draw()