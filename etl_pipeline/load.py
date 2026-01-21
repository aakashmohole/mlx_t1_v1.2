"""
Load module - Writes processed data to S3 and optionally Iceberg
"""

import pandas as pd
import boto3
from io import StringIO, BytesIO
from datetime import datetime
from typing import Optional
from s3_client import create_s3_client
from pyiceberg.catalog import load_catalog
import pyarrow as pa
import json

def write_to_s3(s3_client, df: pd.DataFrame, bucket: str, key: str, format: str = 'parquet'):
    """
    Write DataFrame to S3
    
    Args:
        s3_client: boto3 S3 client
        df: pandas DataFrame
        bucket: S3 bucket name
        key: S3 object key
        format: Output format ('parquet', 'csv', 'json')
    """
    try:
        if format.lower() == 'parquet':
            # Write parquet to bytes buffer (binary format)
            buffer = BytesIO()
            df.to_parquet(buffer, index=False, engine='pyarrow', compression='snappy')
            buffer.seek(0)
            s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=buffer.getvalue()
            )
        elif format.lower() == 'csv':
            # Write CSV to string buffer (text format)
            buffer = StringIO()
            df.to_csv(buffer, index=False)
            s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=buffer.getvalue().encode('utf-8')
            )
        elif format.lower() == 'json':
            # Write JSON to string buffer (text format)
            buffer = StringIO()
            df.to_json(buffer, orient='records', indent=2)
            s3_client.put_object(
                Bucket=bucket,
                Key=key,
                Body=buffer.getvalue().encode('utf-8')
            )
        else:
            raise ValueError(f"Unsupported format: {format}")
    except Exception as e:
        raise Exception(f"Error writing to {bucket}/{key}: {str(e)}")


def prepare_for_export(df: pd.DataFrame) -> pd.DataFrame:
    """
    Prepare DataFrame for export by converting arrays to strings if needed for CSV/JSON
    
    Args:
        df: DataFrame to prepare
    
    Returns:
        Prepared DataFrame
    """
    df_export = df.copy()
    
    # Convert list columns to string representation for CSV/JSON export
    for col in df_export.columns:
        if df_export[col].dtype == 'object':
            # Check if column contains lists
            sample = df_export[col].dropna().iloc[0] if len(df_export[col].dropna()) > 0 else None
            if isinstance(sample, list):
                df_export[col] = df_export[col].apply(
                    lambda x: '; '.join(map(str, x)) if isinstance(x, list) else x
                )
    
    return df_export


def load_to_s3(
    aws_config: dict,
    df: pd.DataFrame,
    bucket: str,
    output_path: str,
    output_name: str,
    output_format: str = 'parquet'
) -> str:
    """
    Load processed data to S3
    
    Args:
        aws_config: AWS configuration
        df: DataFrame to load
        bucket: S3 bucket name
        output_path: S3 output path prefix
        output_name: Output file name (without extension)
        output_format: Output format ('parquet', 'csv', 'json')
    
    Returns:
        S3 key of the uploaded file
    """
    print(f"Loading data to S3: {output_name}")
    
    s3_client = create_s3_client(aws_config)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    s3_key = f"{output_path}{output_name}_{timestamp}.{output_format}"
    
    # Prepare data for export
    if output_format in ['csv', 'json']:
        df_export = prepare_for_export(df)
    else:
        df_export = df
    
    # Write to S3
    write_to_s3(s3_client, df_export, bucket, s3_key, output_format)
    
    print(f"✓ Successfully loaded to s3://{bucket}/{s3_key}")
    return s3_key


def load_corporate_registry(
    aws_config: dict,
    df: pd.DataFrame,
    bucket: str,
    output_path: str,
    output_format: str = 'parquet'
) -> str:
    """
    Load harmonized corporate registry to S3
    
    Args:
        aws_config: AWS configuration
        df: Corporate registry DataFrame
        bucket: S3 bucket name
        output_path: S3 output path prefix
        output_format: Output format
    
    Returns:
        S3 key of the uploaded file
    """
    return load_to_s3(
        aws_config=aws_config,
        df=df,
        bucket=bucket,
        output_path=output_path,
        output_name="corporate_registry",
        output_format=output_format
    )


def create_glue_client(aws_config: dict):
    """
    Create AWS Glue client
    
    Args:
        aws_config: AWS configuration dictionary
    
    Returns:
        boto3 Glue client
    """
    if aws_config.get('access_key_id'):
        return boto3.client(
            'glue',
            aws_access_key_id=aws_config['access_key_id'],
            aws_secret_access_key=aws_config['secret_access_key'],
            region_name=aws_config.get('region', 'us-east-1')
        )
    else:
        return boto3.client('glue', region_name=aws_config.get('region', 'us-east-1'))

