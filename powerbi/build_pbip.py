"""Generate the Power BI Project (PBIP) for the Youth Unemployment in South Africa report.

Report-as-code: this script writes the semantic model (TMDL) and the report
(PBIR JSON) so the whole Power BI report lives in Git as readable text.

"""
from __future__ import annotations

import json
import shutil
import uuid
from pathlib import Path

NAME = "SAYouthUnemployment"
ROOT = Path(__file__).resolve().parent
REPORT = ROOT / f"{NAME}.Report"
MODEL = ROOT / f"{NAME}.SemanticModel"
RAW = "https://raw.githubusercontent.com/Khoro2001/sa-youth-unemployment/main/data/processed/"
S = "https://developer.microsoft.com/json-schemas/fabric"
NS = uuid.UUID("7c2d9e10-4b3a-4e5f-8a21-b3c4d5e6f708")


def gid(*parts: str) -> str:
    """Stable GUID so regenerating the project produces no noise in Git diffs."""
    return str(uuid.uuid5(NS, "/".join(parts)))


def write(path: Path, content) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not isinstance(content, str):
        content = json.dumps(content, indent=2, ensure_ascii=False)
    path.write_text(content + "\n", encoding="utf-8", newline="\n")


# ---------------------------------------------------------------------------
# Semantic model (TMDL)
# ---------------------------------------------------------------------------
RATES = [("unemployment_rate", "double"), ("expanded_unemployment_rate", "double"),
         ("absorption_rate", "double"), ("participation_rate", "double")]
COUNTS = [("population_k", "double"), ("labour_force_k", "double"), ("employed_k", "double"),
          ("unemployed_k", "double"), ("not_economically_active_k", "double")]
TABLES = {
    "age_quarterly": [("age_group", "string"), ("quarter_end", "dateTime"), ("quarter", "string")] + COUNTS + RATES
                     + [("is_youth", "boolean"), ("sort_order", "int64")],
    "province_quarterly": [("area", "string"), ("quarter_end", "dateTime"), ("quarter", "string")] + COUNTS + RATES
                          + [("area_type", "string")],
    "neet_quarterly": [("age_band", "string"), ("dimension", "string"), ("category", "string"),
                       ("quarter_end", "dateTime"), ("quarter", "string"), ("neet_rate", "double")],
    "education_quarterly": [("education", "string"), ("quarter_end", "dateTime"), ("quarter", "string"),
                            ("employed_k", "double"), ("not_economically_active_k", "double"), ("unemployed_k", "double"),
                            ("unemployment_rate", "double"), ("share_of_unemployed_pct", "double"), ("sort_order", "int64")],
    "unemployed_profile_quarterly": [("quarter_end", "dateTime"), ("quarter", "string"), ("job_losers_k", "double"),
                                     ("long_term_unemployed_k", "double"), ("new_entrants_k", "double"),
                                     ("unemployed_k", "double"), ("long_term_share_pct", "double"),
                                     ("new_entrant_share_pct", "double")],
}
M_TYPES = {"string": "type text", "int64": "Int64.Type", "double": "type number", "dateTime": "type date",
           "boolean": "type logical"}
FORMATS = {c: "#,0" for c, _ in COUNTS} | {c: "0.0" for c, _ in RATES} | {"quarter_end": "yyyy-mm-dd"}
SORT_BY = {(t, "quarter"): "quarter_end" for t in TABLES} | {("age_quarterly", "age_group"): "sort_order",
                                                            ("education_quarterly", "education"): "sort_order"}
AGE, PROV, NEET, EDU, PROF = "age_quarterly", "province_quarterly", "neet_quarterly", "education_quarterly", "unemployed_profile_quarterly"


def latest(table):
    return f"CALCULATE ( MAX ( {table}[quarter_end] ), ALL ( {table} ) )"


def at_latest(table, expr, *filters):
    f = "".join(f", {x}" for x in filters)
    return f"VAR q = {latest(table)} RETURN CALCULATE ( {expr}, {table}[quarter_end] = q{f} )"


