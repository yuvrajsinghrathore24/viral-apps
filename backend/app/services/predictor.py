import joblib
import numpy as np
import pandas as pd
import lightgbm as lgb
import catboost as cb
import xgboost as xgb
from pathlib import Path

# Paths
BASE_DIR = Path(__file__).resolve().parents[3]
ASSETS_DIR = BASE_DIR / "assets"
MODEL_DIR = ASSETS_DIR / "models"

# Weights proportional to base model AUC performance (highest gets more weight)
BASE_WEIGHTS = np.array([0.45, 0.25, 0.30])  # LightGBM, CatBoost, XGBoost

class ViralPredictor:
    _instances = {}

    def __new__(cls, platform: str = "gplay"):
        if platform not in cls._instances:
            instance = super().__new__(cls)
            instance._init_platform(platform)
            cls._instances[platform] = instance
        return cls._instances[platform]

    def _init_platform(self, platform: str):
        self.platform = platform
        print(f"Loading {platform} models and preprocessing assets...")
        
        # Load preprocessing
        prep_path = MODEL_DIR / f"preprocessing_{platform}.pkl"
        if not prep_path.exists():
            raise FileNotFoundError(f"Preprocessing file not found: {prep_path}")
        pre = joblib.load(prep_path)
        self.label_encoders = pre["label_encoders"]
        self.feature_names  = pre["feature_names"]
        self.cat_cols       = pre["cat_cols"]
        self.tier_labels    = pre["tier_labels"]

        # Load TF-IDF + SVD
        tfidf_path = MODEL_DIR / f"tfidf_svd_{platform}.pkl"
        if tfidf_path.exists():
            tfidf_svd    = joblib.load(tfidf_path)
            self.tfidf   = tfidf_svd["tfidf"]
            self.svd     = tfidf_svd["svd"]
        else:
            # Fallback if the tfidf_svd file is named slightly differently
            # e.g., tfidf_svd_gplay.pkl inside assets/models/
            # Or in assets/ (let's check parent as well)
            parent_tfidf = ASSETS_DIR / f"tfidf_svd_{platform}.pkl"
            if parent_tfidf.exists():
                tfidf_svd    = joblib.load(parent_tfidf)
                self.tfidf   = tfidf_svd["tfidf"]
                self.svd     = tfidf_svd["svd"]
            else:
                raise FileNotFoundError(f"TF-IDF/SVD file not found for platform: {platform}")

        # Load developer lookup table
        dev_lookup_path = MODEL_DIR / f"dev_lookup_{platform}.pkl"
        if dev_lookup_path.exists():
            dev_data = joblib.load(dev_lookup_path)
            self.dev_lookup = dev_data["lookup"]
            self.dev_global_mean = dev_data["global_mean"]
        else:
            self.dev_lookup = {}
            self.dev_global_mean = 0.0

        # Load base models
        lgbm_path = MODEL_DIR / f"lgbm_{platform}.txt"
        cb_path   = MODEL_DIR / f"catboost_{platform}.cbm"
        xgb_path  = MODEL_DIR / f"xgb_{platform}.json"

        if not lgbm_path.exists() or not cb_path.exists() or not xgb_path.exists():
            raise FileNotFoundError(f"One or more base models missing for platform: {platform}")

        self.lgbm = lgb.Booster(model_file=str(lgbm_path))
        
        self.cb = cb.CatBoostClassifier()
        self.cb.load_model(str(cb_path))
        
        self.xgb = xgb.Booster()
        self.xgb.load_model(str(xgb_path))

        # SHAP feature explanations (static from CSV)
        shap_path = ASSETS_DIR / f"shap_{platform}.csv"
        if shap_path.exists():
            shap_df = pd.read_csv(shap_path)
            self.shap_features = [
                {"feature": self._friendly_name(r.feature), "impact": round(r.mean_abs_shap, 3)}
                for _, r in shap_df.head(5).iterrows()
            ]
        else:
            self.shap_features = []

    @staticmethod
    def _friendly_name(col: str) -> str:
        mapping = {
            "Dev_OOF_MedianInstalls": "Developer Track Record",
            "Dev_OOF_MedianProxy":    "Developer Track Record",
            "Update_Lag_Days":        "Update Frequency",
            "Category":               "App Category",
            "Primary_Genre":          "App Category",
            "Log_Dev_App_Count":      "Developer Portfolio Size",
            "Dev_App_Count":          "Developer Portfolio Size",
            "Log_App_Age_Days":       "App Age",
            "Log_Size_MB":            "App Size",
            "Monetisation_Score":     "Monetisation Strategy",
            "Log_Days_Since_Update":  "Days Since Last Update",
        }
        return mapping.get(col, col.replace("_", " ").title())

    def predict(self, app_name: str, features: dict, developer_id: str = "") -> dict:
        # Clone features to avoid mutability side-effects
        feats = features.copy()

        # 1. Fill developer OOF pedigree using lookup table
        if self.platform == "gplay":
            feats["Dev_OOF_MedianInstalls"] = self.dev_lookup.get(developer_id, self.dev_global_mean)
        else:
            feats["Dev_OOF_MedianProxy"] = self.dev_lookup.get(developer_id, self.dev_global_mean)

        # 2. App name -> TF-IDF -> TruncatedSVD embeddings (10 dimensions)
        sparse  = self.tfidf.transform([app_name])
        svd_emb = self.svd.transform(sparse)
        for i in range(10):
            feats[f"Name_SVD_{i}"] = svd_emb[0, i]

        # 3. Label-encode categorical columns
        for col in self.cat_cols:
            if col in feats:
                val = feats[col]
                if col in self.label_encoders:
                    le = self.label_encoders[col]
                    # Map to code; if unknown, fallback to first class or 0
                    if val in le.classes_:
                        # Find the index of the class
                        feats[col] = int(np.where(le.classes_ == val)[0][0])
                    else:
                        feats[col] = 0
                else:
                    feats[col] = 0

        # 4. Build feature vector in the precise order expected by models
        X = np.array([[feats.get(f, 0) for f in self.feature_names]])

        # 5. Run three base models in parallel (or sequentially)
        lgbm_prob = self.lgbm.predict(X)                         # (1, 4)
        cb_prob   = self.cb.predict_proba(X)                     # (1, 4)
        xgb_prob  = self.xgb.predict(xgb.DMatrix(X))            # (1, 4)

        # Ensure probabilities are 1D array of size 4
        p_lgb = lgbm_prob[0]
        p_cb  = cb_prob[0]
        p_xgb = xgb_prob[0]

        # 6. Weighted average of predictions (surrogate for the missing PyTorch meta-model)
        avg = (
            BASE_WEIGHTS[0] * p_lgb +
            BASE_WEIGHTS[1] * p_cb  +
            BASE_WEIGHTS[2] * p_xgb
        )

        tier = int(np.argmax(avg))
        confidence = round(float(np.max(avg)) * 100, 1)

        # Mapping for output
        tier_label_map = {0: "<100K", 1: "100K–1M", 2: "1M–10M", 3: "10M+"}

        return {
            "tier":             tier,
            "tier_label":       tier_label_map[tier],
            "will_hit_1m":      tier >= 2,
            "confidence":       confidence,
            "tier_probabilities": {
                tier_label_map[i]: round(float(avg[i]) * 100, 1) for i in range(4)
            },
            "top_features":     self.shap_features,
            "model_version":    f"v1.0-{self.platform}-averaging",
        }
