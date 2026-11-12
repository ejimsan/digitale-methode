# Oracc × eBL — Lemma Identification and Mapping

## 1. Databases and analyser

**Data snapshot: 15 October 2026**

- Oracc — `oracc.jsonl.gz`
- eBL Dictionary — `ebl_woerterbuch.jsonl.gz`
- eBL Corpus — `ebl_korpus.jsonl.gz`
- eBL Manuscripts — `ebl_korpus_manuskripte.jsonl.gz`

**Additional analyser:** BabyLemmatizer 2.2, model `babylonian-1st`.

**AI use:** Generative AI assisted with coding.

## 2. Workflow

**Word mode:** Enter **1–12 words or forms**, one per line.

**Text ID mode:** Enter an Oracc Text ID to inspect word-by-word annotations and eBL correspondences, including single, multiple or missing matches.

The diagram shows the word-based lemma-identification and mapping workflow, from the input form to the final Oracc and eBL selections.

```mermaid
flowchart TD
    A["Enter words or written forms"] --> O["Oracc: search citation forms and attested written forms"]
    A --> E["eBL: search headwords and Other forms"]
    E --> EK["Keep available eBL candidates"]

    O --> Q{"Direct non-name match?"}
    Q -->|Yes| OC["Keep direct Oracc candidates"]
    Q -->|No match or names only| F["Expand search to similar citation forms and written forms"]
    F --> OC

    A -. Extended version .-> B["BabyLemmatizer independently predicts a lemma"]
    B --> V{"Predicted citation form exists in local Oracc inventory?"}
    V -->|Yes| BA["Add or mark Oracc candidate: analyser suggestion, unverified"]
    V -->|No or analyser unavailable| SKIP["Keep ordinary lookup results"]

    OC --> L["Display Oracc and eBL candidates"]
    EK --> L
    BA --> L
    SKIP --> L

    L --> S["User selects an Oracc analysis"]
    S --> M["Map using citation form, guide word and dictionary evidence"]
    M --> T1["Type 1: direct main-entry correspondence"]
    M --> T2["Type 2: Other form or explicit oraccWords correspondence"]
    T2 -->|Follow derivedFrom where available| T3["Type 3: additional upstream entry"]

    T1 --> EL["Show linked eBL candidates alongside retained results"]
    T2 --> EL
    T3 --> EL
    EL --> ES["User selects an eBL entry"]
    ES --> R["Reverse lookup: find corresponding local Oracc analyses"]
    R --> U["Merge into the same Oracc list; user reviews additions"]
    U --> END["Confirm final lemma selections"]
```

## 3. The three mapping types

The central step is connecting an Oracc analysis to an eBL entry: the three types distinguish direct correspondence, an alternative-form link, and an upstream word-family link.

| Colour | Type | Basis | Example |
|---|---|---|---|
| Black | **1 — Direct** | Main-entry correspondence | `qātu[hand]N → qātu I` |
| Blue | **2 — Alternative** | Other form or explicit `oraccWords` correspondence | `wasmu[fitting]AJ → asmu I` |
| Green | **3 — Upstream** | Additional entry reached through `derivedFrom` | `asmu I → asāmu I` |

## 4. References

- Bach, Johannes. 2020. *Untersuchungen zur transtextuellen Poetik assyrischer herrschaftlich-narrativer Texte*. SAAS 30. Helsinki.
- Sahala, Aleksi, and Krister Lindén. 2023. “A Neural Pipeline for POS-tagging and Lemmatizing Cuneiform Languages.” *Proceedings of the Ancient Language Processing Workshop*. Varna, 203–212. [Article](https://aclanthology.org/2023.alp-1.23/).
- Cobanoglu, Y., et al. 2024. “Transliterated Cuneiform Tablets of the Electronic Babylonian Library Platform.” *Journal of Open Humanities Data* 10, article 19. [DOI](https://doi.org/10.5334/johd.148).

## 5. How to start

### Without the analyser

Install **Python 3.10+**, unzip the package and keep the data folder.

| System | Open the program |
|---|---|
| **macOS** | Open Terminal, type `bash ` (with a space), drag `3_oracc/Start.command` into Terminal, then press Return. |
| **Windows** | Open the `3_oracc` folder, open Terminal or PowerShell there, and run `py -3 app.py`. |

The program opens in your browser. Keep the terminal window open.

### With the analyser

Open the provided link in your browser.