MEASURES = {
    AGE: [
        ("Unemployment Rate", "AVERAGE ( age_quarterly[unemployment_rate] )", "0.0"),
        ("Expanded Rate", "AVERAGE ( age_quarterly[expanded_unemployment_rate] )", "0.0"),
        ("Absorption Rate", "AVERAGE ( age_quarterly[absorption_rate] )", "0.0"),
        ("Rate 15-24", 'CALCULATE ( [Unemployment Rate], age_quarterly[age_group] = "15-24" )', "0.0"),
        ("Rate 25-34", 'CALCULATE ( [Unemployment Rate], age_quarterly[age_group] = "25-34" )', "0.0"),
        ("Rate 35-64", 'CALCULATE ( [Unemployment Rate], age_quarterly[age_group] = "35-64" )', "0.0"),
        ("Rate All 15-64", 'CALCULATE ( [Unemployment Rate], age_quarterly[age_group] = "15-64" )', "0.0"),
        ("Youth Rate Latest", at_latest(AGE, "[Unemployment Rate]", 'age_quarterly[age_group] = "15-34"'), "0.0"),
        ("Rate 15-24 Latest", at_latest(AGE, "[Unemployment Rate]", 'age_quarterly[age_group] = "15-24"'), "0.0"),
        ("Absorption 15-24 Latest", at_latest(AGE, "[Absorption Rate]", 'age_quarterly[age_group] = "15-24"'), "0.0"),
        ("Youth Unemployed Millions Latest",
         at_latest(AGE, "DIVIDE ( SUM ( age_quarterly[unemployed_k] ), 1000 )", 'age_quarterly[age_group] = "15-34"'), "0.00"),
        ("Rate by Age Latest", 'IF ( SELECTEDVALUE ( age_quarterly[age_group] ) IN { "15-34", "35-64", "15-64" }, BLANK (), '
                               + at_latest(AGE, "[Unemployment Rate]") + " )", "0.0"),
        ("Absorption by Age Latest", 'IF ( SELECTEDVALUE ( age_quarterly[age_group] ) IN { "15-34", "35-64", "15-64" }, BLANK (), '
                                     + at_latest(AGE, "[Absorption Rate]") + " )", "0.0"),
    ],
    PROV: [
        ("Province Rate Latest", 'IF ( SELECTEDVALUE ( province_quarterly[area_type] ) = "Province", '
                                 + at_latest(PROV, "AVERAGE ( province_quarterly[unemployment_rate] )") + " )", "0.0"),
        ("Metro Rate Latest", 'IF ( SELECTEDVALUE ( province_quarterly[area_type] ) = "Metro", '
                              + at_latest(PROV, "AVERAGE ( province_quarterly[unemployment_rate] )") + " )", "0.0"),
    ],
    NEET: [
        ("NEET 15-34 Latest", at_latest(NEET, "AVERAGE ( neet_quarterly[neet_rate] )", 'neet_quarterly[age_band] = "15-34"'), "0.0"),
        ("NEET 15-34 by Province", 'IF ( SELECTEDVALUE ( neet_quarterly[dimension] ) = "Province", '
                                   + at_latest(NEET, "AVERAGE ( neet_quarterly[neet_rate] )", 'neet_quarterly[age_band] = "15-34"') + " )", "0.0"),
        ("NEET 15-34 by Group", 'IF ( SELECTEDVALUE ( neet_quarterly[dimension] ) = "Province", BLANK (), '
                                + at_latest(NEET, "AVERAGE ( neet_quarterly[neet_rate] )", 'neet_quarterly[age_band] = "15-34"') + " )", "0.0"),
        ("Youth NEET Latest", at_latest(NEET, "AVERAGE ( neet_quarterly[neet_rate] )", 'neet_quarterly[age_band] = "15-34"',
                                        'neet_quarterly[category] = "All youth"'), "0.0"),
    ],
    EDU: [
        ("Education Rate Latest", 'IF ( SELECTEDVALUE ( education_quarterly[education] ) = "Other", BLANK (), '
                                  + at_latest(EDU, "AVERAGE ( education_quarterly[unemployment_rate] )") + " )", "0.0"),
    ],
    PROF: [
        ("Long-term Share", "AVERAGE ( unemployed_profile_quarterly[long_term_share_pct] )", "0.0"),
        ("New Entrant Share", "AVERAGE ( unemployed_profile_quarterly[new_entrant_share_pct] )", "0.0"),
        ("Long-term Share Latest", at_latest(PROF, "[Long-term Share]"), "0.0"),
    ],
}
RELATIONSHIPS = []


