# US High Schools Data Import to Supabase

This project provides scripts to import US public and private HIGH SCHOOL data from CSV files into a Supabase database.

## Dataset Information

- **Private High Schools**: ~8,250 records
- **Public High Schools**: ~26,700 records
- **Total High Schools**: ~35,000 records

The datasets include comprehensive information about schools including:
- Location data (coordinates, address, city, state, ZIP)
- School details (name, NCES ID, enrollment, grade levels)
- Contact information
- School type and status
- Teacher counts and other metadata

## Prerequisites

- Python 3.7+
- A Supabase project
- CSV files: `private_schools.csv` and `public_schools.csv`

## Setup

1. **Clone the repository and navigate to the project directory**

2. **Install dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

3. **Set up Supabase**:
   - Create a new Supabase project at [supabase.com](https://supabase.com)
   - Go to your project settings and copy your project URL and anon key

4. **Configure environment variables**:
   - Copy `.env.example` to `.env`:
     ```bash
     cp .env.example .env
     ```
   - Edit `.env` and add your Supabase credentials:
     ```
     SUPABASE_URL=your_supabase_project_url
     SUPABASE_KEY=your_supabase_anon_key
     ```

5. **Create the database schema**:
   - Go to your Supabase project's SQL editor
   - Copy and run the contents of `create_schema.sql`
   - This will create the `highschools` table with appropriate indexes

## Usage

### Import High School Data

Run the import script to load high schools:

```bash
python import_schools.py
```

The script will:
- Read both CSV files
- Filter for only high schools
- Clean and standardize the data (including grade code conversion)
- Insert records in batches of 1,000
- Show progress bars for each import
- Display a summary of imported records

### Verify Import

After importing, verify the data was loaded correctly:

```bash
python verify_import.py
```

This will show:
- Total record counts
- Breakdown by school type (public/private)
- Top 10 states by school count
- School counts by education level
- Sample school records
- Data integrity checks

## Project Structure

```
.
├── README.md                 # This file
├── requirements.txt          # Python dependencies
├── .env.example             # Example environment configuration
├── create_schema.sql        # SQL schema for Supabase
├── import_schools.py        # High schools import script
├── verify_import.py         # Data verification script
├── private_schools.csv      # Private schools data
└── public_schools.csv       # Public schools data
```

## Database Schema

The `highschools` table includes the following key fields:
- `id`: UUID primary key (auto-generated)
- `name`: School name
- `address`, `city`, `state`, `zip`: Location details
- `telephone`: Contact phone number
- `latitude`, `longitude`: Geographic coordinates
- `is_public`: Boolean flag (true for public, false for private)
- `enrollment`: Number of students
- `start_grade`, `end_grade`: Grade range
- `level_`: Education level (HIGH for high schools)
- `profile_url`: URL for school profile picture (can be updated later)
- `created_at`, `updated_at`: Timestamps

## Troubleshooting

1. **Import errors**: 
   - Check your Supabase credentials in `.env`
   - Ensure the CSV files are in the correct location
   - Failed batches are saved as JSON files for retry

2. **Duplicate records**:
   - The schema uses UNIQUE constraint on `ncesid`
   - Duplicates will be rejected during import

3. **Memory issues**:
   - The script processes data in batches
   - Reduce batch size in `import_schools.py` if needed

## Performance

- Import typically takes 5-10 minutes for all ~133k records
- Batch size of 1,000 records provides good balance
- Indexes are created for common query patterns

## License

This project is for educational and research purposes. School data is from public sources.