def iceberg_upsert(
    df: pd.DataFrame,
    aws_config: dict,
    database_name: str,
    table_name: str,
    s3_location: str,
    s3_bucket: str,
    partition_key: Optional[str] = None
):
    """Fixed pyiceberg AWS Glue Catalog connection"""
    print(f"🔄 Writing to Iceberg: {database_name}.{table_name}")
    
    # Prepare data (lists → JSON strings)
    list_columns = ['activity_places', 'top_suppliers', 'main_customers']
    for col in list_columns:
        if col in df.columns:
            df[col] = df[col].apply(lambda x: json.dumps(x) if isinstance(x, list) else str(x))
    
    if partition_key and partition_key not in df.columns:
        df[partition_key] = pd.Timestamp.now().strftime('%Y-%m-%d')
    
    try:
        import pyarrow as pa
        from pyiceberg.catalog import load_catalog
        
        catalog = load_catalog(
            "glue_catalog",
            **{
                "type": "glue",
                "glue.region": aws_config.get('region', 'us-east-1'),
                "glue.id": "197633664132"
            }
        )

        
        # Load your pre-created table
        table = catalog.load_table(f"{database_name}.{table_name}")
        
        # Convert to Arrow and append
        arrow_table = pa.Table.from_pandas(df, preserve_index=False)
        table.append(arrow_table)
        
        print(f"✅ SUCCESS: {len(df)} rows → {database_name}.{table_name}")
        
    except Exception as e:
        print(f"✗ Iceberg failed: {str(e)}")
        print("   Fallback to S3...")
        return load_to_s3(aws_config, df, s3_bucket, "iceberg_fallback/", f"{table_name}_backup")

# def iceberg_upsert(
#     df: pd.DataFrame,
#     aws_config: dict,
#     database_name: str,
#     table_name: str,
#     s3_location: str,
#     s3_bucket: str,
#     partition_key: Optional[str] = None
# ):
#     """
#     Upsert data to Apache Iceberg table using AWS Glue Data Catalog
    
#     Args:
#         df: DataFrame to upsert
#         aws_config: AWS configuration
#         database_name: Glue database name
#         table_name: Table name
#         s3_location: S3 location for the table (e.g., s3://bucket/path/)
#         s3_bucket: S3 bucket for staging data
#         partition_key: Optional partition column name
    
#     Note:
#         This implementation:
#         1. Creates/updates Iceberg table in Glue Data Catalog
#         2. Writes data to S3 in Parquet format
#         3. Uses AWS Glue's Iceberg support
#     """
#     print(f"Upserting data to Iceberg table: {database_name}.{table_name}")
    
#     try:
#         # Create Glue client
#         glue_client = create_glue_client(aws_config)
        
#         # Prepare schema from DataFrame
#         schema = {}
#         for col in df.columns:
#             dtype = str(df[col].dtype)
#             schema[col] = dtype
        
#         # Create table if it doesn't exist
#         partition_keys = [partition_key] if partition_key and partition_key in df.columns else None
#         create_iceberg_table_if_not_exists(
#             glue_client=glue_client,
#             database_name=database_name,
#             table_name=table_name,
#             s3_location=s3_location,
#             schema=schema,
#             partition_keys=partition_keys
#         )
        
#         # Write data to S3 in Parquet format (Iceberg compatible)
#         s3_client = create_s3_client(aws_config)
#         timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
#         # Parse S3 location
#         if s3_location.startswith('s3://'):
#             # Extract bucket and path from s3:// URL
#             s3_parts = s3_location[5:].split('/', 1)
#             staging_bucket = s3_parts[0]
#             base_path = s3_parts[1] if len(s3_parts) > 1 else ''
#         else:
#             # Assume it's just a path, use provided bucket
#             staging_bucket = s3_bucket
#             base_path = s3_location.lstrip('/')
        
#         # Write to staging location
#         staging_path = f"{base_path.rstrip('/')}/staging/{timestamp}/" if base_path else f"staging/{timestamp}/"
        
#         # Convert DataFrame to Parquet and upload
#         # For partitioned tables, write to partition-specific paths
#         if partition_key and partition_key in df.columns:
#             # Write partitioned data
#             partitions_written = []
#             for partition_value, partition_df in df.groupby(partition_key):
#                 partition_path = f"{staging_path}{partition_key}={partition_value}/"
#                 buffer = BytesIO()
#                 partition_df.drop(columns=[partition_key]).to_parquet(
#                     buffer,
#                     index=False,
#                     engine='pyarrow',
#                     compression='snappy'
#                 )
#                 buffer.seek(0)
                
#                 partition_key_path = f"{partition_path}data.parquet"
#                 s3_client.put_object(
#                     Bucket=staging_bucket,
#                     Key=partition_key_path,
#                     Body=buffer.getvalue()
#                 )
#                 partitions_written.append(f"{partition_key}={partition_value}")
#                 print(f"  Written partition {partition_key}={partition_value}")
            
#             print(f"✓ Data written to staging: s3://{staging_bucket}/{staging_path}")
#             print(f"  Partitions: {', '.join(partitions_written)}")
#         else:
#             # Write non-partitioned data
#             buffer = BytesIO()
#             df.to_parquet(
#                 buffer,
#                 index=False,
#                 engine='pyarrow',
#                 compression='snappy'
#             )
#             buffer.seek(0)
            
#             staging_key = f"{staging_path}data.parquet"
#             s3_client.put_object(
#                 Bucket=staging_bucket,
#                 Key=staging_key,
#                 Body=buffer.getvalue()
#             )
#             print(f"✓ Data written to staging: s3://{staging_bucket}/{staging_key}")
        
#         print(f"✓ Iceberg table {database_name}.{table_name} ready for querying")
#         print(f"  Note: For full transactional upsert, use AWS Glue ETL job or Spark")
        
#         # Note: For actual transactional upsert (MERGE), you would need to:
#         # 1. Use AWS Glue ETL job with Iceberg support
#         # 2. Or use Spark with Iceberg libraries
#         # 3. Or use pyiceberg with Glue catalog (requires additional setup)
        
#     except Exception as e:
#         print(f"✗ Error in Iceberg upsert: {str(e)}")
#         import traceback
#         traceback.print_exc()
#         raise