def q(name: str) -> str:
    return f"'{name}'" if any(c in name for c in " %()-") else name


def table_tmdl(table: str, cols: list[tuple[str, str]]) -> str:
    t = "\t"
    out = [f"table {table}", f"{t}lineageTag: {gid(table)}", ""]
    for mname, expr, fmt in MEASURES.get(table, []):
        out.append(f"{t}measure {q(mname)} = {expr}")
        if fmt:
            out.append(f"{t*2}formatString: {fmt}")
        out.append(f"{t*2}lineageTag: {gid(table, 'm', mname)}")
        out.append("")
    for col, dtype in cols:
        out.append(f"{t}column {col}")
        out.append(f"{t*2}dataType: {dtype}")
        if col in FORMATS:
            out.append(f"{t*2}formatString: {FORMATS[col]}")
        out.append(f"{t*2}lineageTag: {gid(table, col)}")
        out.append(f"{t*2}summarizeBy: none")
        out.append(f"{t*2}sourceColumn: {col}")
        if (table, col) in SORT_BY:
            out.append(f"{t*2}sortByColumn: {SORT_BY[(table, col)]}")
        out.append("")
        out.append(f"{t*2}annotation SummarizationSetBy = User")
        out.append("")
    names = ", ".join(f'"{c}"' for c, _ in cols)
    types = ", ".join(f'{{"{c}", {M_TYPES[d]}}}' for c, d in cols)
    m = [
        "let",
        f'    Source = Csv.Document(Web.Contents("{RAW}{table}.csv"), [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),',
        "    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),",
        f"    Selected = Table.SelectColumns(Promoted, {{{names}}}, MissingField.UseNull),",
        "    Blanks = Table.ReplaceValue(Selected, \"\", null, Replacer.ReplaceValue, Table.ColumnNames(Selected)),",
        f'    Typed = Table.TransformColumnTypes(Blanks, {{{types}}}, "en-US")',
        "in",
        "    Typed",
    ]
    out.append(f"{t}partition {table} = m")
    out.append(f"{t*2}mode: import")
    out.append(f"{t*2}source =")
    out.extend(f"{t*4}{line}" for line in m)
    out.append("")
    return "\n".join(out)


def build_model() -> None:
    write(MODEL / "definition.pbism", {
        "$schema": f"{S}/item/semanticModel/definitionProperties/1.0.0/schema.json",
        "version": "4.0", "settings": {}})
    write(MODEL / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "SemanticModel", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("model")}})
    d = MODEL / "definition"
    write(d / "database.tmdl", "database\n\tcompatibilityLevel: 1567\n")
    refs = "\n".join(f"ref table {t}" for t in TABLES)
    write(d / "model.tmdl",
          "model Model\n\tculture: en-US\n\tdefaultPowerBIDataSourceVersion: powerBI_V3\n"
          "\tsourceQueryCulture: en-US\n\tdataAccessOptions\n\t\tlegacyRedirects\n\t\treturnErrorValuesAsNull\n\n"
          "annotation PBI_QueryOrder = " + json.dumps(list(TABLES)) + "\n\n"
          f"{refs}\n")
    for table, cols in TABLES.items():
        write(d / "tables" / f"{table}.tmdl", table_tmdl(table, cols))
    rels = [f"relationship {gid('rel', f, fc)}\n\tfromColumn: {f}.{fc}\n\ttoColumn: {t}.{tc}\n"
            for f, fc, t, tc in RELATIONSHIPS]
    if rels:
        write(d / "relationships.tmdl", "\n".join(rels))


# ---------------------------------------------------------------------------
# Report (PBIR)
# ---------------------------------------------------------------------------
def lit(v) -> dict:
    if isinstance(v, bool):
        s = "true" if v else "false"
    elif isinstance(v, (int, float)):
        s = f"{v}D"
    else:
        s = "'" + str(v).replace("'", "''") + "'"
    return {"expr": {"Literal": {"Value": s}}}


def col(table: str, column: str) -> dict:
    return {"field": {"Column": {"Expression": {"SourceRef": {"Entity": table}}, "Property": column}},
            "queryRef": f"{table}.{column}", "nativeQueryRef": column}


