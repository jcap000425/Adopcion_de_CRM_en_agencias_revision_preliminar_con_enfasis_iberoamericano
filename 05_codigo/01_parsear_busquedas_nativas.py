# -*- coding: utf-8 -*-
"""
Convierte las exportaciones de las búsquedas nativas (Word y CSV subidos por el autor) a un CSV unificado.
Entradas: carpeta 07_busquedas_nativas_originales/ (los .docx y .csv tal como se exportaron)
Salidas : 03_registros/busquedas_nativas_unificado.csv   (un registro por fila)
          03_registros/busquedas_nativas_resumen.csv      (n por fuente: reportado vs. parseado)
          03_registros/openalex_facetas.csv               (OpenAlex solo aportó conteos agregados)
Requisitos: pandas, python-docx
"""
import os, re, glob, sys
import pandas as pd
import docx

BASE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(BASE, "..", "07_busquedas_nativas_originales")
OUT = os.path.join(BASE, "..", "03_registros")

# n reportado por el autor en notas.txt (consulta nativa)
REPORTADO = {
 "SciELO (gestión de relaciones con los clientes AND agencias de viajes/operadores turísticos)": 27,
 "SciELO (solo CRM / gestión de relaciones con los clientes)": None,
 "Dialnet (CRM AND agencias de viajes)": 5,
 "Dialnet (gestión de relaciones con los clientes AND agencias de viajes)": 37,
 "Redalyc (gestión de relaciones con los clientes, agencias de viajes, barreras, adopción)": 48,
 "CORE (customer relationship management AND travel agencies AND adoption AND indicator)": 29,
 "DOAJ (customer relationship management AND travel agencies)": 5,
 "OpenAlex (customer relationship management, travel agencies, adoption)": 37,
 "Lens.org (CRM AND travel agencies AND adoption AND indicators AND loyalty AND barriers)": 871,
 "Latindex (gestión de relaciones con los clientes)": 5,
 "Google Scholar (consulta larga, 11 términos)": 26,
}

def paras(path):
    d = docx.Document(path)
    return [p.text for p in d.paragraphs], d.tables

def _s(v):
    return "" if v is None or (isinstance(v, float) and v != v) else str(v)

def rec(fuente, consulta, titulo, autores="", medio="", anio=None, doi="", url="", resumen="", tipo="", extra=""):
    titulo, autores, medio = _s(titulo), _s(autores), _s(medio)
    return dict(fuente=fuente, consulta=consulta, titulo=(titulo or "").strip(), autores=(autores or "").strip(), medio=(medio or "").strip(),
                anio=anio, doi=doi, url=url, resumen=(resumen or "").strip(), tipo=tipo, extra=extra)

def year_in(s):
    m = re.findall(r"(?<!\d)((?:19|20)\d{2})(?!\d)", s or "")
    return int(m[-1]) if m else None

def blocks(lines):
    cur = []
    for l in lines:
        if l.strip() == "":
            if cur: yield cur; cur = []
        else:
            cur.append(l.strip())
    if cur: yield cur

def parse_dialnet(fn, fuente):
    p, _ = paras(os.path.join(SRC, fn)); out = []
    for b in blocks([x for x in p if x.strip() not in ("Principio del formulario", "Final del formulario")]):
        b = [re.sub(r"^[\uf0b7•]\s*", "", x) for x in b]
        if len(b) < 3: continue
        titulo, autores, medio = b[0], b[1], b[2]
        extra = " | ".join(b[3:])
        out.append(rec("Dialnet", fuente, titulo, autores, medio, year_in(medio), extra=extra))
    return out

