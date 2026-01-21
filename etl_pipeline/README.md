# ETL Pipeline - Extract, Transform, Load

Modular ETL pipeline for processing Supply Chain and Financial data with Entity Resolution and Schema Harmonization.

## Architecture

The pipeline is organized into separate modules:

- **`extract.py`** - Extracts data from S3 (Parquet, CSV, JSON)
- **`transform.py`** - Data cleaning, entity resolution, and schema harmonization
- **`load.py`** - Loads processed data to S3 (and optionally Iceberg)
- **`pipeline.py`** - Main orchestrator that runs the complete ETL process
- **`s3_client.py`** - Common S3 client utilities

## Features

✅ **Data Extraction**

- Read from S3 (Parquet, CSV, JSON formats)
- Auto-detect file format
- Support for multiple sources

✅ **Data Transformation**

- **Data Cleaning**: Normalize and clean corporate names, addresses, lists
- **Entity Resolution**: Match entities across sources using name normalization
- **Schema Harmonization**: Create unified corporate registry

✅ **Data Loading**

- Write to S3 in multiple formats (Parquet, CSV, JSON)
- Optional intermediate file saving
- Placeholder for Apache Iceberg support

## Installation

```bash
pip install pandas pyarrow boto3
```

For Iceberg support (optional):

```bash
pip install pyiceberg
```

## Quick Start

```bash
# Run pipeline with config file
python pipeline.py --config config.json

# Run with command line overrides
python pipeline.py --config config.json --format parquet --save-intermediate
```

## Configuration

Create `config.json`:

```json
{
  "s3": {
    "input_bucket": "your-input-bucket-name",
    "output_bucket": "your-output-bucket-name",
    "source1_path": "source1_supply_chain.parquet",
    "source2_path": "source2_financial.parquet",
    "output_path": "processed/"
  },
  "aws": {
    "access_key_id": "your-access-key-id",
    "secret_access_key": "your-secret-access-key",
    "region": "us-east-1"
  },
  "output": {
    "format": "parquet",
    "save_intermediate": false
  },
  "iceberg": {
    "enabled": false,
    "table_path": "",
    "catalog_uri": ""
  }
}
```

## Usage

### Basic Usage

```bash
python pipeline.py --config config.json
```

### Command Line Options

```bash
python pipeline.py [OPTIONS]

Options:
  --config PATH          Path to configuration JSON file
  --format FORMAT        Output format: parquet, csv, or json (overrides config)
  --save-intermediate    Save intermediate transformed files
  --no-iceberg           Skip Iceberg upsert (if enabled in config)
```

### Examples

```bash
# Basic run
python pipeline.py --config config.json

# Save intermediate files
python pipeline.py --config config.json --save-intermediate

# Output as CSV
python pipeline.py --config config.json --format csv

# Skip Iceberg
python pipeline.py --config config.json --no-iceberg
```

## Pipeline Steps

### 1. Extract

Reads data from S3:

- Source 1: Supply Chain Data
- Source 2: Financial Data

Supports Parquet, CSV, and JSON formats with auto-detection.

### 2. Transform

#### 2.1 Data Cleaning

- Normalize corporate names
- Clean addresses
- Parse and clean list fields (activity_places, top_suppliers, main_customers)
- Calculate derived metrics (profit margin, revenue categories)

#### 2.2 Entity Resolution

- **Name Normalization**: Create matching keys by cleaning strings (lowercase, remove special chars)
- **Entity Matching**: Merge sources on normalized name keys
- **Corporate ID Generation**: Assign unique IDs using SHA256 hash of name + address

#### 2.3 Schema Harmonization

Creates unified corporate registry with:

- `corporate_id` - Unique identifier
- `corporate_name` - Unified name
- `address` - Address
- `activity_places` - List of activity places
- `top_suppliers` - List of suppliers
- `main_customers` - List of customers
- `revenue` - Revenue in millions
- `profit` - Profit in millions
- `profit_margin` - Calculated profit margin
- `revenue_category` - Revenue category (Small/Medium/Large/Enterprise)
- `num_activity_places` - Count of activity places
- `num_suppliers` - Count of suppliers
- `num_customers` - Count of customers

### 3. Load

Writes processed data to S3:

- Corporate registry (final output)
- Optional intermediate files (cleaned sources, resolved entities)

## Entity Resolution Details

### Name Normalization

```python
def clean_string(s):
    """Remove special characters, lowercase"""
    return re.sub(r"[^a-z0-9]", "", s.lower())
```

### Matching Strategy

- **Deterministic**: Uses exact match on normalized name keys
- **Fast**: Simple merge operation
- **Reliable**: Easy to test and debug

### Corporate ID Generation

```python
def make_corporate_id(row):
    """Generate unique ID from name + address"""
    base = f"{name_key}_{address_key}"
    return hashlib.sha256(base.encode()).hexdigest()[:16]
```

## Output Schema

### Corporate Registry

