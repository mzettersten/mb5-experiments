"""Build a trial-level data file (one row per trial) from paired MB5 PsychoPy/Tobii csv files.

Usage:  python generate_mb5_trials_data.py
You will be prompted for the data directory, lab_id, and familiarization_type.
Processes all paired files (basename.csv + basename_rawgaze.csv) and outputs to same directory.
"""
import glob
import os
import re
from pathlib import Path

import numpy as np
import pandas as pd

TRIAL_DATA_COLUMNS = ['lab_id', 'participant_id', 'familiarization_type', 'trial_num', 'familiarization_condition',
    'familiar_stimulus_filename', 'novel_stimulus_filename', 'familiarization_stimulus_screen_time',
    'familiarization_stimulus_looking_time', 'test_1_novel_stimulus_side', 'test_1_looking_time_novel',
    'test_1_looking_time_familiar', 'test_1_trial_time', 'test_2_novel_stimulus_side', 'test_2_looking_time_novel',
    'test_2_looking_time_familiar', 'test_2_trial_time', 'trial_error', 'trial_error_info', 'notes']

DURATION_COLUMNS = ['familiarization_stimulus_screen_time', 'familiarization_stimulus_looking_time',
    'test_1_looking_time_novel', 'test_1_looking_time_familiar', 'test_1_trial_time',
    'test_2_looking_time_novel', 'test_2_looking_time_familiar', 'test_2_trial_time']

FAMILIARIZATION_TYPES = ['infant-controlled', 'fixed-length']


def _last(series):
    s = series.dropna()
    return s.iloc[-1] if len(s) else np.nan


def _first(series):
    s = series.dropna()
    return s.iloc[0] if len(s) else np.nan


def _with_png(name):
    if pd.isna(name):
        return name
    name = str(name)
    return name if name.lower().endswith('.png') else name + '.png'


def _novel_side(familiar_location):
    if familiar_location == 'left':
        return 'right'
    if familiar_location == 'right':
        return 'left'
    return np.nan


def file_pair_to_trial_data(exp_df, rawgaze_df):
    """Convert paired experiment + rawgaze dataframes to one row per trial.
    
    Uses experiment.csv (trial-level) as primary source and rawgaze.csv for validation.
    Deduplicates rows with same trial_number to keep only the last occurrence (which has data).
    """
    exp_df = exp_df[exp_df['trial_number'].notna()].copy()
    exp_df = exp_df.drop_duplicates(subset=['trial_number'], keep='last')
    
    rows = []
    
    for idx, row_data in exp_df.iterrows():
        row = dict.fromkeys(TRIAL_DATA_COLUMNS, np.nan)
        
        trial_num = row_data.get('trial_number')
        if pd.isna(trial_num):
            continue
            
        row.update(
            participant_id=row_data.get('participant'),
            trial_num=trial_num,
            familiarization_condition=row_data.get('familiarization_time'),
            familiar_stimulus_filename=_with_png(row_data.get('familiar_stimulus')),
            novel_stimulus_filename=_with_png(row_data.get('novel_stimulus')),
            familiarization_stimulus_screen_time=row_data.get('Familiarization.stopped') - row_data.get('Familiarization.started'),
            familiarization_stimulus_looking_time=row_data.get('gaze_time_ROI_familiarization'),
            trial_error='no_error',
            trial_error_info='NA',
            notes=row_data.get('notes') if pd.notna(row_data.get('notes')) else 'NA',
        )
        
        for n in (1, 2):
            fam_loc = row_data.get(f'familiar_location_{n}')
            row[f'test_{n}_novel_stimulus_side'] = _novel_side(fam_loc)
            
            left_col = f'gaze_time_in_roi_left_test_{n}'
            right_col = f'gaze_time_in_roi_right_test_{n}'
            
            left_time = row_data.get(left_col)
            right_time = row_data.get(right_col)
            
            if fam_loc == 'left':
                row[f'test_{n}_looking_time_familiar'] = left_time
                row[f'test_{n}_looking_time_novel'] = right_time
            else:
                row[f'test_{n}_looking_time_familiar'] = right_time
                row[f'test_{n}_looking_time_novel'] = left_time
            
            row[f'test_{n}_trial_time'] = row_data.get(f'Test_Event_{n}.stopped') - row_data.get(f'Test_Event_{n}.started')
        
        missing = [c for c in ('familiarization_stimulus_screen_time', 'test_1_trial_time', 'test_2_trial_time')
                   if pd.isna(row[c])]
        if missing:
            row['trial_error'] = 'error'
            row['trial_error_info'] = 'missing duration data: ' + ', '.join(missing)
        
        rows.append(row)
    
    out = pd.DataFrame(rows, columns=TRIAL_DATA_COLUMNS)
    if len(out) == 0:
        return out
    
    # raw timings are in seconds; report all measured durations in ms
    out[DURATION_COLUMNS] = out[DURATION_COLUMNS].astype(float) * 1000
    # whole-number columns (nullable Int64 avoids 5.0 / 1.0 in the csv)
    out[['familiarization_condition', 'trial_num']] = out[['familiarization_condition', 'trial_num']].astype('Int64')
    return out


