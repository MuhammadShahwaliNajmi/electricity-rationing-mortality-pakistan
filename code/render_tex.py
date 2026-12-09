"""render_tex.py
Builds the Elsevier LaTeX (elsarticle) version of the manuscript from the same template, registries and
tables as render.py, then compiles it with tectonic.
- Citations [@a; @b] become \\cite{a,b}; the bibliography is a thebibliography list built from render.py's bib.
- Tables get real captions and labels; appendix tables are numbered A.1, A.2, ... by elsarticle's \\appendix.
- Figures are the Stata-generated vector PDFs (graph export in 13_eventstudy.do, 31_fig1.do, 36_round2_more.do).
Output: submission_EHB/latex/manuscript.tex, manuscript.pdf, figure files.
"""
import re, shutil, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
src = (HERE / "render.py").read_text()
ns = {"__file__": str(HERE / "render.py")}
exec(src[:src.index("def render():")], ns)          # registries, v(), tables, bib
v, bib = ns["v"], ns["bib"]
OUT = HERE / "submission_EHB" / "latex"
OUT.mkdir(parents=True, exist_ok=True)
FIG = HERE.parent / "Data_v2" / "output" / "figures"
for a, b in [("fig1_shortfall.pdf", "Figure_1.pdf"), ("eventstudy_yearly_nn1000_clean.pdf", "Figure_2a.pdf"),
             ("eventstudy_binned_nn1000_clean.pdf", "Figure_2b.pdf"), ("eventstudy_binned_inf1000_clean.pdf", "Figure_2c.pdf")]:
    shutil.copy(FIG / a, OUT / b)

s = (HERE / "manuscript_template.md").read_text()


def fill(m):
    val = v(m.group(1))
    spec = m.group(2)
    if spec:
        kind, d = (spec[0], int(spec[1])) if spec[0] in "bs" else ("n", int(spec))
        x = val.split()[0] if kind == "b" else (val.split("(")[1].split(")")[0] if kind == "s" else val)
        val = f"{float(x.replace(',', '')):.{d}f}"
    return val


s = re.sub(r"\{\{([a-z0-9_A-Z]+)(?:\|([bs]?\d))?\}\}", fill, s)

# Split the template into front matter, abstract, body
title = re.search(r'title: "(.*?)"', s).group(1)
abstract = s.split("# Abstract\n\n")[1].split("\n\nKeywords:")[0].strip()
kw = s.split("Keywords: ")[1].split("\n")[0].split("; ")
jel = s.split("JEL: ")[1].split("\n")[0]
body = s.split("# 1. Introduction")[1].split("# References")[0]
body = "# 1. Introduction" + body


def cite(m):
    keys = [x.strip().lstrip("@") for x in m.group(1).split(";")]
    for k in keys:
        if k not in bib:
            sys.exit(f"Unknown citation {k}")
    return "\\cite{" + ",".join(keys) + "}"


order = []
for m in re.finditer(r"\[(@[^\]]+)\]", s):
    for k in [x.strip().lstrip("@") for x in m.group(1).split(";")]:
        if k not in order:
            order.append(k)
body = re.sub(r"\[(@[^\]]+)\]", cite, body)
body = body.replace("(Table 3.12 of \\cite{ntdc2024})", "(\\cite{ntdc2024}, Table 3.12)")


