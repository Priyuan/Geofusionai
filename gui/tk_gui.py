@"
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext
import os
from pathlib import Path
import sys

class Sentinel2GUI:
    def __init__(self, root):
        self.root = root
        root.title("Sentinel-2 Data Processor")
        root.geometry("1000x750")
        root.configure(bg='#2b2b2b')
        
        # Title
        title = tk.Label(root, text="Sentinel-2 Data Processor", 
                        font=('Arial', 24, 'bold'), 
                        fg='#4CAF50', bg='#2b2b2b')
        title.pack(pady=10)
        
        # File selection
        frame = tk.Frame(root, bg='#2b2b2b')
        frame.pack(pady=10, padx=20, fill='x')
        
        tk.Label(frame, text="SAFE Directory:", bg='#2b2b2b', fg='white',
                font=('Arial', 10)).pack(side='left', padx=5)
        
        self.file_path = tk.Entry(frame, width=60, bg='#3c3c3c', fg='white', 
                                   font=('Arial', 10))
        self.file_path.pack(side='left', padx=5, fill='x', expand=True)
        
        browse_btn = tk.Button(frame, text="Browse", command=self.browse,
                              bg='#3c3c3c', fg='white', relief='flat',
                              font=('Arial', 10), padx=10)
        browse_btn.pack(side='left', padx=5)
        
        # Analysis options
        options_frame = tk.Frame(root, bg='#2b2b2b')
        options_frame.pack(pady=10, padx=20, fill='x')
        
        tk.Label(options_frame, text="Analysis Type:", bg='#2b2b2b', fg='white',
                font=('Arial', 10)).pack(side='left', padx=5)
        
        self.analysis_var = tk.StringVar(value="Vegetation Indices")
        analysis_options = ['Vegetation Indices', 'Quality Assessment', 'Spectral Analysis', 'All']
        analysis_menu = tk.OptionMenu(options_frame, self.analysis_var, *analysis_options)
        analysis_menu.config(bg='#3c3c3c', fg='white', relief='flat')
        analysis_menu.pack(side='left', padx=5)
        
        # Process button
        process_btn = tk.Button(root, text="▶ Process Data", 
                               command=self.process,
                               bg='#4CAF50', fg='white', 
                               font=('Arial', 12, 'bold'),
                               relief='flat', padx=30, pady=10)
        process_btn.pack(pady=10)
        
        # Progress
        self.progress = tk.Label(root, text="", bg='#2b2b2b', fg='#4CAF50',
                                font=('Arial', 10))
        self.progress.pack()
        
        # Output
        output_label = tk.Label(root, text="Console Output:", bg='#2b2b2b', fg='white',
                               font=('Arial', 10))
        output_label.pack(anchor='w', padx=20)
        
        self.output = scrolledtext.ScrolledText(root, height=20,
                                                bg='#1e1e1e', fg='#00ff00',
                                                font=('Consolas', 10))
        self.output.pack(padx=20, pady=5, fill='both', expand=True)
        
        # Status
        self.status = tk.Label(root, text="Ready", bg='#2b2b2b', fg='#d4d4d4',
                              font=('Arial', 9))
        self.status.pack(side='bottom', pady=5)
        
        self.processor = None
        
    def browse(self):
        directory = filedialog.askdirectory(title="Select Sentinel-2 SAFE Directory")
        if directory:
            self.file_path.delete(0, tk.END)
            self.file_path.insert(0, directory)
            self.log(f"Loaded: {directory}")
            self.status.config(text=f"Loaded: {os.path.basename(directory)}")
            
    def log(self, message):
        self.output.insert(tk.END, message + "\n")
        self.output.see(tk.END)
        self.root.update()
            
    def process(self):
        if not self.file_path.get():
            messagebox.showerror("Error", "Please select a SAFE directory!")
            return
            
        self.status.config(text="Processing...")
        self.progress.config(text="Processing data...")
        self.log("\n" + "="*60)
        self.log("Starting processing...")
        self.root.update()
        
        try:
            # Import processor
            from src.core.processor import Sentinel2Processor
            import numpy as np
            
            # Initialize
            self.log("Initializing processor...")
            self.processor = Sentinel2Processor(self.file_path.get(), './output')
            
            # Load bands
            self.log("Loading bands...")
            self.processor.load_bands(['B02', 'B03', 'B04', 'B08'])
            self.log("Bands loaded successfully!")
            
            # Analysis
            analysis_type = self.analysis_var.get()
            self.log(f"Performing analysis: {analysis_type}")
            
            if analysis_type in ['Vegetation Indices', 'All']:
                self.log("Computing vegetation indices...")
                indices = self.processor.compute_vegetation_indices()
                self.log(f"Computed: {list(indices.keys())}")
                
                # Show statistics
                for idx_name, idx_data in indices.items():
                    if hasattr(idx_data, 'values'):
                        values = idx_data.values.flatten()
                        values = values[~np.isnan(values)]
                        if len(values) > 0:
                            self.log(f"\n{idx_name}:")
                            self.log(f"  Mean: {np.mean(values):.4f}")
                            self.log(f"  Std:  {np.std(values):.4f}")
                            self.log(f"  Min:  {np.min(values):.4f}")
                            self.log(f"  Max:  {np.max(values):.4f}")
            
            if analysis_type in ['Quality Assessment', 'All']:
                self.log("Performing quality assessment...")
                from src.core.quality_analysis import QualityAnalyzer
                qa = QualityAnalyzer(self.processor)
                quality = qa.assess_radiometric_quality()
                self.log("Quality assessment complete")
                
            if analysis_type in ['Spectral Analysis', 'All']:
                self.log("Performing spectral analysis...")
                from src.core.spectral_analysis import SpectralAnalyzer
                sa = SpectralAnalyzer(self.processor)
                spectral = sa.extract_spectral_signatures()
                self.log("Spectral analysis complete")
            
            # Generate report
            self.log("Generating report...")
            self.processor.generate_report()
            
            # Complete
            self.log("\n" + "="*60)
            self.log("✓ PROCESSING COMPLETE!")
            self.log("="*60)
            self.status.config(text="Complete!")
            self.progress.config(text="")
            
            messagebox.showinfo("Success", "Processing completed successfully!\nCheck the output directory for results.")
            
        except Exception as e:
            self.log(f"\n✗ ERROR: {str(e)}")
            self.status.config(text="Error!")
            self.progress.config(text="")
            messagebox.showerror("Error", f"An error occurred:\n{str(e)}")
            
        self.root.update()

if __name__ == "__main__":
    root = tk.Tk()
    app = Sentinel2GUI(root)
    root.mainloop()
"@ | Out-File -FilePath tk_gui.py -Encoding utf8"