def find_file_pairs(data_dir):
    """Find all paired experiment.csv and _rawgaze.csv files in data_dir.
    
    Returns:
        list of tuples: [(exp_path, rawgaze_path), ...]
        list of str: unmatched file basenames
    """
    exp_files = glob.glob(os.path.join(data_dir, '*.csv'))
    exp_files = [f for f in exp_files if not f.endswith('_rawgaze.csv')]
    
    pairs = []
    unmatched = []
    
    for exp_path in sorted(exp_files):
        basename = os.path.basename(exp_path)
        name_without_ext = os.path.splitext(basename)[0]
        rawgaze_path = os.path.join(data_dir, f'{name_without_ext}_rawgaze.csv')
        
        if os.path.exists(rawgaze_path):
            pairs.append((exp_path, rawgaze_path))
        else:
            unmatched.append(basename)
    
    return pairs, unmatched


def build_trial_data(data_dir, lab_id=np.nan, familiarization_type=np.nan):
    """Process all paired experiment.csv + _rawgaze.csv files in data_dir.
    
    Returns:
        (trial_data_df, unmatched_files_list, errors_list)
    """
    pairs, unmatched = find_file_pairs(data_dir)
    
    if not pairs:
        return pd.DataFrame(columns=TRIAL_DATA_COLUMNS), unmatched, []
    
    all_frames = []
    errors = []
    
    for exp_path, rawgaze_path in pairs:
        try:
            exp_df = pd.read_csv(exp_path, low_memory=False)
            rawgaze_df = pd.read_csv(rawgaze_path, low_memory=False)
            
            frame = file_pair_to_trial_data(exp_df, rawgaze_df)
            if len(frame) > 0:
                all_frames.append(frame)
        except Exception as e:
            basename = os.path.basename(exp_path)
            errors.append(f'{basename}: {str(e)}')
    
    if not all_frames:
        return pd.DataFrame(columns=TRIAL_DATA_COLUMNS), unmatched, errors
    
    out = pd.concat(all_frames, ignore_index=True)
    out['lab_id'] = lab_id
    out['familiarization_type'] = familiarization_type
    
    return out, unmatched, errors


def prompt_required(label):
    """Ask until a non-empty answer is given."""
    while True:
        answer = input(f'Enter {label}: ').strip()
        if answer:
            return answer
        print(f'{label} cannot be empty.')


def prompt_choice(label, options):
    """Ask until one of the options is chosen, by number or by name."""
    menu = ', '.join(f'{i}) {o}' for i, o in enumerate(options, 1))
    while True:
        answer = input(f'Enter {label} - {menu}: ').strip().strip('"\'').lower()
        if answer.isdigit() and 1 <= int(answer) <= len(options):
            return options[int(answer) - 1]
        if answer in options:
            return answer
        print(f'Please choose one of: {menu}')


def prompt_directory(label='path to the data directory'):
    """Ask until an existing directory containing at least one csv file is given."""
    while True:
        path = os.path.expanduser(input(f'Enter {label}: ').strip().strip('"\''))
        if not os.path.isdir(path):
            print(f'{path!r} is not a directory.')
        elif not glob.glob(os.path.join(path, '*.csv')):
            print(f'No .csv files found in {path!r}.')
        else:
            return path


def save_trial_data(df, path):
    """Write df to path as csv, creating parent folders if needed."""
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    df.to_csv(path, index=False, na_rep='NA')
    print(f'\n✓ Saved {len(df)} rows to {path}')


def main():
    data_dir = prompt_directory()
    lab_id = prompt_required('lab_id')
    familiarization_type = prompt_choice('familiarization_type', FAMILIARIZATION_TYPES)
    
    print(f'\nProcessing files in: {data_dir}')
    trial_data, unmatched, errors = build_trial_data(data_dir, lab_id=lab_id, familiarization_type=familiarization_type)
    
    if len(trial_data) == 0:
        print('\n✗ Error: No trial data generated.')
        if unmatched:
            print('\nUnmatched files (missing _rawgaze.csv pair):')
            for f in unmatched:
                print(f'  - {f}')
        if errors:
            print('\nProcessing errors:')
            for e in errors:
                print(f'  - {e}')
        return
    
    output_filename = 'mb5_trial_data.csv'
    output_path = os.path.join(data_dir, output_filename)
    
    if os.path.exists(output_path):
        response = input(f'\n{output_path} already exists. Overwrite? [y/N]: ').strip().lower()
        if response != 'y':
            print('Cancelled.')
            return
    
    save_trial_data(trial_data, output_path)
    
    if unmatched:
        print('\n⚠ Warning: Some files were not processed (missing _rawgaze.csv pair):')
        for f in unmatched:
            print(f'  - {f}')
    
    if errors:
        print('\n⚠ Processing errors:')
        for e in errors:
            print(f'  - {e}')


if __name__ == '__main__':
    main()
