"""
api/routers/predict.py
Endpoints de inferencia ML en vivo.
"""

import pickle
import numpy as np
import pandas as pd
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from pathlib import Path

router     = APIRouter()
MODELS_DIR = Path(__file__).parent.parent.parent / "models" / "saved"

# Cargar modelos al arrancar
def load_models():
    reg_path = MODELS_DIR / "regression_model.pkl"
    clf_path = MODELS_DIR / "classification_model.pkl"
    if not reg_path.exists() or not clf_path.exists():
        return None, None
    with open(reg_path, "rb") as f:
        reg = pickle.load(f)
    with open(clf_path, "rb") as f:
        clf = pickle.load(f)
    return reg, clf

reg_meta, clf_meta = load_models()

# ── Schemas de entrada ────────────────────────────────────────────────────────
class TripInput(BaseModel):
    trip_distance:     float
    passenger_count:   int
    trip_duration_min: float
    pickup_hour:       int
    pickup_borough:    str
    dropoff_borough:   str
    time_of_day:       str
    day_of_week:       str
    payment_desc:      str = "Credit card"

# ── Helpers ────────────────────────────────────────────────────────────────────
def input_to_df(trip: TripInput) -> pd.DataFrame:
    return pd.DataFrame([{
        'trip_distance':     trip.trip_distance,
        'passenger_count':   trip.passenger_count,
        'trip_duration_min': trip.trip_duration_min,
        'pickup_hour':       trip.pickup_hour,
        'pickup_borough':    trip.pickup_borough,
        'dropoff_borough':   trip.dropoff_borough,
        'time_of_day':       trip.time_of_day,
        'day_of_week':       trip.day_of_week,
        'payment_desc':      trip.payment_desc,
    }])

# ── Endpoints ─────────────────────────────────────────────────────────────────
@router.get("/status")
def model_status():
    """Estado de los modelos cargados."""
    if reg_meta is None:
        return {"status": "models_not_found",
                "message": "Ejecuta: python models/train.py"}
    return {
        "status": "ready",
        "regression": {
            "alpha":     reg_meta['alpha'],
            "r2_test":   round(reg_meta['metrics']['r2'], 4),
            "rmse_test": round(reg_meta['metrics']['rmse'], 2),
        },
        "classification": {
            "tree_auc": round(clf_meta['metrics']['tree']['auc_test'], 4),
            "lr_auc":   round(clf_meta['metrics']['lr']['auc_test'],   4),
        }
    }

@router.post("/fare")
def predict_fare(trip: TripInput):
    """Predice el fare_amount de un viaje (regresión Ridge)."""
    if reg_meta is None:
        raise HTTPException(503, "Modelos no cargados. Ejecuta: python models/train.py")
    df = input_to_df(trip)
    fare = float(reg_meta['model'].predict(df)[0])
    fare = max(2.5, round(fare, 2))
    return {
        "predicted_fare": fare,
        "model":          "Ridge Regression",
        "alpha":          reg_meta['alpha'],
        "r2_test":        round(reg_meta['metrics']['r2'], 4),
        "rmse_test":      round(reg_meta['metrics']['rmse'], 2),
    }

@router.post("/tip")
def predict_tip(trip: TripInput):
    """Predice si la propina será generosa (>= 20%) — dos modelos comparados."""
    if clf_meta is None:
        raise HTTPException(503, "Modelos no cargados. Ejecuta: python models/train.py")
    df = input_to_df(trip)

    # Árbol
    prob_tree  = float(clf_meta['model_tree'].predict_proba(df)[0][1])
    pred_tree  = int(prob_tree >= 0.5)

    # Logística
    prob_lr    = float(clf_meta['model_lr'].predict_proba(df)[0][1])
    pred_lr    = int(prob_lr >= 0.5)

    return {
        "decision_tree": {
            "prediction":    pred_tree,
            "probability":   round(prob_tree, 4),
            "label":         "Generosa" if pred_tree == 1 else "No generosa",
            "auc_test":      round(clf_meta['metrics']['tree']['auc_test'], 4),
        },
        "logistic_regression": {
            "prediction":    pred_lr,
            "probability":   round(prob_lr, 4),
            "label":         "Generosa" if pred_lr == 1 else "No generosa",
            "auc_test":      round(clf_meta['metrics']['lr']['auc_test'], 4),
        },
        "consensus": "Generosa" if (pred_tree + pred_lr) >= 1 else "No generosa"
    }

@router.get("/metrics")
def model_metrics():
    """Métricas completas de ambos modelos para mostrar en el frontend."""
    if reg_meta is None:
        raise HTTPException(503, "Modelos no cargados")
    return {
        "regression": {
            "name":       "Ridge Regression",
            "target":     "fare_amount",
            "alpha":      reg_meta['alpha'],
            "r2_cv":      round(reg_meta['metrics']['cv_r2_mean'], 4),
            "r2_cv_std":  round(reg_meta['metrics']['cv_r2_std'],  4),
            "r2_test":    round(reg_meta['metrics']['r2'],         4),
            "rmse_cv":    round(reg_meta['metrics']['cv_rmse_mean'],2),
            "rmse_test":  round(reg_meta['metrics']['rmse'],        2),
            "mae_test":   round(reg_meta['metrics']['mae'],         2),
            "fare_range": reg_meta['fare_range'],
        },
        "classification": {
            "tree": {
                "name":    "Árbol de Decisión",
                "f1_cv":   round(clf_meta['metrics']['tree']['f1_cv'],  4),
                "auc_cv":  round(clf_meta['metrics']['tree']['auc_cv'], 4),
                "auc_test":round(clf_meta['metrics']['tree']['auc_test'],4),
            },
            "lr": {
                "name":    "Regresión Logística",
                "f1_cv":   round(clf_meta['metrics']['lr']['f1_cv'],    4),
                "auc_cv":  round(clf_meta['metrics']['lr']['auc_cv'],   4),
                "auc_test":round(clf_meta['metrics']['lr']['auc_test'],  4),
            }
        }
    }
