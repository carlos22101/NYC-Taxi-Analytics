"""
models/train.py
Entrena los modelos de regresión y clasificación sobre el warehouse.
Uso: python models/train.py
"""

import duckdb
import pandas as pd
import numpy as np
import pickle
from pathlib import Path

from sklearn.model_selection import train_test_split, cross_val_score, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.linear_model import Ridge, RidgeCV
from sklearn.tree import DecisionTreeClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (
    mean_squared_error, mean_absolute_error, r2_score,
    classification_report, roc_auc_score, confusion_matrix
)

DB_PATH    = Path(__file__).parent.parent / "warehouse.duckdb"
MODELS_DIR = Path(__file__).parent / "saved"
MODELS_DIR.mkdir(exist_ok=True)

print("=== Entrenando modelos NYC Taxi ===")

# ── 1. Cargar datos desde warehouse ──────────────────────────────────────────
con = duckdb.connect(str(DB_PATH), read_only=True)
df = con.execute("SELECT * FROM v_trips").df()
con.close()
print(f"Datos cargados: {len(df):,} filas, {df.shape[1]} columnas")

# ── 2. Features ───────────────────────────────────────────────────────────────
NUM_FEATURES = ['trip_distance', 'passenger_count', 'trip_duration_min', 'pickup_hour']
CAT_FEATURES = ['pickup_borough', 'dropoff_borough', 'time_of_day', 'day_of_week', 'payment_desc']

TARGET_REG = 'fare_amount'
TARGET_CLF = 'high_fare'

df_model = df[NUM_FEATURES + CAT_FEATURES + [TARGET_REG, TARGET_CLF]].dropna()
print(f"Filas para modelado: {len(df_model):,}")

# ── 3. Preprocessor ───────────────────────────────────────────────────────────
preprocessor = ColumnTransformer(transformers=[
    ('num', StandardScaler(), NUM_FEATURES),
    ('cat', OneHotEncoder(drop='first', sparse_output=False, handle_unknown='ignore'), CAT_FEATURES)
])

# ── 4. REGRESIÓN — predecir fare_amount ───────────────────────────────────────
print("\n--- REGRESIÓN: fare_amount ---")
X_reg = df_model[NUM_FEATURES + CAT_FEATURES]
y_reg = df_model[TARGET_REG]

X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(
    X_reg, y_reg, test_size=0.2, random_state=42
)

# RidgeCV para elegir alpha
alphas = [0.01, 0.1, 1, 10, 50, 100, 500, 1000]
pipe_ridgecv = Pipeline([('pre', preprocessor), ('model', RidgeCV(alphas=alphas, cv=5))])
pipe_ridgecv.fit(X_train_r, y_train_r)
best_alpha = pipe_ridgecv.named_steps['model'].alpha_
print(f"Alpha óptimo: {best_alpha}")

# Pipeline final
pipe_ridge = Pipeline([
    ('pre', ColumnTransformer(transformers=[
        ('num', StandardScaler(), NUM_FEATURES),
        ('cat', OneHotEncoder(drop='first', sparse_output=False, handle_unknown='ignore'), CAT_FEATURES)
    ])),
    ('model', Ridge(alpha=best_alpha))
])

# CV-5
cv_r2   = cross_val_score(pipe_ridge, X_train_r, y_train_r, cv=5, scoring='r2')
cv_rmse = np.sqrt(-cross_val_score(pipe_ridge, X_train_r, y_train_r,
                                    cv=5, scoring='neg_mean_squared_error'))
print(f"R² CV-5:   {cv_r2.mean():.4f} ± {cv_r2.std():.4f}")
print(f"RMSE CV-5: ${cv_rmse.mean():.2f} ± ${cv_rmse.std():.2f}")

# Entrenar final y evaluar
pipe_ridge.fit(X_train_r, y_train_r)
y_pred_r = pipe_ridge.predict(X_test_r)
rmse = np.sqrt(mean_squared_error(y_test_r, y_pred_r))
mae  = mean_absolute_error(y_test_r, y_pred_r)
r2   = r2_score(y_test_r, y_pred_r)
print(f"Test — RMSE: ${rmse:.2f} | MAE: ${mae:.2f} | R²: {r2:.4f}")

