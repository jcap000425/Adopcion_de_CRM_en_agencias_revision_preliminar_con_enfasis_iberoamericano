# -*- coding: utf-8 -*-
"""
Etapa 0 (deduplicación) y Etapa 1 (cribado por reglas explícitas sobre título/resumen/palabras clave).
Entrada : 03_registros/busquedas_nativas_unificado.csv
Salida  : 03_registros/cribado_etapa1_reglas.csv  (un registro único por fila, con banderas de las reglas)
Las reglas son transparentes y reproducibles; la decisión final de inclusión la toma el revisor (etapa 2) sobre los candidatos.
"""
import os, re, unicodedata
import pandas as pd
BASE = os.path.dirname(os.path.abspath(__file__)); REG = os.path.join(BASE, "..", "03_registros")
df = pd.read_csv(os.path.join(REG, "busquedas_nativas_unificado.csv"), encoding="utf-8-sig").fillna("")

def norm(t):
    t = unicodedata.normalize("NFKD", str(t).lower()); t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()
df["titulo_norm"] = df.titulo.map(norm)
df["doi_norm"] = df.doi.str.lower().str.replace("https://doi.org/", "", regex=False).str.replace("http://dx.doi.org/", "", regex=False).str.strip()
df["clave_dedup"] = df.apply(lambda r: r.doi_norm if r.doi_norm and r.doi_norm.lower() not in ("nan", "") else r.titulo_norm, axis=1)
df = df[df.titulo_norm != ""].copy()
grp = df.groupby("clave_dedup")
df["n_apariciones"] = grp["id_registro"].transform("count")
df["fuentes_donde_aparece"] = grp["fuente"].transform(lambda s: "; ".join(sorted(set(s))))
uni = df.sort_values(["clave_dedup", "id_registro"]).drop_duplicates("clave_dedup", keep="first").copy()
# segunda pasada: duplicados por título aunque difiera el DOI
uni = uni.sort_values("id_registro").drop_duplicates("titulo_norm", keep="first")

CRM = re.compile(r"customer relationship|\bcrm\b|e-crm|gesti[oó]n de (las? )?relaci[oó]n(es)? con (los |el )?cliente|marketing relacional|relationship marketing|marketing de relaciones|relaciones con (los )?clientes|gerencia de relaciones", re.I)
TUR = re.compile(r"travel agenc|agencias? de viaje|agencia de viaje|tour operator|operador(es)? tur|touris|turism|turístic|turistic|hospitality|hotel|travel|viajes", re.I)
SME = re.compile(r"\bsmes?\b|small and medium|small business|pymes?\b|mipymes?|peque[ñn]as y medianas|microempresas?", re.I)
ADOP = re.compile(r"adopt|adopci|barrier|barrera|implement|readiness|critical success|factores? (cr[ií]ticos|de [eé]xito)|indicator|indicador|kpi|metric|m[eé]trica|loyalty|lealtad|fidelizaci|retention|retenci", re.I)

def txt(r): return " ".join([r.titulo, r.resumen, r.extra, r.medio])
uni["f_crm"] = uni.apply(lambda r: bool(CRM.search(txt(r))), axis=1)
uni["f_tur"] = uni.apply(lambda r: bool(TUR.search(txt(r))), axis=1)
uni["f_sme"] = uni.apply(lambda r: bool(SME.search(txt(r))), axis=1)
uni["f_adop"] = uni.apply(lambda r: bool(ADOP.search(txt(r))), axis=1)
def regla(r):
    if r.f_crm and r.f_tur: return "A_candidato_CRM_turismo"
    if r.f_crm and r.f_sme and r.f_adop: return "B_candidato_CRM_PYMES"
    if r.f_tur and r.f_adop and r.fuente in ("Redalyc", "Dialnet", "SciELO", "Latindex", "DOAJ") and re.search(r"agencias? de viaje|travel agenc", txt(r), re.I): return "C_agencias_sin_CRM_explicito"
    return "X_no_cumple_reglas"
uni["regla_etapa1"] = uni.apply(regla, axis=1)
uni.drop(columns=["titulo_norm", "doi_norm"]).to_csv(os.path.join(REG, "cribado_etapa1_reglas.csv"), index=False, encoding="utf-8-sig")
print("Registros totales:", len(pd.read_csv(os.path.join(REG, "busquedas_nativas_unificado.csv"), encoding="utf-8-sig")))
print("Tras eliminar duplicados:", len(uni))
print(uni.regla_etapa1.value_counts())
print(uni.groupby(["fuente", "regla_etapa1"]).size().unstack(fill_value=0))
