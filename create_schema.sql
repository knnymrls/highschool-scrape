-- Create highschools table
CREATE TABLE IF NOT EXISTS highschools (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name VARCHAR(255) NOT NULL,
    address VARCHAR(255),
    city VARCHAR(100),
    state CHAR(2),
    zip VARCHAR(10),
    telephone VARCHAR(20),
    latitude DOUBLE PRECISION,
    longitude DOUBLE PRECISION,
    enrollment INTEGER,
    start_grade VARCHAR(5),
    end_grade VARCHAR(5),
    is_public BOOLEAN NOT NULL,
    profile_url TEXT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create indexes for better query performance
CREATE INDEX idx_highschools_state ON highschools(state);
CREATE INDEX idx_highschools_city ON highschools(city);
CREATE INDEX idx_highschools_name ON highschools(name);
CREATE INDEX idx_highschools_is_public ON highschools(is_public);
CREATE INDEX idx_highschools_coordinates ON highschools(latitude, longitude);

-- Create trigger to automatically update updated_at timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ language 'plpgsql';

CREATE TRIGGER update_highschools_updated_at BEFORE UPDATE ON highschools
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

-- Enable Row Level Security (optional but recommended)
ALTER TABLE highschools ENABLE ROW LEVEL SECURITY;

-- Create a policy to allow public read access (adjust as needed)
CREATE POLICY "Allow public read access" ON highschools
    FOR SELECT TO public USING (true);