"""Schema-agnostic utilities. Validate source-specific fields before use."""
from __future__ import annotations
from pathlib import Path
from typing import Iterable
from zipfile import ZipFile
import pandas as pd

def read_table(path: str | Path, *, encoding: str | None = None) -> pd.DataFrame:
    path=Path(path); suffix=path.suffix.lower()
    if suffix == ".zip":
        with ZipFile(path) as archive:
            members=[name for name in archive.namelist() if name.lower().endswith((".csv",".tsv"))]
            if len(members) != 1:
                raise ValueError(f"Expected one CSV/TSV in {path}, found {members}")
            member=members[0]
            delimiter="\t" if member.lower().endswith(".tsv") else ","
            return pd.read_csv(archive.open(member), sep=delimiter, encoding=encoding or "cp949")
    if suffix in {".parquet",".pq"}: return pd.read_parquet(path)
    if suffix in {".xlsx",".xls"}: return pd.read_excel(path)
    if suffix==".tsv": return pd.read_csv(path,sep="\t",encoding=encoding or "utf-8")
    if suffix in {".csv",".txt"}: return pd.read_csv(path,encoding=encoding or "utf-8")
    raise ValueError(f"Unsupported file type: {suffix}")

def require_columns(frame: pd.DataFrame, columns: Iterable[str]) -> None:
    missing=sorted(set(columns)-set(frame.columns))
    if missing: raise KeyError(f"Missing columns: {missing}; available: {list(frame.columns)}")

def normalize_text_columns(frame: pd.DataFrame, columns: Iterable[str]) -> pd.DataFrame:
    result=frame.copy(); require_columns(result,columns)
    for col in columns: result[col]=result[col].astype("string").str.strip()
    return result

def quality_summary(frame: pd.DataFrame) -> pd.DataFrame:
    return pd.DataFrame({"dtype":frame.dtypes.astype(str),"null_count":frame.isna().sum(),"null_rate":frame.isna().mean() if len(frame) else 0.0,"n_unique":frame.nunique(dropna=True)}).rename_axis("column").reset_index()


def read_area_crosswalk(boundary_zip: str | Path, *, district_code: str) -> pd.DataFrame:
    """Read district and area attributes from the DBF in Seoul's boundary ZIP.

    The DBF text encoding comes from the sibling CPG file (currently UTF-8).
    This attribute crosswalk is not a substitute for validating boundary vintages.
    """
    import struct
    from zipfile import ZipFile
    with ZipFile(boundary_zip) as archive:
        dbf_names=[name for name in archive.namelist() if name.lower().endswith('.dbf')]
        if len(dbf_names) != 1:
            raise ValueError(f"Expected one DBF file in {boundary_zip}, found {dbf_names}")
        dbf=archive.read(dbf_names[0])
        cpg_names=[name for name in archive.namelist() if name.lower().endswith('.cpg')]
        encoding=archive.read(cpg_names[0]).decode('ascii','ignore').strip() if cpg_names else 'cp949'
    record_count=struct.unpack('<I',dbf[4:8])[0]
    header_length=struct.unpack('<H',dbf[8:10])[0]
    record_length=struct.unpack('<H',dbf[10:12])[0]
    fields=[]; offset=32
    while dbf[offset] != 0x0d:
        descriptor=dbf[offset:offset+32]
        name=descriptor[:11].split(b'\0')[0].decode('ascii','ignore')
        fields.append((name,descriptor[16]))
        offset+=32
    selected=[]
    for index in range(record_count):
        record=dbf[header_length+index*record_length:header_length+(index+1)*record_length]
        if not record or record[0] == 0x2a:
            continue
        position=1; row={}
        for name,width in fields:
            row[name]=record[position:position+width].decode(encoding,'replace').strip()
            position+=width
        if row.get('SIGNGU_CD') == str(district_code):
            selected.append(row)
    columns=['TRDAR_CD','TRDAR_SE_C','TRDAR_SE_1','TRDAR_CD_N','SIGNGU_CD','ADSTRD_CD','ADSTRD_CD_']
    frame=pd.DataFrame(selected)
    if frame.empty:
        raise ValueError(f"No areas found for district code {district_code}")
    require_columns(frame,columns)
    return frame[columns].copy()
