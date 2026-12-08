# -*- coding: utf-8 -*-
"""
Etapa 2 (decisión del revisor sobre los candidatos) + ampliación del corpus codificado.
Entradas : 03_registros/cribado_etapa1_reglas.csv, registros_recuperados.csv (fase previa), estudios_incluidos.csv (E01-E29), matriz_codificacion.csv
Salidas  : cribado_decisiones_unificado.csv, estudios_incluidos.csv (ampliado), matriz_codificacion.csv (ampliada), codebook_conceptos.csv,
           pendientes_verificacion.csv, volumen_por_fuente.csv, cribado_segundo_revisor_plantilla.csv
IMPORTANTE: las decisiones de esta etapa las tomó un único revisor (asistente de IA) aplicando los criterios del protocolo, sin cegamiento ni doble revisión.
"""
import os, re, random
import pandas as pd
BASE = os.path.dirname(os.path.abspath(__file__)); REG = os.path.join(BASE, "..", "03_registros")
rd = lambda f: pd.read_csv(os.path.join(REG, f), encoding="utf-8-sig").fillna("")
raw = rd("busquedas_nativas_unificado.csv")
c1 = rd("cribado_etapa1_reglas.csv")
prev_file = "registros_fase_previa_web.csv"
if not os.path.exists(os.path.join(REG, prev_file)):
    import shutil; shutil.copy(os.path.join(REG, "registros_recuperados.csv"), os.path.join(REG, prev_file))
prev = rd(prev_file)
NEW_IDS = ["E30","E31","E32","E33","E34","E35","E36","E37"]
inc = rd("estudios_incluidos.csv"); inc = inc[~inc.id.isin(NEW_IDS)]
mat = rd("matriz_codificacion.csv"); mat = mat[~mat.id.isin(NEW_IDS)]
cb = rd("codebook_conceptos.csv")

# ---------------------------------------------------------------- 1. DECISIONES MANUALES (etapa 2)
KNOWN_INCLUDED = {"R0033": "E24", "R0407": "E01"}   # ya incluidos en la fase previa
NEW = {   # id_registro: (id_estudio, pais, sector, diseno, nivel, codigos, base_de_codificacion)
 "R0743": ("E30", "Filipinas", "Agencias de viajes", "Encuesta (103 agencias)", "A", ["I1", "V-IA"], "resumen"),
 "R0978": ("E31", "n/d", "Servicios turísticos (Umrah)", "Estudio de caso cualitativo", "A", ["B5", "B7", "V-TEC"], "resumen"),
 "R0410": ("E32", "Brasil", "Hoteles", "Estudio de campo descriptivo", "B", ["I3"], "resumen"),
 "R0122": ("E33", "n/d", "Agencias de viajes", "Encuesta (agencias en línea)", "A", ["I3"], "título y palabras clave"),
 "R0491": ("E34", "n/d", "Multisectorial (incl. viajes)", "Encuesta PLS-SEM (n = 210)", "B", ["I3", "V-IA"], "resumen"),
 "R0605": ("E35", "n/d", "CRM general", "Revisión de literatura", "B", ["V-IA", "I3"], "resumen"),
 "R0542": ("E36", "n/d", "CRM general", "Artículo técnico/conceptual", "C", ["V-IA", "V-TEC", "B5"], "resumen"),
 "R0366": ("E37", "n/d", "Start-ups (PYMES)", "Encuesta", "B", [], "resumen (sin detalle de antecedentes)"),
}
PENDING = ["R0034", "R0035", "R0043", "R0081", "R0088", "R0108", "R0038", "R0045", "R0046", "R0049", "R0075", "R0023", "R0078", "R0102",
           "R0051", "R0068", "R0039", "R0041", "R0134", "R0138", "R0615", "R0411"]
PEND_NOTE = {"R0411": "Resumen de la exportación no corresponde al título (error de metadatos en Lens)", "R0615": "Resumen de la exportación es texto de portada; leer artículo",
             "R0035": "Tesis doctoral muy relevante (CRM cliente-céntrico en agencias)", "R0034": "Comunicación a congreso muy relevante (CRM y lealtad en agencia)"}