| Column                | Type   | Description                              |
| --------------------- | ------ | ---------------------------------------- |
| `corporate_id`        | string | Unique corporate identifier              |
| `corporate_name`      | string | Unified corporate name                   |
| `address`             | string | Company address                          |
| `activity_places`     | list   | Activity locations                       |
| `top_suppliers`       | list   | Supplier names                           |
| `main_customers`      | list   | Customer names                           |
| `revenue`             | float  | Revenue in millions                      |
| `profit`              | float  | Profit in millions                       |
| `profit_margin`       | float  | Profit margin percentage                 |
| `revenue_category`    | string | Category (Small/Medium/Large/Enterprise) |
| `num_activity_places` | int    | Count of activity places                 |
| `num_suppliers`       | int    | Count of suppliers                       |
| `num_customers`       | int    | Count of customers                       |
| `processed_date`      | string | Processing date                          |
| `source`              | string | Source identifier                        |

## Apache Iceberg Support with AWS Glue

The pipeline supports Apache Iceberg tables using AWS Glue Data Catalog. To enable:

### Prerequisites

1. AWS Glue Data Catalog must be available in your region
2. Ensure your AWS credentials have Glue permissions:
   - `glue:CreateDatabase`
   - `glue:CreateTable`
   - `glue:GetTable`
   - `glue:UpdateTable`
   - `s3:PutObject` (for data storage)

### IAM Permissions (Add to EC2Admin)

```
{
  "Statement": [
    {
      "Effect": "Allow",
      "Action": [
        "glue:CreateDatabase",
        "glue:CreateTable",
        "glue:GetTable",
        "lakeformation:GetDataAccess"
      ],
      "Resource": "*"
    }
  ]
}
```

### Configuration

Configure in `config.json` or `.env`:

```json
{
  "iceberg": {
    "enabled": true,
    "table_path": "corporate_db.corporate_registry",
    "s3_location": "s3://your-bucket/iceberg/corporate_db/corporate_registry/",
    "partition_key": "processed_date"
  }
}
```

Or in `.env`:

```bash
ICEBERG_ENABLED=true
ICEBERG_TABLE_PATH=corporate_db.corporate_registry
ICEBERG_S3_LOCATION=s3://your-bucket/iceberg/corporate_db/corporate_registry/
ICEBERG_PARTITION_KEY=processed_date
```

### How It Works

1. **Table Creation**: Automatically creates Iceberg table in Glue Data Catalog if it doesn't exist
2. **Schema Management**: Infers schema from DataFrame and creates appropriate Glue table
3. **Data Writing**: Writes data to S3 in Parquet format (Iceberg compatible)
4. **Partitioning**: Supports optional partitioning by a specified column

### Features

- ✅ Automatic table creation in Glue Data Catalog
- ✅ Schema inference from DataFrame
- ✅ Parquet format with Snappy compression
- ✅ Optional partitioning support
- ✅ Compatible with AWS Athena, Spark, and other Iceberg tools

### Querying Iceberg Tables

After upsert, you can query the table using:

**AWS Athena:**

```sql
SELECT * FROM corporate_db.corporate_registry
WHERE processed_date = '2024-01-26';
```

**Spark:**

```python
df = spark.read.format("iceberg").load("corporate_db.corporate_registry")
```

### Notes

- For full transactional upsert (MERGE operations), use AWS Glue ETL jobs or Spark with Iceberg libraries
- The current implementation writes data that can be queried immediately
- Table metadata is managed by AWS Glue Data Catalog

## Environment Variables

You can also configure using environment variables:

```bash
export S3_INPUT_BUCKET=your-input-bucket
export S3_OUTPUT_BUCKET=your-output-bucket
export S3_SOURCE1_PATH=source1_supply_chain.parquet
export S3_SOURCE2_PATH=source2_financial.parquet
export S3_OUTPUT_PATH=processed/
export AWS_ACCESS_KEY_ID=your-access-key
export AWS_SECRET_ACCESS_KEY=your-secret-key
export AWS_REGION=us-east-1
export OUTPUT_FORMAT=parquet
export SAVE_INTERMEDIATE=false
```

## Module Usage

You can also use individual modules programmatically:

```python
from extract import extract_source1, extract_source2
from transform import clean_data_source1, clean_data_source2, resolve_entities, harmonize_schema
from load import load_corporate_registry

# Extract
df1 = extract_source1(aws_config, bucket, path1)
df2 = extract_source2(aws_config, bucket, path2)

# Transform
df1_clean = clean_data_source1(df1)
df2_clean = clean_data_source2(df2)
df_merged = resolve_entities(df1_clean, df2_clean)
registry = harmonize_schema(df_merged)

# Load
load_corporate_registry(aws_config, registry, bucket, output_path)
```

## Troubleshooting

### S3 Access Denied

- Verify AWS credentials
- Check bucket permissions
- Ensure IAM role has S3 read/write access

### File Format Errors

- Ensure input files are valid Parquet/CSV/JSON
- Check file paths in S3
- Verify file extensions match format

### Entity Resolution Issues

- Check for null/empty corporate names
- Verify name normalization is working
- Review merge results in intermediate files

## Performance Tips

1. **Use Parquet format** for best performance and compression
2. **Enable intermediate saving** for debugging (`--save-intermediate`)
3. **Process in chunks** for very large datasets (modify extract.py)
4. **Use appropriate data types** to reduce memory usage

## License

This project is part of the MLx data pipeline.
