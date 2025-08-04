#!/usr/bin/env python3
"""
Import only high schools from CSV files to Supabase
"""

import os
import sys
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from supabase import create_client, Client
from tqdm import tqdm

# Load environment variables
load_dotenv()

# Supabase configuration
SUPABASE_URL = os.getenv('SUPABASE_URL')
SUPABASE_KEY = os.getenv('SUPABASE_KEY')

if not SUPABASE_URL or not SUPABASE_KEY:
    print("Error: Please set SUPABASE_URL and SUPABASE_KEY in your .env file")
    sys.exit(1)

# Initialize Supabase client
supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)

def convert_grade_code(grade_code):
    """Convert grade codes to standard labels"""
    if pd.isna(grade_code) or grade_code == 'NOT AVAILABLE':
        return None
    
    # Grade mapping for private school codes
    grade_map = {
        '1': 'PK',  # Pre-kindergarten
        '2': 'KG',  # Kindergarten
        '3': '1',   # 1st grade
        '4': '2',   # 2nd grade
        '5': '3',   # 3rd grade
        '6': '4',   # 4th grade
        '7': '5',   # 5th grade
        '8': '6',   # 6th grade
        '9': '7',   # 7th grade
        '10': '8',  # 8th grade
        '11': '6',  # 6th grade (different coding system)
        '12': '7',  # 7th grade
        '13': '8',  # 8th grade
        '14': '9',  # 9th grade
        '15': '10', # 10th grade
        '16': '11', # 11th grade
        '17': '12', # 12th grade
    }
    
    # Convert to string and look up
    grade_str = str(grade_code).strip()
    return grade_map.get(grade_str, grade_str)

def clean_data(df, is_public=True):
    """Clean and standardize school data"""
    # Rename columns to match our schema
    column_mapping = {
        'NAME': 'name',
        'ADDRESS': 'address',
        'CITY': 'city',
        'STATE': 'state',
        'ZIP': 'zip',
        'TELEPHONE': 'telephone',
        'LATITUDE': 'latitude',
        'LONGITUDE': 'longitude',
        'LEVEL_': 'level_',
        'ENROLLMENT': 'enrollment'
    }
    
    # Rename columns based on school type
    if is_public:
        column_mapping['ST_GRADE'] = 'start_grade'
        column_mapping['END_GRADE'] = 'end_grade'
    else:
        column_mapping['START_GRAD'] = 'start_grade'
        column_mapping['END_GRADE'] = 'end_grade'
    
    df = df.rename(columns=column_mapping)
    
    # Add is_public field
    df['is_public'] = is_public
    
    # Replace 'NOT AVAILABLE' with None
    df = df.replace('NOT AVAILABLE', None)
    df = df.replace('', None)
    
    def format_address(address):
        """Format address with proper capitalization for ordinals and abbreviations"""
        if not pd.notna(address) or not address:
            return address
        
        # Convert to title case first
        formatted = address.title()
        
        # Fix common patterns
        import re
        # Fix ordinal numbers (1St -> 1st, 2Nd -> 2nd, 3Rd -> 3rd, 4Th -> 4th, etc.)
        formatted = re.sub(r'(\d+)(St|Nd|Rd|Th)\b', lambda m: m.group(1) + m.group(2).lower(), formatted)
        
        # Street abbreviations are already properly formatted by .title()
        
        return formatted
    
    # Format text fields to title case
    if 'name' in df.columns:
        df['name'] = df['name'].apply(lambda x: x.title() if pd.notna(x) and x else x)
    if 'address' in df.columns:
        df['address'] = df['address'].apply(format_address)
    if 'city' in df.columns:
        df['city'] = df['city'].apply(lambda x: x.title() if pd.notna(x) and x else x)
    
    # Convert grade codes for private schools
    if not is_public:
        if 'start_grade' in df.columns:
            # Normalize start grades: if below 6th grade, set to 6th grade
            # Handle both coding systems: 8=6th (old) or 11=6th (new)
            def normalize_start(x):
                num = pd.to_numeric(x, errors='coerce')
                if pd.isna(num):
                    return convert_grade_code(x)
                # If old system (1-10) and below 8 (6th grade), normalize to 6
                if num <= 10 and num < 8:
                    return '6'
                else:
                    return convert_grade_code(x)
            df['start_grade'] = df['start_grade'].apply(normalize_start)
        if 'end_grade' in df.columns:
            # For end grades, convert normally (17=12th grade is already correct)
            df['end_grade'] = df['end_grade'].apply(convert_grade_code)
    
    # Convert numeric level codes to text for private schools
    if not is_public and 'level_' in df.columns:
        level_map = {
            '1': 'ELEMENTARY',
            '2': 'MIDDLE', 
            '3': 'HIGH',
            '4': 'OTHER',
            1: 'ELEMENTARY',
            2: 'MIDDLE',
            3: 'HIGH',
            4: 'OTHER'
        }
        df['level_'] = df['level_'].replace(level_map)
    
    # Ensure numeric fields are properly typed
    numeric_fields = ['enrollment', 'latitude', 'longitude']
    for field in numeric_fields:
        if field in df.columns:
            df[field] = pd.to_numeric(df[field], errors='coerce')
    
    # Normalize grade ranges for public schools
    if is_public:
        if 'start_grade' in df.columns:
            # If start grade is below 6th grade, set to 6th grade
            df['start_grade'] = df['start_grade'].apply(lambda x: '6' if str(x) in ['KG', 'PK', '01', '02', '03', '04', '05'] else x)
        if 'end_grade' in df.columns:
            # Cap end grade at 12 (though public schools shouldn't go higher)
            df['end_grade'] = df['end_grade'].apply(lambda x: '12' if pd.to_numeric(x, errors='coerce') > 12 else x)
    
    # Clean up grade formatting - remove leading zeros (09 → 9)
    if 'start_grade' in df.columns:
        df['start_grade'] = df['start_grade'].apply(lambda x: str(int(x)) if str(x).isdigit() else x)
    if 'end_grade' in df.columns:
        df['end_grade'] = df['end_grade'].apply(lambda x: str(int(x)) if str(x).isdigit() else x)
    
    # Add profile_url column (null for now, can be updated later)
    df['profile_url'] = None
    
    # Select only columns we need
    schema_columns = [
        'name', 'address', 'city', 'state', 'zip', 
        'telephone', 'latitude', 'longitude',
        'enrollment', 'start_grade', 'end_grade', 'is_public', 'profile_url'
    ]
    
    # Keep only columns that exist in both dataframe and schema
    existing_columns = [col for col in schema_columns if col in df.columns]
    df = df[existing_columns]
    
    # Convert DataFrame to records, replacing NaN with None
    df = df.where(pd.notnull(df), None)
    
    return df