def parse_scielo(fn, fuente):
    p, _ = paras(os.path.join(SRC, fn)); out = []; cur = None
    for l in p:
        t = l.strip()
        if re.match(r"^\d+\.\s", t):
            if cur: out.append(cur)
            titulo = re.sub(r"\s*Facebook Twitter\s*$", "", re.sub(r"^\d+\.\s*", "", t)).strip()
            cur = dict(titulo=titulo, lines=[])
        elif cur is not None and t and not t.startswith("Resultados obtenidos"):
            cur["lines"].append(t)
    if cur: out.append(cur)
    res = []
    for c in out:
        L = c["lines"]; autores = L[0] if L else ""; medio = L[1] if len(L) > 1 else ""
        doi = next((x for x in L if x.startswith("http")), "")
        res.append(rec("SciELO", fuente, c["titulo"], autores, medio, year_in(medio), doi=doi.replace("https://doi.org/", "") if "doi.org" in doi else "", url=doi))
    return res

def parse_redalyc(fn, fuente):
    _, tables = paras(os.path.join(SRC, fn)); out = []
    for t in tables:
        for r in t.rows:
            c = [x.text.strip().replace("\n", " ") for x in r.cells]
            if c[0] in ("Título", "PDF") or not c[0] or c[0].startswith("VISOR"): continue
            out.append(rec("Redalyc", fuente, c[0], c[1], c[2] + (" " + c[3] if len(c) > 3 else ""), year_in(c[3] if len(c) > 3 else "")))
    return out

def parse_latindex(fn, fuente):
    _, tables = paras(os.path.join(SRC, fn)); out = []
    for t in tables:
        for r in t.rows:
            parts = [x.strip() for x in r.cells[0].text.replace("\n", " / ").split(" / ") if x.strip()]
            anio = year_in(parts[0]) if parts else None
            issn = parts[1] if len(parts) > 1 else ""
            titulo = parts[2] if len(parts) > 2 else ""
            autores = parts[3] if len(parts) > 3 else ""
            revista = parts[4] if len(parts) > 4 else ""
            doi = next((x for x in parts if x.startswith("DOI")), "").replace("DOI:", "").strip()
            out.append(rec("Latindex", fuente, titulo, autores, revista + " " + issn, anio, url=doi))
    return out

def parse_doaj(fn, fuente):
    p, _ = paras(os.path.join(SRC, fn)); out = []; cur = []
    for l in [x.strip() for x in p]:
        if l.startswith("Published by"):
            if cur: out.append(cur)
            cur = []
        elif l in ("First", "Prev", "Next", "") or l.startswith("Page "):
            continue
        else:
            cur.append(l)
    res = []
    for c in out:
        if len(c) < 3: continue
        medio = c[0]; titulo = c[1]
        try:
            i_kw = c.index("Article keywords")
        except ValueError:
            i_kw = len(c)
        autores = " ".join(c[2:i_kw]).replace(" ,", ",")
        i_ab = c.index("Abstract") if "Abstract" in c else len(c)
        kws = " ".join(c[i_kw + 1:i_ab])
        res.append(rec("DOAJ", fuente, titulo, autores, medio, year_in(medio), extra="keywords: " + kws))
    return res

def parse_gs(fn, fuente):
    p, _ = paras(os.path.join(SRC, fn)); lines = [x.strip() for x in p]; out = []; cur = []
    for l in lines:
        if l.startswith("Guardar Citar"):
            out.append(cur); cur = []
        elif l:
            cur.append(l)
    res = []
    for b in out:
        idx = next((i for i in range(1, len(b)) if " - " in b[i] and not b[i].startswith("…")), None)
        if idx is None: continue
        titulo = re.sub(r"^\[(PDF|HTML|LIBRO|TXT|CITAS|B|CITATION)\]\s*", "", b[idx - 1])
        meta = b[idx]; autores = meta.split(" - ")[0]; anio = year_in(meta); medio = meta.split(" - ")[-1]
        res.append(rec("Google Scholar", fuente, titulo, autores, medio, anio, resumen=" ".join(b[idx + 1:])))
    return res

