# Module 3: lemma expansion and text search

Enter one or more Akkadian words, choose possible lemmas, and find their
expressions in the local eBL and Oracc texts through Module 1.

## Workflow

```mermaid
flowchart TD
    A[Enter one word] --> B[Direct dictionary lookup]
    A --> C[BabyFST analysis]
    B --> D[Merge Type 1 candidates]
    C --> D
    D --> E[Select starting lemmas]
    E --> F[Add Type 2 and Type 3 candidates]
    F --> G[Select final search entries]
    G --> H{Add another word?}
    H -->|Yes| A
    H -->|No| I[Build all candidate combinations]
    I --> J[Search texts through Module 1]
    J --> K[Show original expressions and save results]
```

There are two selections per word: first choose the starting lemmas, then
choose the final search entries after expansion. Press Enter to select all.
The final selection also accepts ranges such as `2-5`.

After each word, enter `y` to add another; `n` or Enter starts the text search.

## Candidate types

| Type | Colour | How candidates are found |
|---|---|---|
| 1 | Black | Direct lookup and FST lemma matches, including upward tracing through recorded eBL relations |
| 2 | Blue | FST-generated non-finite forms matched against Oracc entries or the selected eBL entry's derived list |
| 3 | Green | One step through recorded eBL parent/child relations, with explicit Oracc links |

Repeated entries are merged with priority Type 1 > Type 2 > Type 3. Cross-dictionary links use recorded eBL correspondences. 

## Files and placement

Keep `3_oracc` beside the course folders `1_konkordanz` and `daten`.
The program reads the shared data and calls
`../1_konkordanz/keyword_in_context_2.py` directly.

| File | Purpose |
|---|---|
| `lemma_program.py` | Main entry point: input, selections and overall workflow |
| `dictionary.py` | Load dictionaries, interpret keyboard spelling and find Type 1 candidates |
| `morphology.py` | Call BabyFST, expand Type 2/3 and merge duplicates |
| `display.py` | Display colours and handle numbered selections |
| `concordance.py` | Combine candidates, call Module 1 and export text results |
| `README.md` | Usage and installation instructions |
| `.gitignore` | Ignore generated results and Python caches |

Requires Python 3.10 or newer. Open `lemma_program.py` in your Python editor
and run it. Results are saved as TXT, CSV and JSON in `results/`.
Reports include the source, line, matching candidates and actual word forms.
Queries use local files; no third-party Python packages are required.

## Install BabyFST once per computer

You need **Foma**, which supplies the `flookup` executable, and the compiled
**BabyFST model**, which contains the Akkadian rules.

### 1. Install Foma

- **macOS:** install [Homebrew](https://brew.sh/), complete its displayed
  “Next steps”, then run `brew install foma` in Terminal.
- **Windows:** follow Microsoft's [WSL guide](https://learn.microsoft.com/en-us/windows/wsl/install)
  to install Ubuntu (`wsl --install` in administrator PowerShell; restart if
  requested). Open Ubuntu, create your Linux account, and use the Linux commands
  below. Run Python and this course program inside the same Ubuntu environment.
- **Ubuntu / Debian:** run these commands in Terminal:

  ```sh
  sudo apt update
  sudo apt install foma curl python3
  ```

Use Python 3.10 or newer. `command -v flookup` should print the executable's
location. Leave Foma where the installer puts it.

### 2. Download the model

In Terminal (the Ubuntu terminal on Windows), run:

```sh
mkdir -p "$HOME/BabyFST_runtime/BabyFST/compiled"
curl -fL "https://raw.githubusercontent.com/asahala/BabyFST/main/compiled/babyfst-2020.foma" -o "$HOME/BabyFST_runtime/BabyFST/compiled/babyfst-2020.foma"
```

The program automatically looks for the model at:

```text
~/BabyFST_runtime/BabyFST/compiled/babyfst-2020.foma
```

`~` means your own home folder: `/Users/your-name` on macOS or
`/home/your-name` on Ubuntu/WSL. It is independent of the author's computer.
The model does not need to be uploaded to the course repository.

If already installed elsewhere, use `--flookup` and `--transducer`, or set
`BABYFST_FLOOKUP` and `BABYFST_TRANSDUCER` to the actual paths.
Without FST, direct lookup and Type 3 remain available.

Sources: [Foma](https://fomafst.github.io/),
[Homebrew package](https://formulae.brew.sh/formula/foma),
[BabyFST and citation instructions](https://github.com/asahala/BabyFST).
AI assistance was used for implementation.