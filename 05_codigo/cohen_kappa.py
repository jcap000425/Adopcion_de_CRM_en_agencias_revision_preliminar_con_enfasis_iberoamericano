# -*- coding: utf-8 -*-
"""
Calcula el acuerdo entre revisores (porcentaje de acuerdo y kappa de Cohen) cuando una persona real completa
03_registros/cribado_segundo_revisor_plantilla.csv (columna 'revisor2_decision (Incluir/Excluir/Pendiente)').
Compara con la decisión del revisor 1 (IA) en cribado_decisiones_unificado.csv.
NO inventes ni simules decisiones del revisor 2: el acuerdo solo es válido si el cribado fue independiente y real.
Uso: python cohen_kappa.py
"""
import os, sys
import pandas as pd
BASE = os.path.dirname(os.path.abspath(__file__)); REG = os.path.join(BASE, "..", "03_registros")
s = pd.read_csv(os.path.join(REG, "cribado_segundo_revisor_plantilla.csv"), encoding="utf-8-sig").fillna("")
d = pd.read_csv(os.path.join(REG, "cribado_decisiones_unificado.csv"), encoding="utf-8-sig")[["id_registro", "decision_etapa2"]]
col = [c for c in s.columns if c.startswith("revisor2_decision")][0]
m = s.merge(d, on="id_registro"); m = m[m[col].str.strip() != ""]
if m.empty: sys.exit("La plantilla no tiene decisiones del revisor 2. Complétala (Incluir/Excluir/Pendiente) y vuelve a ejecutar.")
mapa = {"incluir": "Incluido", "incluido": "Incluido", "excluir": "Excluido", "excluido": "Excluido", "pendiente": "Pendiente"}
m["r2"] = m[col].str.strip().str.lower().map(mapa)
if m.r2.isna().any(): sys.exit("Hay valores no válidos en la columna del revisor 2; use Incluir, Excluir o Pendiente.")
m["r1"] = m["decision_etapa2"]
cats = sorted(set(m.r1) | set(m.r2)); n = len(m)
po = (m.r1 == m.r2).mean()
pe = sum((m.r1 == c).mean() * (m.r2 == c).mean() for c in cats)
kappa = (po - pe) / (1 - pe) if pe < 1 else 1.0
print("Registros comparados:", n); print("Acuerdo observado: %.1f %%" % (100 * po)); print("Kappa de Cohen: %.3f" % kappa)
print(pd.crosstab(m.r1, m.r2, rownames=["Revisor 1 (IA)"], colnames=["Revisor 2"]))
m[m.r1 != m.r2][["id_registro", "titulo", "r1", "r2"]].to_csv(os.path.join(REG, "cribado_discrepancias.csv"), index=False, encoding="utf-8-sig")
print("Discrepancias guardadas en cribado_discrepancias.csv para resolver por consenso o con un tercer revisor.")