def table_md(t, label):
    """Turn 'Table X: caption\\n\\n|table|\\n\\nNotes: ...' into a captioned pandoc table plus notes."""
    head, rest = t.split("\n\n", 1)
    cap = head.split(": ", 1)[1]
    tbl, notes = (rest.split("\n\nNotes: ", 1) + [""])[:2]
    tbl = tbl.strip()
    lines = tbl.split("\n")
    ncol = lines[1].count("|") - 1
    first = 34 if ncol > 3 else 50
    other = max(8, (100 - first) // max(1, ncol - 1))
    seps = [":" + "-" * first] + [("-" * other + ":") for _ in range(ncol - 1)]
    lines[1] = "|" + "|".join(seps) + "|"
    tbl = "\n".join(lines)
    notes = notes.strip()
    out = tbl + f"\n\n: {cap}\n"
    if notes:
        out += f"\nZZNOTESTART Notes: {notes} ZZNOTEEND\n"
    return out


tables = {"[TABLE 1]": ("tab1", "t1"), "[TABLE 2]": ("tab2", "t2"), "[TABLE INF]": ("tab4", "t3"),
          "[TABLE ROB]": ("tab3", "t4"), "[TABLE PDHS]": ("tab8", "t5"), "[TABLE HET]": ("tab5", "t6"),
          "[TABLE 7]": ("tab7", "t7")}
for ph, (var, lab) in tables.items():
    body = body.replace(ph, "\n" + table_md(ns[var], lab) + "\n")
body = body.replace("[FIGURE 1]", r"""
```{=latex}
\begin{figure}[t]
\centering
\includegraphics[width=0.85\textwidth]{Figure_1.pdf}
\caption{Load shed at peak as a share of computed peak demand, NTDC system: fiscal-year annual peaks (black) and monthly series (grey), 1996-97 to 2023-24. Source: NTDC Power System Statistics 2024, Tables 1.9, 3.1 and 3.2.}
\label{fig:1}
\end{figure}
```
""")
body = body.replace("[FIGURE 2]", r"""
```{=latex}
\begin{figure}[p]
\centering
\includegraphics[width=0.66\textwidth]{Figure_2a.pdf}\\[2pt]
{\small (a) Neonatal mortality, by birth year (base 2004)}\\[6pt]
\includegraphics[width=0.66\textwidth]{Figure_2b.pdf}\\[2pt]
{\small (b) Neonatal mortality, binned (base 2003-05)}\\[6pt]
\includegraphics[width=0.66\textwidth]{Figure_2c.pdf}\\[2pt]
{\small (c) Infant mortality, binned (base 2003-05)}
\caption{Event studies. Grid-connected minus not grid-connected births, with mother and district $\times$ birth-year fixed effects and 95\% confidence intervals (standard errors clustered by district). In panel (a) the base year is 2004, the last year before the shortfall began to rise, and dotted lines mark the 2005-07 transition.}
\label{fig:2}
\end{figure}
```
""")
body = body.replace("Figure 2a", "Figure 2(a)").replace("Figure 2b", "Figure 2(b)").replace("Figure 2c", "Figure 2(c)")
# Headings: drop manual numbers, keep declarations unnumbered
body = re.sub(r"^# \d+\. (.*)$", r"# \1", body, flags=re.M)
body = re.sub(r"^## \d+\.\d+ (.*)$", r"## \1", body, flags=re.M)
for h in ["Declaration of competing interests", "Funding", "Ethics statement", "Pre-registration and deviations",
          "CRediT authorship contribution statement", "Data availability",
          "Declaration of generative AI and AI-assisted technologies in the manuscript preparation process"]:
    body = body.replace(f"# {h}\n", f"# {h} {{.unnumbered}}\n")
body = body.replace("$$y_{bmdt} = \\beta \\, (\\text{Grid}_m \\times \\text{Shortfall}_b) + \\mu_m + \\lambda_{dt} + X_b'\\gamma + u_{bmdt} \\quad (1)$$",
                    "```{=latex}\n\\begin{equation}\ny_{bmdt} = \\beta \\, (\\text{Grid}_m \\times \\text{Shortfall}_b) + \\mu_m + \\lambda_{dt} + X_b'\\gamma + u_{bmdt} \\label{eq:1}\n\\end{equation}\n```")

# Appendix
appx = "\n\n```{=latex}\n\\appendix\n\\section{Additional tables}\n\\setcounter{table}{0}\n```\n\n"
for var, lab in [("tab6", "a1"), ("taba1", "a2"), ("taba2", "a3"), ("taba3", "a4"), ("taba4", "a5"), ("taba5", "a6"), ("taba6", "a7"), ("taba8", "a8")]:
    appx += table_md(ns[var], lab) + "\n\n"

md = body.split("# Declaration of competing interests")[0]
decl = "# Declaration of competing interests" + body.split("# Declaration of competing interests")[1]
(OUT / "_body.md").write_text(md)
(OUT / "_decl.md").write_text(decl)
(OUT / "_appx.md").write_text(appx)


def pandoc(fn):
    return subprocess.run(["pandoc", str(OUT / fn), "-f", "markdown+tex_math_dollars+raw_tex", "-t", "latex",
                           "--wrap=none"], capture_output=True, text=True, check=True).stdout


tex_body, tex_decl, tex_appx = pandoc("_body.md"), pandoc("_decl.md"), pandoc("_appx.md")
fix = lambda t: t.replace("ZZNOTESTART", "{\\footnotesize\\noindent").replace("ZZNOTEEND", "\\par}")
tex_body, tex_appx = fix(tex_body), fix(tex_appx)
small = lambda t: t.replace("\\begin{longtable}", "{\\small\\begin{longtable}").replace("\\end{longtable}", "\\end{longtable}}")
tex_body, tex_appx = small(tex_body), small(tex_appx)
for f in ["_body.md", "_decl.md", "_appx.md"]:
    (OUT / f).unlink()


def esc(t):
    parts = re.split(r"(https?://\S+)", t)
    o = []
    for p in parts:
        if p.startswith("http"):
            p = p.rstrip(".")
            o.append("\\url{" + p + "}")
        else:
            o.append(p.replace("\\", "\\textbackslash{}").replace("&", "\\&").replace("%", "\\%")
                     .replace("_", "\\_").replace("#", "\\#").replace("$", "\\$"))
    return "".join(o)


bibtex = "\\begin{thebibliography}{99}\n" + "\n".join(f"\\bibitem{{{k}}} {esc(bib[k])}" for k in order) + "\n\\end{thebibliography}\n"
abs_tex = pandoc_abs = subprocess.run(["pandoc", "-f", "markdown", "-t", "latex", "--wrap=none"], input=abstract,
                                      capture_output=True, text=True, check=True).stdout
kw_tex = " \\sep ".join(kw)
jel_tex = ", ".join(jel.split(", "))
tex = rf"""\documentclass[preprint,12pt]{{elsarticle}}
\usepackage{{amsmath,amssymb}}
\usepackage{{graphicx}}
\usepackage{{longtable,booktabs,array,calc}}
\usepackage{{lineno}}
\usepackage[hidelinks]{{hyperref}}
\usepackage{{url}}
\usepackage[margin=2.5cm]{{geometry}}
\setlength{{\LTcapwidth}}{{\textwidth}}
\providecommand{{\tightlist}}{{\setlength{{\itemsep}}{{0pt}}\setlength{{\parskip}}{{0pt}}}}
\renewcommand{{\arraystretch}}{{1.1}}
\makeatletter\def\ps@pprintTitle{{\let\@oddhead\@empty\let\@evenhead\@empty\def\@oddfoot{{\centerline{{\thepage}}}}\let\@evenfoot\@oddfoot}}\makeatother
\journal{{Economics \& Human Biology}}
\begin{{document}}
\begin{{frontmatter}}
\title{{{title}}}
\author[lums]{{Muhammad Shahwali Najmi\corref{{cor1}}}}
\ead{{26020306@lums.edu.pk}}
\author[lums]{{Muhammad Hasaan Haroon}}
\cortext[cor1]{{Corresponding author.}}
\affiliation[lums]{{organization={{Department of Economics, Lahore University of Management Sciences (LUMS)}},
  addressline={{DHA, Lahore Cantt.}}, city={{Lahore}}, postcode={{54792}}, country={{Pakistan}}}}
\begin{{abstract}}
{abs_tex}
\end{{abstract}}
\begin{{keyword}}
{kw_tex}
\JEL {jel_tex}
\end{{keyword}}
\end{{frontmatter}}
\linenumbers
{tex_body}
{tex_decl}
{bibtex}
{tex_appx}
\end{{document}}
"""
tex = tex.replace("\\JEL", "\\par\\textit{JEL:}")
(OUT / "manuscript.tex").write_text(tex)
r = subprocess.run(["tectonic", "-X", "compile", "manuscript.tex"], cwd=OUT, capture_output=True, text=True)
print(r.stdout[-1500:], r.stderr[-3000:])
print("pdf:", (OUT / "manuscript.pdf").exists())
