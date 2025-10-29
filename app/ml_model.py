import random
import pickle
from pathlib import Path
from typing import List

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline


RULES = {
    "rent": ["rent", "landlord", "lease"],
    "groceries": ["supermarket", "grocer", "groceries", "bigbasket", "kroger"],
    "dining": ["restaurant", "cafe", "mcdonald", "domino", "burger"],
    "transport": ["uber", "ola", "taxi", "fuel", "petrol", "bus", "train", "metro"],
    "utilities": ["utility", "electric", "water", "gas bill", "phone bill", "vodafone", "jio"],
    "salary": ["salary", "payroll", "credited"],
    "entertainment": ["netflix", "amazon prime", "movie", "cinema"],
    "shopping": ["amazon", "shop", "myntra", "store", "shopping"],
    "health": ["hospital", "clinic", "pharmacy", "medical"],
    "taxes": ["tax", "gst", "itr"],
}


class Categorizer:
    def __init__(self, model_path: str = "model.pkl"):
        self.model_path = Path(model_path)
        self.pipeline = None
        if self.model_path.exists():
            try:
                with open(self.model_path, "rb") as f:
                    self.pipeline = pickle.load(f)
            except Exception:
                self.pipeline = None

    def rule_categorize(self, text: str) -> List[str]:
        text_l = text.lower()
        hits = []
        for cat, keywords in RULES.items():
            for kw in keywords:
                if kw in text_l:
                    hits.append(cat)
                    break
        return hits

    def train(self):
        # Build synthetic dataset
        X = []
        y = []
        for cat, keywords in RULES.items():
            for i in range(40):
                kw = random.choice(keywords)
                # create simple synthetic sentences
                sent = f"Payment to {kw} for {cat}"
                X.append(sent)
                y.append(cat)

        # add some mixed/negative examples
        for i in range(50):
            s = random.choice(["grocery shopping at supermarket", "salary credited", "uber ride to office", "netflix subscription"])
            X.append(s)
            # pick class from rules via rule_categorize
            cats = self.rule_categorize(s)
            y.append(cats[0] if cats else "shopping")

        vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=500)
        classifier = RandomForestClassifier(n_estimators=50, random_state=42)
        pipeline = Pipeline([("tfidf", vectorizer), ("rf", classifier)])

        pipeline.fit(X, y)
        self.pipeline = pipeline
        with open(self.model_path, "wb") as f:
            pickle.dump(self.pipeline, f)
        return {"status": "trained", "classes": list(set(y))}

    def predict(self, text: str) -> str:
        # rule-first
        hits = self.rule_categorize(text)
        if hits:
            return hits[0]

        if self.pipeline is None:
            return "uncategorized"

        pred = self.pipeline.predict([text])[0]
        return pred


# module-level singleton
_CAT = Categorizer()


def categorize_text(text: str) -> str:
    return _CAT.predict(text)


def train_model() -> dict:
    return _CAT.train()
