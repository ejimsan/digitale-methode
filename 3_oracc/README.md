# Module 3: lemma expansion and text search

## Workflow

```mermaid
flowchart TD
    A[Enter one word] --> B[Direct dictionary lookup]
    A --> C[BabyFST analysis]
    B --> D[Merge Type 1 candidates]
    C --> D
    D --> E[Select starting lemmas]
    E --> F[Expand the selected lemmas]
    F --> G[Select final Type 1, 2 and 3 entries]
    G --> H{Add another word?}
    H -->|Yes| A
    H -->|No| I[Build all candidate combinations]
    I --> J[Search texts through Module 1]
    J --> K[Show original expressions and save results]
```

There are two selections per word.

1. Choose starting lemma by Roman number.
2. After expansion, choose final entries for the text search.

| Input | Selection |
|---|---|
| `I` | All final Type 1 entries |
| `II` | All final Type 2 entries |
| `III` | All final Type 3 entries |
| `I,III` | Combine Type 1 and Type 3 |
| `2,5` or `2-5` | Specific displayed entries |
| Enter | All entries |

After each word, enter `y` to add another. Enter `n` or press Enter to start the text search.

## Type 2 

BabyFST generates non-finite forms for the selected lemma. The program compares them with the corresponding eBL lemma’s `derived` entries. When a form matches a derived entry, that entry and the rest of its group go into Type 2. The remaining derived entries go into Type 3.

The first two `derived` groups for `damāqu I` in the [eBL dictionary snapshot](../daten/ebl_woerterbuch.jsonl.gz) are shown below.

```json
{
  "_id": "damāqu I",
  "derived": [
    [
      {"lemma": ["damqu"], "homonym": "I", "notes": []},
      {"lemma": ["damqam-īnam"], "homonym": "I", "notes": []}
    ],
    [
      {"lemma": ["damqatu"], "homonym": "I", "notes": []}
    ]
  ]
}
```

## Candidate types

| Type | Colour | How candidates are found |
|---|---|---|
| 1 | Black | Direct lookup and FST lemma matches, including upward tracing through recorded eBL relations |
| 2 | Blue | `derived` groups with an entry matching a BabyFST-generated non-finite form |
| 3 | Green | One step through recorded eBL parent/child relations, with explicit Oracc links |

Repeated entries are merged with priority Type 1 > Type 2 > Type 3. Cross-dictionary links use recorded eBL correspondences.

## Files and placement

The program reads the shared data and calls `../1_konkordanz/keyword_in_context_2.py` directly.

Open `lemma_program.py` in your Python editor and run it using Python 3.10 or newer. Results are saved as TXT, CSV and JSON in `results/`. Reports include the source, line, matching candidates and actual word forms.

## Install BabyFST

### 1. Install Foma

- **macOS**. Install [Homebrew](https://brew.sh/), complete its displayed “Next steps”, then run `brew install foma` in Terminal.
- **Windows**. Follow Microsoft's [WSL guide](https://learn.microsoft.com/en-us/windows/wsl/install) to install Ubuntu. Run `wsl --install` in administrator PowerShell and restart if requested. Open Ubuntu, create your Linux account, and use the Linux commands below. Run Python and this course program inside the same Ubuntu environment.
- **Ubuntu / Debian**. Run these commands in Terminal.

  ```sh
  sudo apt update
  sudo apt install foma curl python3
  ```

Use Python 3.10 or newer. `command -v flookup` should print the executable's location. Leave Foma where the installer puts it.

### 2. Download the model

Run these commands in Terminal. On Windows, use the Ubuntu terminal.

```sh
mkdir -p "$HOME/BabyFST_runtime/BabyFST/compiled"
curl -fL "https://raw.githubusercontent.com/asahala/BabyFST/main/compiled/babyfst-2020.foma" -o "$HOME/BabyFST_runtime/BabyFST/compiled/babyfst-2020.foma"
```

The program automatically looks for the model at this path.

```text
~/BabyFST_runtime/BabyFST/compiled/babyfst-2020.foma
```

`~` means your home folder, which is `/Users/your-name` on macOS or `/home/your-name` on Ubuntu/WSL. Keep the model in this local directory.

If already installed elsewhere, use `--flookup` and `--transducer`, or set `BABYFST_FLOOKUP` and `BABYFST_TRANSDUCER` to the actual paths.

[Foma](https://fomafst.github.io/) · [Homebrew package](https://formulae.brew.sh/formula/foma) · [BabyFST and citation instructions](https://github.com/asahala/BabyFST)

AI assistance was used for coding, testing, and documentation