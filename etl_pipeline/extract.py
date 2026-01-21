"""
Extract module - Reads data from S3
"""

import pandas as pd
import boto3
from io import StringIO, BytesIO
from typing import Optional
from s3_client import create_s3_client


def read_from_s3(s3_client, bucket: str, key: str, file_format: str = 'auto') -> pd.DataFrame:
    """
    Read file from S3 (supports Parquet, CSV, and JSON)
    
    Args:
        s3_client: boto3 S3 client
        bucket: S3 bucket name
        key: S3 object key
        file_format: File format ('auto', 'parquet', 'csv', 'json')
    
    Returns:
        pandas DataFrame
    """
    # Auto-detect format from file extension if not specified
    if file_format == 'auto':
        if key.endswith('.parquet'):
            file_format = 'parquet'
        elif key.endswith('.csv'):
            file_format = 'csv'
        elif key.endswith('.json'):
            file_format = 'json'
        else:
            file_format = 'parquet'  # Default to parquet
    
    try:
        response = s3_client.get_object(Bucket=bucket, Key=key)
        
        if file_format == 'parquet':
            # Read Parquet file
            df = pd.read_parquet(BytesIO(response['Body'].read()))
        elif file_format == 'csv':
            # Read CSV file
            csv_content = response['Body'].read().decode('utf-8')
            df = pd.read_csv(StringIO(csv_content))
        elif file_format == 'json':
            # Read JSON file
            json_content = response['Body'].read().decode('utf-8')
            df = pd.read_json(StringIO(json_content), orient='records')
        else:
            raise ValueError(f"Unsupported file format: {file_format}")
        
        return df
    except Exception as e:
        raise Exception(f"Error reading {bucket}/{key}: {str(e)}")


def extract_source1(aws_config: dict, bucket: str, source1_path: str) -> pd.DataFrame:
    """
    Extract Source 1 (Supply Chain Data) from S3
    
    Args:
        aws_config: AWS configuration
        bucket: S3 bucket name
        source1_path: S3 path to source1 file
    
    Returns:
        pandas DataFrame
    """
    print(f"Extracting Source 1 from: s3://{bucket}/{source1_path}")
    
    s3_client = create_s3_client(aws_config)
    df = read_from_s3(s3_client, bucket, source1_path)
    
    print(f"✓ Source 1 extracted: {len(df)} records")
    return df


def extract_source2(aws_config: dict, bucket: str, source2_path: str) -> pd.DataFrame:
    """
    Extract Source 2 (Financial Data) from S3
    
    Args:
        aws_config: AWS configuration
        bucket: S3 bucket name
        source2_path: S3 path to source2 file
    
    Returns:
        pandas DataFrame
    """
    print(f"Extracting Source 2 from: s3://{bucket}/{source2_path}")
    
    s3_client = create_s3_client(aws_config)
    df = read_from_s3(s3_client, bucket, source2_path)
    
    print(f"✓ Source 2 extracted: {len(df)} records")
    return df