EXCL_SPECIAL = {
 "R0050": "Barreras de cambio del consumidor (switching barriers), no barreras de adopción de CRM",
 "R0061": "Barreras de cambio del consumidor (switching barriers), no barreras de adopción de CRM",
 "R0132": "Tesis de grado de caso único", "R0133": "Tesis de grado de caso único",
 "R0136": "Duplicado de R0134 (otra versión de la misma tesis)", "R0139": "Duplicado de R0134 (otra versión de la misma tesis)",
 "R0125": "Prácticas de marketing de referidos; sin concepto CRM/relacional explícito", "R0123": "Gestión del conocimiento y capacidades dinámicas; sin CRM",
 "R0126": "Adopción de blockchain; no es CRM", "R0462": "Conceptual sin contexto turístico ni PYMES",
 "R0969": "Sector bancario; sin contexto turístico ni PYMES", "R0552": "Marketing web; el resumen de la exportación es de agradecimientos, sin CRM verificado",
 "R0479": "ICT en hospitalidad; no trata CRM explícito", "R0332": "Innovación y marketing en hoteles; no trata CRM", "R0909": "Segmentación en un hotel; no trata CRM",
 "R0970": "Tecnologías de marketing en pequeñas empresas; CRM solo mencionado", "R1067": "Optimización de ventas turísticas; sin CRM explícito en el resumen",
}
ABSTRACT_SOURCES = {"Lens.org"}   # fuentes cuya exportación trae resumen

def motivo_default(r):
    if r.regla_etapa1.startswith("X"):
        return "No cumple reglas de etapa 1 (sin concepto CRM/relacional + contexto turístico o PYMES en título/resumen/palabras clave)"
    if re.search(r"conference|issue|book|proceedings", str(r.tipo), re.I) and not re.search(r"crm|customer relationship|relaci", r.titulo, re.I):
        return "Actas/volúmenes con resumen genérico: la coincidencia de términos no es atribuible a un estudio sobre CRM"
    if r.f_tur and not r.f_crm: return "Turismo sin CRM/relacional"
    if r.f_crm and not r.f_tur: return "CRM sin contexto turístico ni adopción en PYMES"
    return "No cumple criterios de elegibilidad tras lectura de título/resumen"

rows = []
for r in c1.itertuples(index=False):
    rid = r.id_registro
    if rid in KNOWN_INCLUDED: dec, mot, sid = "Incluido", "Ya incluido en la fase previa (%s)" % KNOWN_INCLUDED[rid], KNOWN_INCLUDED[rid]
    elif rid in NEW: dec, mot, sid = "Incluido", "Cumple criterios; codificación sobre %s" % NEW[rid][6], NEW[rid][0]
    elif rid in PENDING: dec, mot, sid = "Pendiente", PEND_NOTE.get(rid, "Relevante por título; la exportación no trae resumen: leer texto completo"), ""
    elif rid in EXCL_SPECIAL: dec, mot, sid = "Excluido", EXCL_SPECIAL[rid], ""
    else: dec, mot, sid = "Excluido", motivo_default(r), ""
    rows.append(dict(id_registro=rid, fuente_primera=r.fuente, fuentes_donde_aparece=r.fuentes_donde_aparece, n_apariciones=r.n_apariciones, titulo=r.titulo, autores=r.autores,
                     anio=r.anio, tipo=r.tipo, doi=r.doi, regla_etapa1=r.regla_etapa1, decision_etapa2=dec, motivo=mot, id_estudio=sid,
                     base_de_decision="título + resumen" if r.fuente in ABSTRACT_SOURCES else "solo título/metadatos"))
dec = pd.DataFrame(rows)

# ---------------------------------------------------------------- 2. FASE PREVIA (59 registros) fusionada al conteo
def norm(t):
    import unicodedata
    t = unicodedata.normalize("NFKD", str(t).lower()); t = "".join(c for c in t if not unicodedata.combining(c))
    return re.sub(r"[^a-z0-9]+", " ", t).strip()
