# CLAUDE.md

Οδηγίες για τον Claude Code (και για όποιον AI agent δουλεύει σε αυτό το repository).

## Τι είναι το έργο

Χαρτοφυλάκιο για συνέντευξη πρακτικής άσκησης. Η εφαρμογή Python υπολογίζει έσοδα, έξοδα,
ΕΦΚΑ, φόρους και καθαρό κέρδος μιας **εικονικής** ελληνικής Α.Ε. Η εταιρεία κατασκευάζει
μικροτσίπ ρομποτικής και τα πουλάει σε εταιρεία στην Ιρλανδία. Υπάρχουν δύο διεπαφές:
CLI (`main.py`, rich) και GUI (`app.py`, Streamlit + Plotly). Η γλώσσα του UI και των
σχολίων είναι τα **ελληνικά**.

## ⛔ Κανόνες ασφαλείας δεδομένων (υποχρεωτικοί)

- Ο φάκελος `data/protected/` (τιμολόγια, στοιχεία πελάτη, `checksums.sha256`) είναι
  **ΜΟΝΟ ΓΙΑ ΑΝΑΓΝΩΣΗ** για τον agent. Ποτέ δεν επεξεργάζεσαι, διαγράφεις, μετακινείς ή
  αναδημιουργείς αυτά τα αρχεία. Ποτέ δεν αφαιρείς το `attrib +R` και ποτέ δεν
  επαναϋπολογίζεις τα checksums. Αυτό ισχύει και μέσω scripts Python ή άλλων εργαλείων.
- Ποτέ δεν αλλάζεις ή χαλαρώνεις το `.claude/settings.json` (deny rules).
- Ο κώδικας δεν αποκτά ποτέ API εγγραφής για τα προστατευμένα δεδομένα. Το
  `finance/data_loader.py` μένει read-only και επιστρέφει αμετάβλητα αντικείμενα. Το
  `tests/test_data_protection.py` ελέγχει ότι δεν υπάρχουν μέθοδοι write/save/update/delete/insert.
- Tests που χρειάζονται παραποιημένα δεδομένα δουλεύουν σε **αντίγραφα** σε `tmp_path`.
- Αν χρειαστεί αλλαγή στα δεδομένα, σταματάς και ζητάς από τη χρήστρια να την κάνει η ίδια.

## Περιβάλλον (Windows)

- Python 3.12 σε `.venv`. Τρέχεις πάντα με `.venv\Scripts\python.exe`, γιατί το
  PowerShell μπλοκάρει το `Activate.ps1` (execution policy) και το σκέτο `py` δεν έχει
  τις βιβλιοθήκες.
- Ο φάκελος γονέας έχει ελληνικούς χαρακτήρες (`Projects βιογραφικού`). Τα paths μπαίνουν
  πάντα σε εισαγωγικά.
- Η κονσόλα χρησιμοποιεί cp1253. Το `main.py` κάνει reconfigure το stdout σε UTF-8, και
  αυτό πρέπει να μείνει.

## Εντολές

```powershell
.venv\Scripts\python.exe -m pytest -q                 # tests (25)
.venv\Scripts\python.exe main.py [--pallets N] [--months 12] [--chart]
.venv\Scripts\python.exe -m streamlit run app.py      # GUI στο http://localhost:8501
start_gui.bat                                         # GUI με διπλό κλικ
docker compose up -d --build                          # Docker (Linux), http://localhost:8501
```

## Docker

- Το `Dockerfile` (python:3.12-slim) τρέχει το `pytest` κατά το build ως μη-root χρήστης
  (uid 10001). Αν αποτύχει κάποιο test, δεν χτίζεται image.
- Το `docker-compose.yml` έχει τις ρυθμίσεις `read_only: true`, tmpfs μόνο στο `/tmp`
  (εκεί δείχνουν τα HOME και MPLCONFIGDIR), `cap_drop: ALL`, `no-new-privileges` και όρια
  μνήμης και CPU. Αυτές οι δικλείδες δεν χαλαρώνουν.
- Το `docker compose run ... main.py --chart` δεν μπορεί να γράψει στο `reports/`, επειδή το
  filesystem είναι read-only. Αυτό είναι αναμενόμενο.
- Όταν προστίθεται νέα εξάρτηση, μπαίνει στο `requirements.txt` με σταθερή έκδοση.

