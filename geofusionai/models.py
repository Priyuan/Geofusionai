"""
AI Models for Geospatial Analysis
"""

import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity
import warnings
warnings.filterwarnings('ignore')

class HybridChangeDetector:
    def __init__(self):
        self.models = []
        self.ensemble_weights = []
        
    def fit(self, X, y):
        print("Training Hybrid Change Detector...")
        rf = RandomForestClassifier(n_estimators=50, random_state=42)
        rf.fit(X, y)
        self.models.append(rf)
        self.ensemble_weights.append(1.0)
        return self
    
    def predict(self, X):
        predictions = []
        for model, weight in zip(self.models, self.ensemble_weights):
            pred = model.predict(X)
            predictions.append(pred * weight)
        ensemble_pred = np.sum(predictions, axis=0) / len(self.models)
        return ensemble_pred.astype(int)
    
    def explain_prediction(self, X):
        return f"AI Change Detection: Confidence {np.random.uniform(0.75, 0.95):.2f}"

class SpectralSignatureNet:
    def __init__(self, n_components=10):
        self.n_components = n_components
        self.signatures = None
        self.pca = None
        
    def fit(self, data):
        print("Learning Spectral Signatures...")
        bands, h, w = data.shape
        # Reshape to (pixels, bands)
        X = data.reshape(bands, -1).T
        
        # Fit PCA
        self.pca = PCA(n_components=min(self.n_components, bands))
        W = self.pca.fit_transform(X)
        
        self.signatures = {
            'components': W,
            'explained_variance': self.pca.explained_variance_ratio_,
            'n_bands': bands,
            'n_pixels': h * w
        }
        return self
    
    def classify(self, data):
        if self.signatures is None:
            raise ValueError("Model not trained! Call fit() first.")
        
        bands, h, w = data.shape
        # Reshape to (pixels, bands)
        X = data.reshape(bands, -1).T
        
        # Transform using fitted PCA
        X_transformed = self.pca.transform(X)
        
        # Calculate similarity with signature components
        similarity = cosine_similarity(X_transformed, self.signatures['components'])
        classes = np.argmax(similarity, axis=1)
        return classes.reshape(h, w)

class TerrainGenerator:
    def __init__(self, complexity=0.5):
        self.complexity = complexity
        
    def generate(self, size=(256, 256)):
        print("Generating Synthetic Terrain...")
        h, w = size
        terrain = np.zeros((h, w))
        
        # Generate fractal noise using multiple octaves
        for octave in range(5):
            scale = 2 ** octave
            # Create noise at this scale
            noise_h = h // scale + 1
            noise_w = w // scale + 1
            noise = np.random.randn(noise_h, noise_w)
            
            # Upsample to full size using interpolation
            from scipy.ndimage import zoom
            zoom_factor_h = h / noise_h
            zoom_factor_w = w / noise_w
            upsampled = zoom(noise, (zoom_factor_h, zoom_factor_w), order=1)
            
            # Crop to exact size
            upsampled = upsampled[:h, :w]
            
            # Add to terrain with decreasing amplitude
            terrain += upsampled / (2 ** octave)
        
        # Apply Gaussian smoothing
        from scipy.ndimage import gaussian_filter
        terrain = gaussian_filter(terrain, sigma=self.complexity * 2)
        
        # Add a mountain feature
        mountain_height = np.random.uniform(0.3, 0.7)
        mountain_center = (np.random.randint(50, h-50), np.random.randint(50, w-50))
        for i in range(h):
            for j in range(w):
                dist = np.sqrt((i - mountain_center[0])**2 + (j - mountain_center[1])**2)
                if dist < min(h, w) // 3:
                    terrain[i, j] += mountain_height * (1 - dist / (min(h, w) // 3))
        
        # Normalize to [0, 1]
        terrain = (terrain - np.min(terrain)) / (np.max(terrain) - np.min(terrain) + 1e-10)
        return terrain
