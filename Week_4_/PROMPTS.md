# Prompts Log

Log every prompt used during the GitHub Copilot workflow. Earlier prompts for the initial generator and module implementation are not available in this chat history, so they are marked as unrecorded rather than reconstructed.

| # | Step | Mode (`inline` / `Ask` / `Plan` / `Agent`) | Model | Prompt (exact text, or status if unavailable) | Outcome (`accepted` / `edited` / `rejected`) | Notes |
|---|------|--------------------------------------------|-------|----------------------------------------------|---------------------------------------------|-------|
| 1 | Data generator (`make_data.py`) | Not recorded | Not recorded | Not available in this chat history | Not recorded | Recover from the original Copilot session if required. |
| 2 | Module implementation (`reorder_alert.py`) | Not recorded | Not recorded | Not available in this chat history | Not recorded | Recover from the original Copilot session if required. |
| 3 | Explanation / review question | `Ask` | `mai-code-2-flash` | `how to complete PROMPTS , CRITIQUE` | `accepted` | Asked how to complete the project documentation templates. |
| 4 | Updating specification | `Agent` | `gpt-6-luna` | `if tehre's some thing should be c hanged here change and fix what is needed and give me whole code for this file again` (the full SPEC.md text was included before this instruction) | `edited` | Clarified the documented CLI precedence, output formatting, and invalid-row behavior. |
| 5 | Adding CLI input support | `Agent` | `gpt-6-luna` | `if there's some thing should be changed here change it and adjust and apply adjustnmnet to the file` (the full reorder_alert.py text was included before this instruction) | `edited` | Added `--input` while preserving positional and default paths; updated missing-SKU warnings. |
| 6 | Updating README | `Agent` | `gpt-6-luna` | `adjust what is needed and add to the file and apply` (the README content was included before this instruction) | `edited` | Documented CLI usage, output, invalid rows, and exit codes. |
| 7 | Completing this prompts log | `Agent` | `gpt-6-luna` | `do the same as I asked before` (the existing PROMPTS.md content was included before this instruction) | `edited` | Replaced placeholders with verifiable entries and marked unavailable history honestly. |
| 8 | Completing code critique | `Agent` | `gpt-6-luna` | `do the same as before` (the full CRITIQUE.md content was included before this instruction) | `edited` | Added evidence-based findings, recorded verified changes, and marked unresolved issues. |
| 9 | Reviewing the data generator | `Agent` | `gpt-6-luna` | `do the same` (the full make_data.py content was included before this instruction) | `edited` | Fixed shared mutable tricky-row dictionaries and verified determinism and row count. |
