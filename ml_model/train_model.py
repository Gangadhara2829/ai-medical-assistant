import os
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.ensemble import RandomForestClassifier
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score
import joblib

# Set paths
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DATA_PATH = os.path.join(BASE_DIR, "symptoms_dataset.csv")
MODELS_DIR = os.path.join(BASE_DIR, "trained_models")
os.makedirs(MODELS_DIR, exist_ok=True)

# List of symptoms (10 inputs)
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

# Disease list
DISEASES = [
    "Influenza (Flu)",
    "Common Cold",
    "COVID-19",
    "Food Poisoning",
    "Migraine",
    "GERD (Acid Reflux)",
    "Bronchitis",
    "Pneumonia",
    "Gastroenteritis",
    "Heart Attack"
]

# Define base symptom profiles for each disease
# Formatted as a dictionary mapping: Disease -> (list of active symptoms, likelihood weights)
DISEASE_PROFILES = {
    "Influenza (Flu)": {"active": ["fever", "cough", "headache", "fatigue", "body_pain", "sore_throat"], "noise_prob": 0.15},
    "Common Cold": {"active": ["cough", "sore_throat", "fatigue", "headache"], "noise_prob": 0.1},
    "COVID-19": {"active": ["fever", "cough", "fatigue", "breathing_difficulty", "body_pain", "sore_throat"], "noise_prob": 0.15},
    "Food Poisoning": {"active": ["vomiting", "stomach_pain", "fatigue"], "noise_prob": 0.1},
    "Migraine": {"active": ["headache", "vomiting", "fatigue"], "noise_prob": 0.1},
    "GERD (Acid Reflux)": {"active": ["chest_pain", "stomach_pain"], "noise_prob": 0.15},
    "Bronchitis": {"active": ["cough", "breathing_difficulty", "fatigue"], "noise_prob": 0.15},
    "Pneumonia": {"active": ["fever", "cough", "breathing_difficulty", "chest_pain", "fatigue"], "noise_prob": 0.15},
    "Gastroenteritis": {"active": ["stomach_pain", "vomiting", "fatigue"], "noise_prob": 0.1},
    "Heart Attack": {"active": ["chest_pain", "breathing_difficulty", "fatigue"], "noise_prob": 0.05} # highly dangerous, specific profile
}

def generate_synthetic_data(num_samples=1500):
    """Generates synthetic symptom data based on disease profiles."""
    np.random.seed(42)
    data = []
    
    for _ in range(num_samples):
        # Pick a disease at random
        disease = np.random.choice(DISEASES)
        profile = DISEASE_PROFILES[disease]
        
        row = {}
        for symptom in SYMPTOMS:
            # If symptom belongs to the disease profile, give it high probability of being 1.
            # Otherwise, give it low probability (noise).
            if symptom in profile["active"]:
                row[symptom] = 1 if np.random.rand() > profile["noise_prob"] else 0
            else:
                row[symptom] = 1 if np.random.rand() < 0.10 else 0 # 10% chance of random extra symptom
        
        row["disease"] = disease
        data.append(row)
        
    df = pd.DataFrame(data)
    df.to_csv(DATA_PATH, index=False)
    print(f"Generated synthetic dataset with {num_samples} records at: {DATA_PATH}")
    return df

def train_and_save_models():
    """Trains Logistic Regression, Random Forest, and Decision Tree on synthetic dataset and saves them."""
    if not os.path.exists(DATA_PATH):
        df = generate_synthetic_data()
    else:
        df = pd.read_csv(DATA_PATH)
        
    X = df[SYMPTOMS]
    y = df["disease"]
    
    # Split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    
    # Init Models
    models = {
        "logistic_regression": LogisticRegression(max_iter=500),
        "random_forest": RandomForestClassifier(n_estimators=100, random_state=42),
        "decision_tree": DecisionTreeClassifier(random_state=42)
    }
    
    results = {}
    for name, model in models.items():
        model.fit(X_train, y_train)
        predictions = model.predict(X_test)
        acc = accuracy_score(y_test, predictions)
        results[name] = acc
        print(f"Model: {name} | Accuracy: {acc:.4f}")
        
        # Save model
        model_path = os.path.join(MODELS_DIR, f"{name}.joblib")
        joblib.dump(model, model_path)
        print(f"Saved {name} model to {model_path}")
        
    # Write summary info file
    summary_path = os.path.join(MODELS_DIR, "model_summary.txt")
    with open(summary_path, "w") as f:
        f.write("Model Evaluation Summary\n")
        f.write("========================\n")
        for name, acc in results.items():
            f.write(f"{name}: {acc * 100:.2f}%\n")
    print(f"Saved model summary details to {summary_path}")

if __name__ == "__main__":
    train_and_save_models()
