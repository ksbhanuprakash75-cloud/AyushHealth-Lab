# Updated web application: Ayush Health Lab AI

For Kaggle + SQLite setup and case ring charts, follow WEB_SETUP.md. The original notes below describe the standalone generated-data C++ benchmark and demo, not the new web dataset.

# AyushHealth DSA

**Assignment:** Comparative Evaluation of AVL Trees and Hash Tables for Fast Patient Health Record Lookup in Ayushman Bharat.

## Mac‌ನಲ್ಲಿ ಮೊದಲಿನಿಂದ run ಮಾಡುವ ವಿಧಾನ

1. ZIP download ಮಾಡಿ. Finderನಲ್ಲಿ ಅದನ್ನು double-click ಮಾಡಿ. `AyushHealth-DSA` folder ಕಾಣುತ್ತದೆ.
2. Spotlight ತೆಗೆಯಲು **Command + Space** ಒತ್ತಿ. **Terminal** ಹುಡುಕಿ ಮತ್ತು ತೆರೆಯಿರಿ.
3. ZIP Downloadsನಲ್ಲಿ ಇದ್ದರೆ ಈ command ಬಳಸಿ. ಬೇರೆ ಜಾಗದಲ್ಲಿದ್ದರೆ `cd ` ಎಂದು type ಮಾಡಿ, folder ಅನ್ನು Terminalಗೆ drag ಮಾಡಿ, Enter ಒತ್ತಿ.
   ```sh
   cd ~/Downloads/AyushHealth-DSA
   ls
   ```
   `main.cpp`, `charts.py` ಮತ್ತು `README.md` ಕಾಣಬೇಕು.
4. Compiler ಪರೀಕ್ಷಿಸಿ.
   ```sh
   c++ --version
   ```
   Compiler command ಸಿಗದಿದ್ದರೆ `xcode-select --install` ಬಳಸಿ. Installation ಮುಗಿದ ಮೇಲೆ ಮತ್ತೆ compiler command ಪ್ರಯತ್ನಿಸಿ.
5. Program compile ಮಾಡಿ.
   ```sh
   c++ -std=c++17 -O2 -Wall -Wextra -Wpedantic main.cpp -o ayush
   ```
   `main.cpp` source file. `ayush` compile ಆದ executable.
6. Correctness ಪರೀಕ್ಷಿಸಿ.
   ```sh
   ./ayush test
   ```
   `Self-test passed` ಬರಬೇಕು. ಇದು AVL insertion, deletion, rotations ಮತ್ತು hash collisions, resizing, lookup, duplicate update ಪರೀಕ್ಷಿಸುತ್ತದೆ.
7. Demo run ಮಾಡಿ.
   ```sh
   ./ayush demo
   ```
   Prompt ಬಂದಾಗ `1025` type ಮಾಡಿ Enter ಒತ್ತಿ. ಎರಡೂ indexಗಳು ಒಂದೇ ರೋಗಿಯ ಹೆಸರನ್ನು ಮತ್ತು ವಯಸ್ಸನ್ನು ತೋರಿಸುತ್ತವೆ. `10001` ಕೊಟ್ಟರೆ `Record not found` ಬರುತ್ತದೆ. ಒಂದೊಂದು ID ಕೊಡಿ. ಹೊರಬರಲು `0` ಕೊಡಿ.
8. Quick benchmark ಬೇಕಿದ್ದರೆ `./ayush quick` ಚಲಾಯಿಸಿ. Assignmentಗಾಗಿ ಎಲ್ಲ dataset sizes ಬಳಸುವ ಕೆಳಗಿನ command ಚಲಾಯಿಸಿ.
   ```sh
   ./ayush benchmark
   ```
   Output `results/benchmark.csv`ನಲ್ಲಿ ಬರೆಯುತ್ತದೆ. Quick ಮತ್ತು full run ಎರಡೂ ಅದೇ CSVಯನ್ನು overwrite ಮಾಡುತ್ತವೆ.
9. CSV ಅನ್ನು Numbers ಅಥವಾ Excelನಲ್ಲಿ ತೆಗೆಯಲು `open results/benchmark.csv` ಬಳಸಿ. Browserನಲ್ಲಿ charts ನೋಡಲು ಈ commands ಬಳಸಿ.
   ```sh
   python3 charts.py
   open results/charts.html
   ```
   Chartsಗೆ Python 3 ಬೇಕು. ಹೆಚ್ಚುವರಿ packages ಬೇಕಾಗುವುದಿಲ್ಲ. CSV ಬದಲಾಗಿದಾಗ chart command ಮತ್ತೆ ಚಲಾಯಿಸಿ. ZIPನಲ್ಲಿರುವ charts ಮತ್ತು CSV ಒಂದು ಪೂರ್ಣ sample runನ ಫಲಿತಾಂಶಗಳು.

## ಯಾವ ಭಾಗ ಹೇಗೆ connect ಆಗುತ್ತದೆ?

