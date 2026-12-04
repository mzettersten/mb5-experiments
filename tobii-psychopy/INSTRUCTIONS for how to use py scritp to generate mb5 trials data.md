# How to Run generate_mb5_trials_data.py

## Quick Start

### Step 1: Open Terminal
- **macOS/Linux**: Press `Cmd + Space`, type `Terminal`, press Enter
- **Windows**: Press `Win + R`, type `cmd`, press Enter

### Step 2: Navigate to the script directory
```bash
cd /path/to/mb5-experiments/tobii-psychopy
```
(Replace `/path/to/mb5-experiments/` with the actual location of the repository on your computer)

### Step 3: Run the script
```bash
python3 generate_mb5_trials_data.py
```

### Step 4: Answer the prompts

**Prompt 1: Enter path to the data directory**
```
Example: /path/to/my/data
         or: C:\Users\YourName\Data  (Windows)
```
Type the full path where your CSV files are located.

**Prompt 2: Enter lab_id**
```
Example: lab_01
```
Enter any identifier for your lab (e.g., Lab_A, MB5_01, etc.).

**Prompt 3: Enter familiarization_type**
```
1) infant-controlled
2) fixed-length
```
Type `1` or `2`, then press Enter.

**Prompt 4: Overwrite if file exists?**
```
/path/to/data/mb5_trial_data.csv already exists. Overwrite? [y/N]:
```
Type `y` to overwrite, or `N` to cancel.

### Step 5: Check the output
When done, you'll see:
```
✓ Saved 12 rows to /path/to/data/mb5_trial_data.csv
```

The output file will be created in the same directory as your input CSV files.

---

## Full Example

```bash
$ cd /path/to/mb5-experiments/tobii-psychopy
$ python3 generate_mb5_trials_data.py
Enter path to the data directory: /path/to/my/data
Enter lab_id: Lab_01
Enter familiarization_type - 1) infant-controlled, 2) fixed-length: 1

Processing files in: /path/to/my/data
✓ Saved 12 rows to /path/to/my/data/mb5_trial_data.csv
```

---

## Processing Multiple Directories

You can run the script multiple times with different directories:

```bash
python3 generate_mb5_trials_data.py
# First run - enter directory 1
# Output: mb5_trial_data.csv (in directory 1)

python3 generate_mb5_trials_data.py
# Second run - enter directory 2
# Output: mb5_trial_data.csv (in directory 2)
```

---

## What It Does

The script will:

1. **Find all file pairs** in your directory:
   - Looks for files like: `experiment.csv` and `experiment_rawgaze.csv`
   - Pairs them automatically based on filename

2. **Process each pair**:
   - Loads both experiment metadata and raw gaze data
   - Extracts trial-level information
   - Deduplicates rows

3. **Generate output**:
   - Creates: `mb5_trial_data.csv`
   - Location: Same directory as input files
   - Format: One row per trial with all timing and participant data

4. **Report results**:
   - Shows success message with row count
   - Lists any unmatched files (if applicable)
   - Lists any processing errors (if applicable)

---

## Troubleshooting

### "No .csv files found in [path]"
- Check that you typed the correct path
- Verify CSV files are actually in that directory
- Use `ls -la /path/to/check/` to list files

### "Familiarization_type cannot be empty"
- Must choose `1` or `2`
- Cannot leave blank

### "lab_id cannot be empty"
- Must enter something (any text is fine)
- Cannot leave blank

### "No trial data generated"
- Check that CSV files are paired correctly:
  - `basename.csv` and `basename_rawgaze.csv` (same basename)
- Both files must be in the directory

### Python not found?
- Try `python3` instead of `python`
- If that doesn't work: `brew install python3`

---

## File Requirements

Your data directory should contain pairs of CSV files:

```
/path/to/data/
├── participant_001.csv
├── participant_001_rawgaze.csv
├── participant_002.csv
├── participant_002_rawgaze.csv
└── ...
```

The script will automatically:
- Match `participant_001.csv` with `participant_001_rawgaze.csv`
- Match `participant_002.csv` with `participant_002_rawgaze.csv`
- Process all pairs
- Create: `mb5_trial_data.csv` in `/path/to/data/`

---

## Output File Details

**Filename**: `mb5_trial_data.csv`

**Location**: Same directory as input CSV files

**Content**: One row per trial with these columns:
- lab_id
- participant_id
- familiarization_type
- trial_num
- familiarization_condition
- familiar_stimulus_filename
- novel_stimulus_filename
- familiarization_stimulus_screen_time (ms)
- familiarization_stimulus_looking_time (ms)
- test_1_novel_stimulus_side
- test_1_looking_time_novel (ms)
- test_1_looking_time_familiar (ms)
- test_1_trial_time (ms)
- test_2_novel_stimulus_side
- test_2_looking_time_novel (ms)
- test_2_looking_time_familiar (ms)
- test_2_trial_time (ms)
- trial_error
- trial_error_info
- notes

All timing values are in **milliseconds**.

---

## Questions?

Check the documentation:
- `TWO_FILE_STRATEGY.md` - How the two files work together
- `IMPLEMENTATION_COMPLETE.md` - What was changed
- `VERIFICATION.txt` - Test results