native_titles = set(c1.titulo.map(norm))
prev["dup_en_nativas"] = prev.titulo.map(lambda t: norm(t) in native_titles)
prev_new = prev[~prev.dup_en_nativas]
prev_out = pd.DataFrame(dict(id_registro="P-" + prev_new.id, fuente_primera=prev_new.repositorio_origen, fuentes_donde_aparece=prev_new.repositorio_origen,
                             n_apariciones=1, titulo=prev_new.titulo, autores=prev_new.autor_o_fuente, anio=prev_new.anio, tipo="", doi="", regla_etapa1="(fase previa, web)",
                             decision_etapa2=prev_new.decision, motivo=prev_new.motivo, id_estudio=[i if i.startswith("E") else "" for i in prev_new.id],
                             base_de_decision="lectura de página/resumen (fase previa)"))
alld = pd.concat([dec, prev_out], ignore_index=True)
alld.to_csv(os.path.join(REG, "cribado_decisiones_unificado.csv"), index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- 3. CORPUS AMPLIADO
lens = pd.read_csv(os.path.join(BASE, "..", "07_busquedas_nativas_originales", "lens.csv"), encoding="utf-8-sig").fillna("")
def apa_names(s):
    out = []
    for a in [x.strip() for x in re.split(r";", s) if x.strip()][:7]:
        a = re.sub(r"^(null|Dr\.?|Prof\.?)\s+", "", a)
        p = a.split()
        if len(p) < 2: out.append(a); continue
        ini = " ".join(w[0] + "." for w in p[:-1] if w and w[0].isalpha())
        out.append("%s, %s" % (p[-1], ini))
    return ", ".join(out[:-1]) + ", & " + out[-1] if len(out) > 1 else (out[0] if out else "")
new_rows = []; mat_rows = []
for rid, (sid, pais, sector, diseno, nivel, codes, base) in NEW.items():
    if rid == "R0122":
        new_rows.append([sid, "Giovanis et al. (2022)", "Giovanis, A., Rizomyliotis, I., & Kavoura, A.", 2022,
                         "On the relationships between digital brand evidence, relationship quality and behavioural intentions among online tourism agencies' customers",
                         "European Journal of Tourism Research, 30, 3005", pais, sector, diseno, "DOAJ", nivel, "Abierto", "https://doi.org/10.54055/ejtr.v30i.2592", base])
    else:
        x = lens[lens["Title"].str.strip().str.lower().str[:60] == dec.loc[dec.id_registro == rid, "titulo"].iloc[0].strip().lower()[:60]].iloc[0]
        au = apa_names(str(x["Author/s"])); yr = int(float(x["Publication Year"]))
        vol = str(x["Volume"]).replace(".0", ""); iss = str(x["Issue Number"]).replace(".0", ""); sp = str(x["Start Page"]).replace(".0", ""); ep = str(x["End Page"]).replace(".0", "")
        medio = str(x["Source Title"]) + (", %s" % vol if vol else "") + ("(%s)" % iss if iss else "") + (", %s–%s" % (sp, ep) if sp and ep else (", %s" % sp if sp else ""))
        lst = [a for a in re.split(r";", str(x["Author/s"])) if a.strip()]
        sn = lambda a: re.sub(r"^(null|Dr\.?)\s+", "", a.strip()).split()[-1]
        clave = "%s (%d)" % (sn(lst[0]), yr) if len(lst) == 1 else ("%s y %s (%d)" % (sn(lst[0]), sn(lst[1]), yr) if len(lst) == 2 else "%s et al. (%d)" % (sn(lst[0]), yr))
        new_rows.append([sid, clave, au, yr, str(x["Title"]).strip(), medio, pais, sector, diseno, "Lens.org", nivel,
                         "Abierto" if str(x["Is Open Access"]).lower() == "true" else "DOI", "https://doi.org/%s" % x["DOI"] if x["DOI"] else str(x["External URL"]), base])
cols_inc = ["id", "clave", "autores_apa", "anio", "titulo", "medio", "pais", "sector", "diseno", "repositorio_origen", "nivel_evidencia", "acceso", "url_directo"]
inc2 = inc.copy()
if "base_codificacion" not in inc2.columns: inc2["base_codificacion"] = "resumen o texto abierto (fase previa)"
inc2 = pd.concat([inc2, pd.DataFrame(new_rows, columns=cols_inc + ["base_codificacion"])], ignore_index=True)
inc2.to_csv(os.path.join(REG, "estudios_incluidos.csv"), index=False, encoding="utf-8-sig")

# codebook y matriz con el nuevo concepto V-IA
if "V-IA" not in list(cb.codigo):
    pos = list(cb.codigo).index("V-PROC") + 1
    cb = pd.concat([cb.iloc[:pos], pd.DataFrame([["V-IA", "CRM con IA/analítica avanzada"]], columns=cb.columns), cb.iloc[pos:]], ignore_index=True)
cb.to_csv(os.path.join(REG, "codebook_conceptos.csv"), index=False, encoding="utf-8-sig")
CODES_PREV_IA = {"E10", "E18"}   # López-Naranjo (IA en turismo) y Pissarra (CRM con IA)
mat = mat[mat.id.isin(inc.id)].copy()
mat["V-IA"] = mat.id.map(lambda i: 1 if i in CODES_PREV_IA else 0)
for rid, (sid, pais, sector, diseno, nivel, codes, base) in NEW.items():
    mat = pd.concat([mat, pd.DataFrame([{**{c: 0 for c in mat.columns}, "id": sid, **{c: 1 for c in codes}}])], ignore_index=True)
mat = mat[["id"] + list(cb.codigo)]
mat.to_csv(os.path.join(REG, "matriz_codificacion.csv"), index=False, encoding="utf-8-sig")

# ---------------------------------------------------------------- 4. PENDIENTES, VOLUMEN POR FUENTE, PLANTILLA SEGUNDO REVISOR
pend = alld[alld.decision_etapa2 == "Pendiente"][["id_registro", "titulo", "autores", "anio", "fuentes_donde_aparece", "motivo"]]
pend.to_csv(os.path.join(REG, "pendientes_verificacion.csv"), index=False, encoding="utf-8-sig")
res = rd("busquedas_nativas_resumen.csv")
vol = []
for _, r in res.iterrows():
    q = r["consulta"]; src = q.split(" (")[0]
    sub = raw[raw.consulta == q]
    ids = set(sub.id_registro)
    d_sub = dec[dec.id_registro.isin(ids)]
    vol.append([q, r["n_reportado_por_el_autor"], r["n_parseado"], len(sub),
                int((d_sub.decision_etapa2 == "Incluido").sum()), int((d_sub.decision_etapa2 == "Pendiente").sum())])
vol = pd.DataFrame(vol, columns=["consulta", "n_reportado_por_el_autor", "n_parseado", "n_registros_consulta", "unicos_incluidos_aprox", "unicos_pendientes_aprox"])
vol.to_csv(os.path.join(REG, "volumen_por_fuente.csv"), index=False, encoding="utf-8-sig")

random.seed(2026)
cand = dec[dec.regla_etapa1.str.startswith(("A", "B", "C"))]
samp = pd.concat([cand, dec[dec.regla_etapa1.str.startswith("X")].sample(frac=0.2, random_state=2026)])
samp = samp.sample(frac=1, random_state=7)[["id_registro", "titulo", "autores", "anio", "doi", "fuente_primera"]].copy()
for c in ["revisor2_decision (Incluir/Excluir/Pendiente)", "revisor2_motivo", "revisor2_nombre", "revisor2_fecha"]: samp[c] = ""
samp.to_csv(os.path.join(REG, "cribado_segundo_revisor_plantilla.csv"), index=False, encoding="utf-8-sig")
print("Decisiones:", alld.decision_etapa2.value_counts().to_dict()); print("Incluidos totales:", len(inc2), "| pendientes:", len(pend), "| muestra 2.º revisor:", len(samp))