def main():
    allr = []; res = []
    jobs = [
     ("Scielo__gestión_de_relaciones_y_agencias_.docx", parse_scielo, "SciELO (gestión de relaciones con los clientes AND agencias de viajes/operadores turísticos)"),
     ("Scielo__solo_CRM_.docx", parse_scielo, "SciELO (solo CRM / gestión de relaciones con los clientes)"),
     ("Dialnet__CRM_y_agencias_.docx", parse_dialnet, "Dialnet (CRM AND agencias de viajes)"),
     ("Dialnet__gestión_de_relaciones_y_agencias_.docx", parse_dialnet, "Dialnet (gestión de relaciones con los clientes AND agencias de viajes)"),
     ("Redalyc__busqueda_completa_.docx", parse_redalyc, "Redalyc (gestión de relaciones con los clientes, agencias de viajes, barreras, adopción)"),
     ("DOAJ__customer_and_agencies_.docx", parse_doaj, "DOAJ (customer relationship management AND travel agencies)"),
     ("Latindex.docx", parse_latindex, "Latindex (gestión de relaciones con los clientes)"),
     ("Google_scholar.docx", parse_gs, "Google Scholar (consulta larga, 11 términos)"),
    ]
    for fn, fnc, q in jobs:
        r = fnc(fn, q); allr += r; print(q[:60], len(r))
    core = pd.read_csv(os.path.join(SRC, "CORE.csv"), encoding="utf-8-sig")
    qcore = "CORE (customer relationship management AND travel agencies AND adoption AND indicator)"
    for x in core.itertuples():
        allr.append(rec("CORE", qcore, x.title, x.authors, "", year_in(str(x.createdDate)), doi=str(x.doi) if pd.notna(x.doi) else "", extra="oaiID: %s" % x.oaiID))
    print("CORE", len(core))
    lens = pd.read_csv(os.path.join(SRC, "lens.csv"), encoding="utf-8-sig")
    qlens = "Lens.org (CRM AND travel agencies AND adoption AND indicators AND loyalty AND barriers)"
    for x in lens.itertuples(index=False):
        d = x._asdict() if hasattr(x, "_asdict") else {}
    for _, x in lens.iterrows():
        allr.append(rec("Lens.org", qlens, x["Title"], x["Author/s"] if pd.notna(x["Author/s"]) else "", x["Source Title"] if pd.notna(x["Source Title"]) else "",
                        int(x["Publication Year"]) if pd.notna(x["Publication Year"]) else None, doi=str(x["DOI"]) if pd.notna(x["DOI"]) else "",
                        url=str(x["External URL"]) if pd.notna(x["External URL"]) else "", resumen=str(x["Abstract"]) if pd.notna(x["Abstract"]) else "",
                        tipo=str(x["Publication Type"]) if pd.notna(x["Publication Type"]) else "",
                        extra="keywords: %s | campos: %s | OA: %s" % (x["Keywords"] if pd.notna(x["Keywords"]) else "", x["Fields of Study"] if pd.notna(x["Fields of Study"]) else "", x["Is Open Access"])))
    print("Lens", len(lens))
    df = pd.DataFrame(allr)
    df.insert(0, "id_registro", ["R%04d" % (i + 1) for i in range(len(df))])
    df.to_csv(os.path.join(OUT, "busquedas_nativas_unificado.csv"), index=False, encoding="utf-8-sig")
    resumen = []
    for q, n in REPORTADO.items():
        resumen.append([q, n, int((df.consulta == q).sum())])
    pd.DataFrame(resumen, columns=["consulta", "n_reportado_por_el_autor", "n_parseado"]).to_csv(os.path.join(OUT, "busquedas_nativas_resumen.csv"), index=False, encoding="utf-8-sig")
    # OpenAlex: solo facetas agregadas
    oa = pd.read_csv(os.path.join(SRC, "OpenAlex.csv"), encoding="utf-8-sig", header=None).fillna("")
    oa.to_csv(os.path.join(OUT, "openalex_facetas.csv"), index=False, header=False, encoding="utf-8-sig")
    print("TOTAL registros unificados:", len(df))

if __name__ == "__main__":
    main()
