"""Exploratory clustering for validated numeric area-level features."""
from dataclasses import dataclass
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.impute import SimpleImputer
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

@dataclass
class SegmentationResult:
    labels: pd.Series
    model: object
    feature_columns: list[str]

def fit_kmeans(frame: pd.DataFrame, feature_columns: list[str], *, n_clusters: int=4, random_state: int=42) -> SegmentationResult:
    if not feature_columns: raise ValueError("Provide validated numeric feature columns.")
    missing=sorted(set(feature_columns)-set(frame.columns))
    if missing: raise KeyError(f"Missing features: {missing}")
    if n_clusters<2 or len(frame)<n_clusters: raise ValueError("Need n_clusters >= 2 and at least that many rows.")
    X=frame[feature_columns].apply(pd.to_numeric,errors="coerce"); keep=~X.isna().all(axis=1); Xfit=X.loc[keep]
    if len(Xfit)<n_clusters: raise ValueError("Too few rows with any observed feature.")
    model=make_pipeline(SimpleImputer(strategy="median"),StandardScaler(),KMeans(n_clusters=n_clusters,random_state=random_state,n_init="auto"))
    fitted=model.fit_predict(Xfit); labels=pd.Series(pd.NA,index=frame.index,dtype="Int64",name="segment"); labels.loc[Xfit.index]=fitted
    return SegmentationResult(labels,model,feature_columns)

def profile_segments(frame: pd.DataFrame, labels: pd.Series, feature_columns: list[str]) -> pd.DataFrame:
    aligned=frame.loc[labels.index,feature_columns].apply(pd.to_numeric,errors="coerce").copy(); aligned["segment"]=labels
    return aligned.groupby("segment",dropna=True).agg(["mean","median","count"])
