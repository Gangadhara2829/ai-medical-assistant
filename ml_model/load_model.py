import os
import numpy as np
import joblib

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MODELS_DIR = os.path.join(BASE_DIR, "trained_models")
MODEL_PATH = os.path.join(MODELS_DIR, "random_forest.joblib")

# List of symptoms (Must match training order)
SYMPTOMS = [
    "fever",
    "cough",
    "headache",
    "fatigue",
    "vomiting",
    "chest_pain",
    "body_pain",
    "sore_throat",
    "breathing_difficulty",
    "stomach_pain"
]

def ensure_model_exists():
    """Ensures the ML model is trained and saved. If not, runs the training script."""
    if not os.path.exists(MODEL_PATH):
        print("Model file not found. Running training script to generate models...")
        from ml_model.train_model import train_and_save_models
        train_and_save_models()

def predict_disease(symptoms_dict):
    """
    Predicts top 3 diseases based on symptoms dictionary.
    
    symptoms_dict: dict of {symptom_name: 0 or 1}
    Returns list of dicts: [{'disease': 'Name', 'confidence': 85.5}, ...]
    """
    ensure_model_exists()
    
    # Load Random Forest model (best performing ensemble model by default)
    try:
        model = joblib.load(MODEL_PATH)
    except Exception as e:
        print(f"Error loading model: {e}. Re-training model...")
        from ml_model.train_model import train_and_save_models
        train_and_save_models()
        model = joblib.load(MODEL_PATH)
        
    # Prepare input array in proper order
    input_features = []
    for symptom in SYMPTOMS:
        val = symptoms_dict.get(symptom, 0)
        # Ensure it is numeric 1 or 0
        try:
            val = int(val)
            val = 1 if val > 0 else 0
        except:
            val = 0
        input_features.append(val)
        
    # Model predict_proba expects 2D array
    features_arr = np.array([input_features])
    
    # Get probabilities
    probabilities = model.predict_proba(features_arr)[0]
    classes = model.classes_
    
    # Pair classes and probabilities
    pred_pairs = []
    for cls, prob in zip(classes, probabilities):
        pred_pairs.append({
            "disease": cls,
            "confidence": round(float(prob) * 100, 2)
        })
        
    # Sort by confidence descending
    pred_pairs = sorted(pred_pairs, key=lambda x: x["confidence"], reverse=True)
    
    # Return top 3 predictions
    return pred_pairs[:3]