def filter_high_schools(df, is_public=True):
    """Filter to only include schools serving grades 6-12"""
    if is_public:
        # For public schools: Must end with grade 12 AND start with grade 6 or higher
        # Exclude schools that start before grade 6 (KG, 01-05)
        return df[
            (df['END_GRADE'] == '12') & 
            (~df['ST_GRADE'].isin(['KG', 'PK', '01', '02', '03', '04', '05']))
        ]
    else:
        # For private schools: Must end with grade 14 (12th) AND start with grade 8 or higher (6th grade)
        # Grade codes: 8=6th, 9=7th, 10=8th, 11=9th, 12=10th, 13=11th, 14=12th
        # Exclude grades 1-7 (PK through 5th grade) and 15+ (post-graduate/adult)
        try:
            # Convert to numeric for comparison
            df['start_numeric'] = pd.to_numeric(df['START_GRAD'], errors='coerce')
            df['end_numeric'] = pd.to_numeric(df['END_GRADE'], errors='coerce')
            
            result = df[
                (df['end_numeric'] >= 17) &  # Must go through 12th grade (17=12th grade)
                (
                    ((df['start_numeric'] >= 8) & (df['start_numeric'] <= 10)) |  # Old system: 8=6th grade
                    ((df['start_numeric'] >= 11) & (df['start_numeric'] <= 17))   # New system: 11=6th grade
                )
            ].drop(columns=['start_numeric', 'end_numeric'])
            
            return result
        except:
            # Fallback to simple filter
            return df[df['END_GRADE'].isin([17, '17'])]

def insert_batch(data_batch, table_name='highschools'):
    """Insert a batch of records into Supabase"""
    try:
        response = supabase.table(table_name).insert(data_batch).execute()
        return True, len(data_batch)
    except Exception as e:
        print(f"\nError inserting batch: {str(e)}")
        return False, 0

def import_schools(csv_file, is_public=True, batch_size=1000):
    """Import high schools only from CSV file to Supabase"""
    school_type = "public" if is_public else "private"
    print(f"\nImporting {school_type} HIGH SCHOOLS from {csv_file}")
    
    # Read CSV file
    try:
        df = pd.read_csv(csv_file, encoding='utf-8-sig')  # Handle BOM if present
    except Exception as e:
        print(f"Error reading CSV file: {str(e)}")
        return 0
    
    print(f"Loaded {len(df)} total {school_type} schools")
    
    # Filter for high schools only
    df_high = filter_high_schools(df, is_public)
    print(f"Found {len(df_high)} high schools")
    
    # Clean data
    df_high = clean_data(df_high, is_public)
    
    # Convert to records
    records = df_high.to_dict('records')
    
    # Insert in batches
    total_inserted = 0
    failed_batches = 0
    
    with tqdm(total=len(records), desc=f"Importing {school_type} high schools") as pbar:
        for i in range(0, len(records), batch_size):
            batch = records[i:i+batch_size]
            success, count = insert_batch(batch)
            
            if success:
                total_inserted += count
            else:
                failed_batches += 1
                # Optionally, save failed batch for retry
                failed_file = f"failed_{school_type}_highschool_batch_{i}.json"
                pd.DataFrame(batch).to_json(failed_file, orient='records', indent=2)
                print(f"\nSaved failed batch to {failed_file}")
            
            pbar.update(len(batch))
    
    print(f"\nCompleted: {total_inserted} records inserted, {failed_batches} batches failed")
    return total_inserted

def main():
    """Main import function"""
    print("Starting HIGH SCHOOL data import to Supabase")
    print("=" * 50)
    
    # Check if CSV files exist
    private_schools_file = 'private_schools.csv'
    public_schools_file = 'public_schools.csv'
    
    if not os.path.exists(private_schools_file):
        print(f"Error: {private_schools_file} not found")
        return
    
    if not os.path.exists(public_schools_file):
        print(f"Error: {public_schools_file} not found")
        return
    
    # Import private high schools
    private_count = import_schools(private_schools_file, is_public=False)
    
    # Import public high schools
    public_count = import_schools(public_schools_file, is_public=True)
    
    # Summary
    print("\n" + "=" * 50)
    print("High School Import Summary:")
    print(f"Private high schools imported: {private_count}")
    print(f"Public high schools imported: {public_count}")
    print(f"Total high schools imported: {private_count + public_count}")
    print("=" * 50)

if __name__ == "__main__":
    main()