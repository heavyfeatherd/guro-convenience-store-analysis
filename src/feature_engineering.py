"""Feature helpers for validated aggregate data."""
import pandas as pd

def add_composition_shares(frame: pd.DataFrame, *, value_columns: list[str], prefix: str="share_") -> pd.DataFrame:
    missing=sorted(set(value_columns)-set(frame.columns))
    if missing: raise KeyError(f"Missing value columns: {missing}")
    result=frame.copy(); values=result[value_columns].apply(pd.to_numeric,errors="coerce").clip(lower=0); total=values.sum(axis=1).replace(0,pd.NA)
    for col in value_columns: result[f"{prefix}{col}"]=values[col]/total
    return result

def safe_ratio(numerator: pd.Series, denominator: pd.Series) -> pd.Series:
    den=pd.to_numeric(denominator,errors="coerce").replace(0,pd.NA)
    return pd.to_numeric(numerator,errors="coerce")/den
