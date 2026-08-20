"""
GeoFusionAI - Example Usage
"""

import numpy as np
from geofusionai import (
    QuantumAnomalyDetector,
    MultiSensorFusion,
    TemporalPredictor,
    LandscapeAnalyzer,
    GeoVisualizer,
    HybridChangeDetector,
    SpectralSignatureNet,
    TerrainGenerator
)

def main():
    print("="*60)
    print("GeoFusionAI - Novel Geospatial Intelligence")
    print("="*60)
    
    bands, h, w = 6, 100, 100
    data = np.random.randn(bands, h, w)
    data[0] += np.random.rand(h, w) * 0.5
    
    print("\n1. Quantum Anomaly Detection")
    detector = QuantumAnomalyDetector(n_qubits=4)
    detector.fit(data)
    anomaly_mask, anomaly_score = detector.detect(threshold=0.7)
    print(f"Anomalies detected: {np.sum(anomaly_mask)} pixels")
    print(detector.explain_anomalies())
    
    print("\n2. Multi-Sensor Fusion")
    sensors = {'sentinel': data, 'modis': np.random.randn(bands, 25, 25)}
    fusion = MultiSensorFusion()
    fused = fusion.fuse(sensors)
    print(f"Fused data shape: {fused.shape}")
    
    print("\n3. Temporal Prediction")
    time_series = [data + np.random.randn(*data.shape) * 0.1 * t for t in range(5)]
    predictor = TemporalPredictor(lookback=3, horizon=2)
    predictor.fit(time_series)
    predictions = predictor.predict(data)
    print(f"Generated {len(predictions)} predictions")
    
    print("\n4. Landscape Analysis")
    analyzer = LandscapeAnalyzer()
    description = analyzer.analyze(data)
    print(description)
    
    print("\n5. Terrain Generation")
    generator = TerrainGenerator(complexity=0.7)
    terrain = generator.generate((128, 128))
    print(f"Generated terrain: {terrain.shape}")
    
    print("\n6. AI Change Detection")
    X = np.random.randn(100, 10)
    y = np.random.randint(0, 2, 100)
    detector = HybridChangeDetector()
    detector.fit(X, y)
    print(detector.explain_prediction(X[:10]))
    
    print("\n7. Spectral Signature Network")
    ssn = SpectralSignatureNet(n_components=3)
    ssn.fit(data)
    classes = ssn.classify(data)
    print(f"Classification shape: {classes.shape}")
    
    print("\n8. 4D Visualization")
    visualizer = GeoVisualizer()
    fig = visualizer.create_4d_visualization(time_series[:4])
    print("4D visualization created!")
    
    print("\n" + "="*60)
    print("GeoFusionAI analysis complete!")
    print("="*60)

if __name__ == "__main__":
    main()
