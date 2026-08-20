"""
Analysis Results Panel
"""

from PyQt5.QtWidgets import *
from PyQt5.QtCore import *
from PyQt5.QtGui import *
import numpy as np

class AnalysisPanel(QWidget):
    """Panel for displaying analysis results"""
    
    def __init__(self):
        super().__init__()
        self.init_ui()
        
    def init_ui(self):
        """Initialize the UI"""
        layout = QVBoxLayout()
        self.setLayout(layout)
        
        # Create tab widget for results
        self.result_tabs = QTabWidget()
        
        # Vegetation indices tab
        self.veg_tab = QWidget()
        veg_layout = QVBoxLayout()
        self.veg_text = QTextEdit()
        self.veg_text.setReadOnly(True)
        veg_layout.addWidget(self.veg_text)
        self.veg_tab.setLayout(veg_layout)
        self.result_tabs.addTab(self.veg_tab, "Vegetation Indices")
        
        # Quality tab
        self.quality_tab = QWidget()
        quality_layout = QVBoxLayout()
        self.quality_text = QTextEdit()
        self.quality_text.setReadOnly(True)
        quality_layout.addWidget(self.quality_text)
        self.quality_tab.setLayout(quality_layout)
        self.result_tabs.addTab(self.quality_tab, "Quality Assessment")
        
        # Spectral tab
        self.spectral_tab = QWidget()
        spectral_layout = QVBoxLayout()
        self.spectral_text = QTextEdit()
        self.spectral_text.setReadOnly(True)
        spectral_layout.addWidget(self.spectral_text)
        self.spectral_tab.setLayout(spectral_layout)
        self.result_tabs.addTab(self.spectral_tab, "Spectral Analysis")
        
        # Classification tab
        self.class_tab = QWidget()
        class_layout = QVBoxLayout()
        self.class_text = QTextEdit()
        self.class_text.setReadOnly(True)
        class_layout.addWidget(self.class_text)
        self.class_tab.setLayout(class_layout)
        self.result_tabs.addTab(self.class_tab, "Classification")
        
        layout.addWidget(self.result_tabs)
        
    def update_results(self, results):
        """Update the analysis results display"""
        
        # Update vegetation indices
        if 'vegetation' in results:
            text = "Vegetation Indices:\n" + "="*30 + "\n\n"
            for idx_name, idx_data in results['vegetation'].items():
                if hasattr(idx_data, 'values'):
                    values = idx_data.values.flatten()
                    values = values[~np.isnan(values)]
                    if len(values) > 0:
                        text += f"{idx_name}:\n"
                        text += f"  Mean: {np.mean(values):.4f}\n"
                        text += f"  Std: {np.std(values):.4f}\n"
                        text += f"  Min: {np.min(values):.4f}\n"
                        text += f"  Max: {np.max(values):.4f}\n\n"
            self.veg_text.setText(text)
            
        # Update quality assessment
        if 'quality' in results:
            text = "Quality Assessment:\n" + "="*30 + "\n\n"
            for band, metrics in results['quality'].items():
                text += f"Band {band}:\n"
                for metric, value in metrics.items():
                    text += f"  {metric}: {value:.4f}\n"
                text += "\n"
            self.quality_text.setText(text)
            
        # Update spectral analysis
        if 'spectral' in results:
            text = "Spectral Analysis:\n" + "="*30 + "\n\n"
            if 'pca' in results:
                pca = results['pca']
                if pca:
                    text += "PCA Results:\n"
                    text += f"  Components: {pca.get('n_components', 0)}\n"
                    if 'explained_variance' in pca:
                        text += "  Explained Variance:\n"
                        for i, var in enumerate(pca['explained_variance'][:5]):
                            text += f"    PC{i+1}: {var:.2%}\n"
            self.spectral_text.setText(text)
            
        # Update classification
        if 'classification' in results:
            text = "Classification Results:\n" + "="*30 + "\n\n"
            cls = results['classification']
            if cls:
                text += f"Number of Classes: {cls.get('n_classes', 0)}\n"
                text += f"Method: {cls.get('method', 'Unknown')}\n\n"
                
                if 'class_statistics' in cls:
                    text += "Class Statistics:\n"
                    for class_id, stats in cls['class_statistics'].items():
                        text += f"\nClass {class_id}:\n"
                        text += f"  Pixels: {stats['n_pixels']:,}\n"
                        text += f"  Percentage: {stats['percentage']:.1f}%\n"
                        
            self.class_text.setText(text)