def measure(table: str, name: str) -> dict:
    return {"field": {"Measure": {"Expression": {"SourceRef": {"Entity": table}}, "Property": name}},
            "queryRef": f"{table}.{name}", "nativeQueryRef": name}


def title(text: str) -> dict:
    return {"title": [{"properties": {"show": lit(True), "text": lit(text)}}]}


def visual(name, vtype, x, y, w, h, roles: dict, heading=None, objects=None, z=0):
    v = {"visualType": vtype,
         "query": {"queryState": {role: {"projections": projs} for role, projs in roles.items()}},
         "drillFilterOtherVisuals": True}
    if objects:
        v["objects"] = objects
    if heading:
        v["visualContainerObjects"] = title(heading)
    return name, {
        "$schema": f"{S}/item/report/definition/visualContainer/1.0.0/schema.json",
        "name": name,
        "position": {"x": x, "y": y, "z": z, "width": w, "height": h, "tabOrder": z},
        "visual": v,
    }


def slicer(name, x, y, w, h, table, column, heading):
    return visual(name, "slicer", x, y, w, h, {"Values": [col(table, column)]}, heading,
                  objects={"data": [{"properties": {"mode": lit("Dropdown")}}]})


def card(name, x, y, w, h, table, m, heading):
    return visual(name, "card", x, y, w, h, {"Values": [measure(table, m)]}, heading)


def colour_rule(table, colour_measure, prop="fill", obj="dataPoint", metadata=None):
    sel = {"data": [{"dataViewWildcard": {"matchingOption": 1}}]}
    if metadata:
        sel["metadata"] = metadata
    return {obj: [{"properties": {prop: {"solid": {"color": {"expr": {"Measure": {
        "Expression": {"SourceRef": {"Entity": table}}, "Property": colour_measure}}}}}}, "selector": sel}]}


PAGES = {
    "overview": ("Overview", [
        card("cardYouth", 20, 16, 300, 80, AGE, "Youth Rate Latest", "Youth unemployment rate (15-34) %"),
        card("cardYoung", 336, 16, 300, 80, AGE, "Rate 15-24 Latest", "Unemployment rate 15-24 %"),
        card("cardAbsorb", 652, 16, 300, 80, AGE, "Absorption 15-24 Latest", "15-24s with a job %"),
        card("cardNeet", 968, 16, 292, 80, NEET, "Youth NEET Latest", "Youth NEET (15-34) %"),
        visual("lineTrend", "lineChart", 20, 112, 1240, 320,
               {"Category": [col(AGE, "quarter")], "Y": [measure(AGE, m) for m in ("Rate 15-24", "Rate 25-34", "Rate 35-64", "Rate All 15-64")]},
               "Unemployment rate by age, 2008 to today (%)"),
        visual("barAge", "clusteredColumnChart", 20, 448, 1240, 252,
               {"Category": [col(AGE, "age_group")], "Y": [measure(AGE, "Rate by Age Latest"), measure(AGE, "Absorption by Age Latest")]},
               "Latest quarter: unemployment rate vs share with a job, by age (%)"),
    ]),
    "where": ("Where", [
        visual("barProvince", "clusteredBarChart", 20, 20, 610, 330,
               {"Category": [col(PROV, "area")], "Y": [measure(PROV, "Province Rate Latest")]}, "Unemployment rate by province (%)"),
        visual("barMetro", "clusteredBarChart", 650, 20, 610, 330,
               {"Category": [col(PROV, "area")], "Y": [measure(PROV, "Metro Rate Latest")]}, "Unemployment rate by metro (%)"),
        visual("barNeetProvince", "clusteredBarChart", 20, 370, 1240, 330,
               {"Category": [col(NEET, "category")], "Y": [measure(NEET, "NEET 15-34 by Province")]},
               "Youth (15-34) not in employment, education or training, by province (%)"),
    ]),
    "who": ("Who", [
        visual("barEducation", "clusteredColumnChart", 20, 20, 610, 680,
               {"Category": [col(EDU, "education")], "Y": [measure(EDU, "Education Rate Latest")]},
               "Unemployment rate by highest education, all ages (%)"),
        visual("barNeetGroup", "clusteredBarChart", 650, 20, 610, 680,
               {"Category": [col(NEET, "category")], "Y": [measure(NEET, "NEET 15-34 by Group")]},
               "Youth NEET rate by sex and population group (%)"),
    ]),
    "duration": ("Duration", [
        card("cardLong", 20, 16, 400, 80, PROF, "Long-term Share Latest", "Unemployed 1 year or more (% of unemployed)"),
        visual("lineDuration", "lineChart", 20, 112, 1240, 588,
               {"Category": [col(PROF, "quarter")], "Y": [measure(PROF, "Long-term Share"), measure(PROF, "New Entrant Share")]},
               "Share of the unemployed: looking for 1 year or more, and never worked (%)"),
    ]),
}