1. `dataset()` ಪ್ರತಿಯೊಂದು `Patient` recordಗೆ ID, ಮಾದರಿ ಹೆಸರು ಮತ್ತು ವಯಸ್ಸನ್ನು ನೀಡುತ್ತದೆ. `1025` ಒಂದು ಕೃತಕ patient ID.
2. `demo()` ಅಥವಾ `benchmark()` ಒಂದೇ ದಾಖಲೆಗಳನ್ನು ಎರಡೂ data structuresಗೆ ಸೇರಿಸುತ್ತದೆ. ಎರಡೂ indexಗಳು ಒಂದೇ ಮೂಲ Patient recordಗೆ reference ಇಡುತ್ತವೆ. ಇದು local terminal project. Database, API, ABHA login ಅಥವಾ web server setup ಬೇಕಾಗುವುದಿಲ್ಲ.
3. `AVL::find()` IDಗಳನ್ನು ಹೋಲಿಸಿ ಮರದ ಎಡ ಅಥವಾ ಬಲಕ್ಕೆ ಹೋಗುತ್ತದೆ. Insert ಮತ್ತು delete ನಂತರ rotations ಮೂಲಕ ಸಮತೋಲನ ಕಾಪಾಡುತ್ತದೆ.
4. `HashTable::find()` IDಯ bucket ಕಂಡುಹಿಡಿದು ಆ bucketನ linked list ಪರಿಶೀಲಿಸುತ್ತದೆ. ದಾಖಲೆಗಳನ್ನು ಸೇರಿಸುವಾಗ load threshold ಮೀರಿದರೆ buckets ಸಂಖ್ಯೆಯನ್ನು ದ್ವಿಗುಣಗೊಳಿಸಿ entries ಅನ್ನು ಮರುಹಂಚುತ್ತದೆ.
5. `benchmark()` ಎರಡೂ indexಗಳಿಗೆ ಒಂದೇ insertion order ಮತ್ತು ಒಂದೇ search IDs ನೀಡಿ, measurements ಅನ್ನು CSVಗೆ ಬರೆಯುತ್ತದೆ. `charts.py` CSVಯಿಂದ browserನಲ್ಲಿ ತೆರೆಯಬಹುದಾದ charts ಸೃಷ್ಟಿಸುತ್ತದೆ.

## Benchmark ಅನ್ನು reportನಲ್ಲಿ ಹೇಗೆ ವಿವರಿಸಬೇಕು?

- Dataset sizes 10,000, 50,000, 1,00,000, 2,50,000 ಮತ್ತು 5,00,000.
- Hash load threshold 0.50, 0.75 ಮತ್ತು 1.50. ನಿಜವಾದ final load ಎಂದರೆ records ÷ buckets. Separate chainingನಲ್ಲಿ ಅದು 1ಕ್ಕಿಂತ ಹೆಚ್ಚಿರಬಹುದು.
- ಪ್ರತಿಯೊಂದು comparisonಗೆ 1 ಲಕ್ಷ lookups. ಅರ್ಧ IDs datasetನಲ್ಲಿ ಇವೆ. ಉಳಿದ ಅರ್ಧ datasetನ ಹೊರಗಿವೆ. ಒಂದೇ query batch ಅನ್ನು ಐದು ಬಾರಿ ಓಡಿಸಿ ಪ್ರತಿ batchನ ಸರಾಸರಿ ns/lookup ಲೆಕ್ಕಿಸಿ, ಐದು ಸರಾಸರಿಗಳ ಮಧ್ಯದ ಮೌಲ್ಯವನ್ನು CSVಯಲ್ಲಿ ಕೊಡುತ್ತದೆ. Build ಸಮಯ ಒಂದು measurement.
- Memory ಸಂಖ್ಯೆಗಳು indexನ ಅಂದಾಜು bytes. AVLಗೆ nodeಗಳು, hashಗೆ bucket array ಮತ್ತು entries ಸೇರುತ್ತವೆ. ಎರಡೂ ಹಂಚಿಕೊಳ್ಳುವ patient records, allocator overhead ಮತ್ತು resize ಸಮಯದ ತಾತ್ಕಾಲಿಕ peak memory ಪ್ರತ್ಯೇಕವಾಗಿವೆ.
- Hash collision count ಎಂದರೆ insert ಮಾಡುವ ಕ್ಷಣದಲ್ಲಿ ಅದರ bucketನಲ್ಲಿ ಈಗಾಗಲೇ ಒಂದು entry ಇದ್ದ insertಗಳ ಸಂಖ್ಯೆ. AVL rotation countನಲ್ಲಿ double rotation ಎರಡು rotations ಆಗಿ ಎಣಿಕೆಯಾಗುತ್ತದೆ.
- Build ಸಮಯ, search ಸಮಯ ಮತ್ತು memory charts ನೋಡಿ. Threshold ಬದಲಾದಾಗ memory ಮತ್ತು collisions ಹೇಗೆ ಬದಲಾಗುತ್ತವೆ ಎಂಬುದನ್ನು ಬರೆಯಿರಿ. ನಿಮ್ಮ Macನಲ್ಲಿ ಬಂದ measurements ಬಳಸಿ. Timings hardware ಮತ್ತು run ಪ್ರಕಾರ ಬದಲಾಗಬಹುದು.

| Lookup case | AVL Tree | Separate-chaining Hash Table |
|---|---|---|
| Best | O(1), rootನಲ್ಲಿ ID ಸಿಕ್ಕಿದರೆ | O(1), ಮೊದಲ entryಯಲ್ಲಿ ID ಸಿಕ್ಕಿದರೆ |
| Average | O(log n) | ಸರಿಯಾಗಿ ಹಂಚುವ hashಗೆ O(1 + α), ಇಲ್ಲಿ α ಎಂದರೆ load factor |
| Worst | O(log n) | O(n), ಎಲ್ಲಾ keys ಒಂದೇ bucket ಸೇರಿದರೆ |

ಈ Big-O table ತಾತ್ವಿಕ lookup bounds ಕೊಡುತ್ತದೆ. CSVಯಲ್ಲಿ random mixed-query benchmark ಇದೆ. ಒಂದೇ bucketಗೆ ಎಲ್ಲಾ IDs ಬೀಳುವ worst caseಗೆ ಇಲ್ಲಿ ಪ್ರತ್ಯೇಕ timing ಮಾಡಿಲ್ಲ. Hash table resize ಒಂದು operation ಆಗಿ O(n) ತೆಗೆದುಕೊಳ್ಳಬಹುದು.
