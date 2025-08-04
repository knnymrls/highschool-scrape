#!/usr/bin/env python3
"""
Verify school data import in Supabase
"""

import os
import sys
from dotenv import load_dotenv
from supabase import create_client, Client
import pandas as pd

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

def get_school_stats():
    """Get statistics about imported high schools"""
    print("Fetching high school statistics...")
    print("=" * 50)
    
    # Total count
    try:
        response = supabase.table('highschools').select('id', count='exact').execute()
        total_count = response.count
        print(f"Total high schools in database: {total_count:,}")
    except Exception as e:
        print(f"Error fetching total count: {str(e)}")
        return
    
    # Count by type (public vs private)
    try:
        public_response = supabase.table('schools').select('id', count='exact').eq('is_public', True).execute()
        public_count = public_response.count
        
        private_response = supabase.table('schools').select('id', count='exact').eq('is_public', False).execute()
        private_count = private_response.count
        
        print(f"\nHigh schools by type:")
        print(f"  Public high schools: {public_count:,}")
        print(f"  Private high schools: {private_count:,}")
    except Exception as e:
        print(f"Error fetching counts by type: {str(e)}")
    
    # Count by state (top 10)
    print("\nTop 10 states by school count:")
    try:
        # Fetch all schools with state info
        response = supabase.table('highschools').select('state').execute()
        df = pd.DataFrame(response.data)
        
        if not df.empty:
            state_counts = df['state'].value_counts().head(10)
            for state, count in state_counts.items():
                print(f"  {state}: {count:,}")
    except Exception as e:
        print(f"Error fetching state statistics: {str(e)}")
    
    # Enrollment statistics
    print("\nEnrollment statistics:")
    try:
        response = supabase.table('highschools').select('enrollment').execute()
        df = pd.DataFrame(response.data)
        
        if not df.empty:
            df['enrollment'] = pd.to_numeric(df['enrollment'], errors='coerce')
            df = df.dropna(subset=['enrollment'])
            
            print(f"  Average enrollment: {df['enrollment'].mean():.0f}")
            print(f"  Median enrollment: {df['enrollment'].median():.0f}")
            print(f"  Smallest school: {df['enrollment'].min():.0f} students")
            print(f"  Largest school: {df['enrollment'].max():.0f} students")
    except Exception as e:
        print(f"Error fetching enrollment statistics: {str(e)}")

def sample_schools(limit=5):
    """Display sample school records"""
    print("\n" + "=" * 50)
    print(f"Sample school records (first {limit}):")
    print("=" * 50)
    
    try:
        response = supabase.table('highschools').select('*').limit(limit).execute()
        
        for i, school in enumerate(response.data, 1):
            print(f"\nSchool {i}:")
            print(f"  Name: {school.get('name', 'N/A')}")
            print(f"  Type: {'Public' if school.get('is_public') else 'Private'}")
            print(f"  Address: {school.get('address', 'N/A')}")
            print(f"  City: {school.get('city', 'N/A')}, {school.get('state', 'N/A')} {school.get('zip', 'N/A')}")
            print(f"  Phone: {school.get('telephone', 'N/A')}")
            print(f"  Enrollment: {school.get('enrollment', 'N/A')}")
            print(f"  Grades: {school.get('start_grade', 'N/A')} - {school.get('end_grade', 'N/A')}")
            print(f"  Coordinates: {school.get('latitude', 'N/A')}, {school.get('longitude', 'N/A')}")
    except Exception as e:
        print(f"Error fetching sample records: {str(e)}")

def check_data_quality():
    """Check data quality"""
    print("\n" + "=" * 50)
    print("Checking data quality...")
    
    try:
        # Check for schools with missing location data
        response = supabase.table('highschools').select('id', count='exact').or_('latitude.is.null,longitude.is.null').execute()
        missing_coords = response.count
        
        if missing_coords > 0:
            print(f"⚠ Found {missing_coords} schools without coordinates")
        else:
            print("✓ All schools have coordinates")
        
        # Check for schools with missing phone numbers
        response = supabase.table('highschools').select('id', count='exact').is_('telephone', 'null').execute()
        missing_phone = response.count
        
        if missing_phone > 0:
            print(f"⚠ Found {missing_phone} schools without phone numbers")
        else:
            print("✓ All schools have phone numbers")
        
    except Exception as e:
        print(f"Error checking data quality: {str(e)}")

def verify_data_integrity():
    """Verify data integrity"""
    print("\n" + "=" * 50)
    print("Verifying data integrity...")
    
    # Check for schools with missing critical fields
    critical_fields = ['name', 'state']
    
    for field in critical_fields:
        try:
            response = supabase.table('highschools').select('id', count='exact').is_(field, 'null').execute()
            null_count = response.count
            
            if null_count > 0:
                print(f"⚠ Found {null_count} schools with missing {field}")
            else:
                print(f"✓ All schools have {field}")
        except Exception as e:
            print(f"Error checking {field}: {str(e)}")

def main():
    """Main verification function"""
    print("High School Data Import Verification")
    print("=" * 50)
    
    # Get statistics
    get_school_stats()
    
    # Show sample records
    sample_schools()
    
    # Verify data integrity
    verify_data_integrity()
    
    # Check data quality
    check_data_quality()
    
    print("\n" + "=" * 50)
    print("Verification complete!")

if __name__ == "__main__":
    main()