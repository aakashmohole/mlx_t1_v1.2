# MLx Data Pipeline

Complete data pipeline for generating dummy data and processing it through ETL operations.

## Project Structure

```
mlx_t1/
├── .env.example              # Common environment variables template
├── .env                      # Your actual environment variables (create from .env.example)
├── requirements.txt          # Python dependencies
├── dummy_data_pipeline/     # Data generation and S3 upload
│   ├── main_data_generate_pipeline.py
│   ├── data_generator.py
│   ├── s3_uploader.py
│   └── s3_client.py
└── etl_pipeline/            # ETL processing
    ├── pipeline.py
    ├── extract.py
    ├── transform.py
    ├── load.py
    └── s3_client.py
```

## Quick Start

### 1. Setup Environment

```bash
# Copy the example environment file
cp .env.example .env

# Edit .env with your actual values
nano .env
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Generate Data

```bash
cd dummy_data_pipeline
python main_data_generate_pipeline.py 100
```

### 4. Run ETL Pipeline

```bash
cd etl_pipeline
python pipeline.py
```

## Environment Variables

All configuration is managed through the `.env` file. See `.env.example` for all available options.

### Key Variables

**AWS Configuration:**
- `AWS_ACCESS_KEY_ID` - Your AWS access key
- `AWS_SECRET_ACCESS_KEY` - Your AWS secret key
- `AWS_REGION` - AWS region (default: us-east-1)

**S3 Configuration:**
- `S3_BUCKET` - S3 bucket for data generation pipeline
- `S3_INPUT_BUCKET` - S3 bucket for ETL input
- `S3_OUTPUT_BUCKET` - S3 bucket for ETL output
- `S3_SOURCE1_PATH` - Path to source1 file
- `S3_SOURCE2_PATH` - Path to source2 file
- `S3_OUTPUT_PATH` - Output path prefix

**Data Generation:**
- `NUM_ROWS` - Number of rows to generate (default: 100)
- `OUTPUT_FORMAT` - Output format: parquet, csv, json, or both
- `OUTPUT_DIR` - Local output directory
- `UPLOAD_TO_S3` - Enable/disable S3 upload

**ETL Pipeline:**
- `ETL_OUTPUT_FORMAT` - Output format for ETL (default: parquet)
- `SAVE_INTERMEDIATE` - Save intermediate files (default: false)

## Workflow

1. **Generate Data** → Creates dummy data files locally
2. **Upload to S3** → Uploads generated files to S3 (automated)
3. **ETL Processing** → Extracts, transforms, and loads data
   - Data Cleaning
   - Entity Resolution
   - Schema Harmonization
4. **Output** → Creates unified corporate registry

## Documentation

- [Data Generation Pipeline README](dummy_data_pipeline/README.md)
- [ETL Pipeline README](etl_pipeline/README.md)

## License

This project is part of the MLx data pipeline.