# Guardar
reg_metadata = {
    'model': pipe_ridge,
    'features_num': NUM_FEATURES,
    'features_cat': CAT_FEATURES,
    'target': TARGET_REG,
    'alpha': best_alpha,
    'metrics': {'rmse': rmse, 'mae': mae, 'r2': r2,
                'cv_r2_mean': cv_r2.mean(), 'cv_r2_std': cv_r2.std(),
                'cv_rmse_mean': cv_rmse.mean(), 'cv_rmse_std': cv_rmse.std()},
    'fare_range': {'min': float(y_reg.min()), 'max': float(y_reg.max()),
                   'mean': float(y_reg.mean())}
}
with open(MODELS_DIR / "regression_model.pkl", "wb") as f:
    pickle.dump(reg_metadata, f)
print("Modelo de regresión guardado ✅")

# ── 5. CLASIFICACIÓN — predecir tip_generous ──────────────────────────────────
print("\n--- CLASIFICACIÓN: tip_generous ---")

# Todos los viajes para clasificación
df_clf = df_model.copy()
print(f"Filas para clasificación: {len(df_clf):,}")
print(f"Tarifa alta (>=15): {df_clf[TARGET_CLF].mean()*100:.1f}%")

X_clf = df_clf[NUM_FEATURES + CAT_FEATURES]
y_clf = df_clf[TARGET_CLF]

X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
    X_clf, y_clf, test_size=0.2, random_state=42, stratify=y_clf
)

skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)

# Modelo A: Árbol de Decisión
print("\nModelo A: Árbol de Decisión")
pipe_tree = Pipeline([
    ('pre', ColumnTransformer(transformers=[
        ('num', StandardScaler(), NUM_FEATURES),
        ('cat', OneHotEncoder(drop='first', sparse_output=False, handle_unknown='ignore'), CAT_FEATURES)
    ])),
    ('model', DecisionTreeClassifier(max_depth=6, random_state=42, criterion='gini'))
])
cv_f1_tree  = cross_val_score(pipe_tree, X_train_c, y_train_c, cv=skf, scoring='f1')
cv_auc_tree = cross_val_score(pipe_tree, X_train_c, y_train_c, cv=skf, scoring='roc_auc')
pipe_tree.fit(X_train_c, y_train_c)
y_pred_tree = pipe_tree.predict(X_test_c)
y_prob_tree = pipe_tree.predict_proba(X_test_c)[:, 1]
auc_tree    = roc_auc_score(y_test_c, y_prob_tree)
print(f"F1 CV:  {cv_f1_tree.mean():.4f} ± {cv_f1_tree.std():.4f}")
print(f"AUC CV: {cv_auc_tree.mean():.4f} ± {cv_auc_tree.std():.4f}")
print(f"AUC Test: {auc_tree:.4f}")

# Modelo B: Regresión Logística
print("\nModelo B: Regresión Logística")
pipe_lr = Pipeline([
    ('pre', ColumnTransformer(transformers=[
        ('num', StandardScaler(), NUM_FEATURES),
        ('cat', OneHotEncoder(drop='first', sparse_output=False, handle_unknown='ignore'), CAT_FEATURES)
    ])),
    ('model', LogisticRegression(max_iter=1000, random_state=42, C=1.0))
])
cv_f1_lr  = cross_val_score(pipe_lr, X_train_c, y_train_c, cv=skf, scoring='f1')
cv_auc_lr = cross_val_score(pipe_lr, X_train_c, y_train_c, cv=skf, scoring='roc_auc')
pipe_lr.fit(X_train_c, y_train_c)
y_pred_lr = pipe_lr.predict(X_test_c)
y_prob_lr = pipe_lr.predict_proba(X_test_c)[:, 1]
auc_lr    = roc_auc_score(y_test_c, y_prob_lr)
print(f"F1 CV:  {cv_f1_lr.mean():.4f} ± {cv_f1_lr.std():.4f}")
print(f"AUC CV: {cv_auc_lr.mean():.4f} ± {cv_auc_lr.std():.4f}")
print(f"AUC Test: {auc_lr:.4f}")

# Guardar ambos modelos
clf_metadata = {
    'model_tree': pipe_tree,
    'model_lr':   pipe_lr,
    'features_num': NUM_FEATURES,
    'features_cat': CAT_FEATURES,
    'target': TARGET_CLF,
    'metrics': {
        'tree': {'f1_cv': cv_f1_tree.mean(), 'auc_cv': cv_auc_tree.mean(), 'auc_test': auc_tree},
        'lr':   {'f1_cv': cv_f1_lr.mean(),   'auc_cv': cv_auc_lr.mean(),   'auc_test': auc_lr}
    }
}
with open(MODELS_DIR / "classification_model.pkl", "wb") as f:
    pickle.dump(clf_metadata, f)
print("\nModelos de clasificación guardados ✅")
print("\n=== Entrenamiento completo ===")