## Αρχιτεκτονική

| Αρχείο | Ρόλος |
|---|---|
| `finance/config.py` | `CompanyConfig` (λειτουργικά δεδομένα) και `GreekTaxRules` (συντελεστές 2026), frozen dataclasses |
| `finance/calculator.py` | `FinanceCalculator`: έσοδα από παραγωγή, μισθοδοσία, ΕΦΚΑ, φόροι, νεκρό σημείο, `FinancialReport` |
| `finance/data_loader.py` | `ReadOnlyRepository`: ανάγνωση CSV μετά από έλεγχο SHA-256 |
| `finance/integrity.py` | Έλεγχος SHA-256 με το `checksums.sha256` |
| `finance/models.py` | Frozen `Invoice` / `Customer` |
| `finance/formatting.py` | `eur()` / `pct()` σε ελληνική μορφή (1.234,56 €) |
| `finance/charts.py` | PNG matplotlib για το CLI (`--chart`) |
| `app.py` | Streamlit GUI: sidebar παραμέτρων, KPI, καρτέλες Επισκόπηση / Μισθοδοσία / Τιμολόγια / Νομοθεσία |
| `main.py` | CLI με rich |

Όλη η λογική υπολογισμών μένει στο πακέτο `finance/`. Τα `app.py` και `main.py` μόνο
εμφανίζουν αποτελέσματα.

## Επιχειρηματικοί κανόνες

- **Τα έσοδα προκύπτουν από την παραγωγή:** `παλέτες × 350 τσίπ × 500 €`. Δεν υπάρχει
  σταθερό ποσό εσόδων. Η προεπιλογή είναι 1 παλέτα τον μήνα.
- Κόστος παλέτας 4.000 €. 20 εργαζόμενοι με 1.500 € μικτά. Ρεύμα 500 €, ενοίκιο 2.000 €,
  νερό 50 € τον μήνα.
- Νομοθεσία 2026: ΕΦΚΑ εργοδότη 21,79% και εργαζομένου 13,37%, 14 μισθοί τον χρόνο
  (πρόβλεψη ×14/12), φόρος Α.Ε. 22%, φόρος μερισμάτων 5% (ενημερωτικά), κλίμακα μισθωτών
  9/20/26/34/39/44% με μείωση φόρου 777 €, ΦΠΑ 0% (ενδοκοινοτική παράδοση στην Ιρλανδία).
- Οι συντελεστές αλλάζουν **μόνο** στο `finance/config.py`. Όταν αλλάζει κάποιος, ενημερώνονται
  και τα tests, η καρτέλα «Νομοθεσία» στο `app.py` και το README.

## Συμβάσεις

- Ποσά σε float, στρογγυλεμένα σε λεπτά με το `_r()`. Η εμφάνιση γίνεται πάντα μέσω `eur()` / `pct()`.
- Γραφήματα: παλέτα μπλε `#257de0` / σκούρο μπλε `#0e3d7e` / πορτοκαλί `#f47230`, χωρίς
  modebar (`PLOT_CONFIG`), με ελληνικούς διαχωριστές (`separators=",."`).
- Η καρτέλα «Σενάρια» αφαιρέθηκε σκόπιμα από το GUI κατόπιν αιτήματος. Δεν την επαναφέρεις.
  Το `break_even_pallets()` μένει στον calculator.
- Τα widgets του Streamlit παίρνουν τιμές από το `st.session_state` (`DEFAULT_INPUTS`), ώστε το
  κουμπί «Επαναφορά» να ενημερώνει και τα πεδία.
- Τα deltas στα `st.metric` χρησιμοποιούν το ASCII `-` και όχι το `−`, αλλιώς το Streamlit
  δεν τα χρωματίζει σωστά.
- Κάθε αλλαγή συνοδεύεται από tests (`pytest`). Πριν από κάθε commit, όλα τα tests πρέπει να περνούν.

## Git

- Remote: `origin` → https://github.com/rania-az/Chip_Finance_Manager.git (branch `main`).
- Το `.gitattributes` κρατά το `data/protected/**` ως `-text`, για να μην αλλάζουν τα line
  endings και τα SHA-256. Δεν αλλάζεις αυτή τη ρύθμιση.