def build_report() -> None:
    write(REPORT / "definition.pbir", {
        "$schema": f"{S}/item/report/definitionProperties/2.0.0/schema.json",
        "version": "4.0", "datasetReference": {"byPath": {"path": f"../{NAME}.SemanticModel"}}})
    write(REPORT / ".platform", {
        "$schema": f"{S}/gitIntegration/platformProperties/2.0.0/schema.json",
        "metadata": {"type": "Report", "displayName": NAME},
        "config": {"version": "2.0", "logicalId": gid("report")}})
    d = REPORT / "definition"
    write(d / "version.json", {"$schema": f"{S}/item/report/definition/versionMetadata/1.0.0/schema.json",
                               "version": "2.0.0"})
    theme = json.loads((ROOT / "theme.json").read_text())
    write(REPORT / "StaticResources" / "RegisteredResources" / "SAYouthUnemployment.json", theme)
    write(REPORT / "StaticResources" / "SharedResources" / "BaseThemes" / "CY24SU10.json",
          {"name": "CY24SU10", "dataColors": theme["dataColors"], "foreground": "#252423",
           "background": "#FFFFFF", "tableAccent": theme["tableAccent"]})
    write(d / "report.json", {
        "$schema": f"{S}/item/report/definition/report/1.0.0/schema.json",
        "themeCollection": {
            "baseTheme": {"name": "CY24SU10", "reportVersionAtImport": "5.61", "type": "SharedResources"},
            "customTheme": {"name": "SAYouthUnemployment.json", "reportVersionAtImport": "5.61",
                            "type": "RegisteredResources"}},
        "layoutOptimization": "None",
        "resourcePackages": [
            {"name": "SharedResources", "type": "SharedResources",
             "items": [{"name": "CY24SU10", "path": "BaseThemes/CY24SU10.json", "type": "BaseTheme"}]},
            {"name": "RegisteredResources", "type": "RegisteredResources",
             "items": [{"name": "SAYouthUnemployment.json", "path": "SAYouthUnemployment.json", "type": "CustomTheme"}]}],
        "settings": {"useStylableVisualContainerHeader": True, "exportDataMode": "AllowSummarized",
                     "defaultDrillFilterOtherVisuals": True, "allowChangeFilterTypes": True,
                     "useEnhancedTooltips": True, "useDefaultAggregateDisplayName": True},
    })
    write(d / "pages" / "pages.json", {"$schema": f"{S}/item/report/definition/pagesMetadata/1.0.0/schema.json",
                                       "pageOrder": list(PAGES), "activePageName": "overview"})
    for page, (display, visuals) in PAGES.items():
        write(d / "pages" / page / "page.json", {
            "$schema": f"{S}/item/report/definition/page/1.0.0/schema.json",
            "name": page, "displayName": display, "displayOption": "FitToPage", "height": 720, "width": 1280})
        for i, (vname, body) in enumerate(visuals):
            body["position"]["z"] = i * 1000
            body["position"]["tabOrder"] = i * 1000
            write(d / "pages" / page / "visuals" / vname / "visual.json", body)


def main() -> None:
    for folder in (REPORT, MODEL):
        if folder.exists():
            shutil.rmtree(folder)
    build_model()
    build_report()
    write(ROOT / f"{NAME}.pbip", {
        "$schema": f"{S}/pbip/pbipProperties/1.0.0/schema.json",
        "version": "1.0",
        "artifacts": [{"report": {"path": f"{NAME}.Report"}}],
        "settings": {"enableAutoRecovery": True}})
    write(ROOT / ".gitignore", "**/.pbi/localSettings.json\n**/.pbi/cache.abf\n")
    print("Power BI project written to", ROOT / f"{NAME}.pbip")


if __name__ == "__main__":
    main()
