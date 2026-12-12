"""Only load the trusted model distributed with this repository."""
import pickle

from app.config import ROOT


class PriorityClassifier:
    def __init__(self):
        with (ROOT / "artifacts" / "priority_model.pkl").open("rb") as stream:
            self.pipeline = pickle.load(stream)

    def predict(self, text):
        probabilities = self.pipeline.predict_proba([text])[0]
        index = probabilities.argmax()
        return {"priority": str(self.pipeline.classes_[index]), "confidence": round(float(probabilities[index]), 4)}
