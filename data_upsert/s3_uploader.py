"""
S3 upload module for uploading generated data files
"""

import os
from pathlib import Path
from typing import Optional, Dict
from s3_client import create_s3_client, upload_file_to_s3


def find_file_in_directory(directory: str, filename: str) -> Optional[str]:
    """Find file in directory (with or without extension)"""
    dir_path = Path(directory)
    
    # Try exact match first
    exact_path = dir_path / filename
    if exact_path.exists():
        return str(exact_path)
    
    # Try with different extensions
    base_name = Path(filename).stem
    extensions = ['.parquet', '.csv', '.json']
    
    for ext in extensions:
        file_path = dir_path / f"{base_name}{ext}"
        if file_path.exists():
            return str(file_path)
    
    return None


def upload_files_to_s3(
    aws_config: Dict,
    bucket: str,
    source1_path: Optional[str] = None,
    source2_path: Optional[str] = None,
    s3_source1_key: Optional[str] = None,
    s3_source2_key: Optional[str] = None,
    data_dir: str = '.',
    skip_source1: bool = False,
    skip_source2: bool = False
) -> Dict[str, bool]:
    """
    Upload generated files to S3
    
    Args:
        aws_config: AWS configuration dictionary
        bucket: S3 bucket name
        source1_path: Local path to source1 file (optional, will auto-detect if not provided)
        source2_path: Local path to source2 file (optional, will auto-detect if not provided)
        s3_source1_key: S3 key for source1 file
        s3_source2_key: S3 key for source2 file
        data_dir: Local directory containing data files
        skip_source1: Skip uploading source1 file
        skip_source2: Skip uploading source2 file
    
    Returns:
        Dictionary with upload results (True/False for each file)
    """
    # Create S3 client
    try:
        s3_client = create_s3_client(aws_config)
    except Exception as e:
        print(f"✗ Error creating S3 client: {str(e)}")
        return {'source1': False, 'source2': False}
    
    if not bucket:
        print("✗ Error: S3 bucket not specified.")
        return {'source1': False, 'source2': False}
    
    print("=" * 60)
    print("Uploading files to S3")
    print("=" * 60)
    print(f"S3 Bucket: {bucket}")
    print(f"Local Data Directory: {data_dir}")
    print()
    
    results = {}
    
    # Upload Source 1
    if not skip_source1:
        if source1_path:
            local_source1 = source1_path
        else:
            # Auto-detect source1 file
            local_source1 = find_file_in_directory(data_dir, 'source1_supply_chain.parquet')
            if not local_source1:
                local_source1 = find_file_in_directory(data_dir, 'source1_supply_chain')
        
        if local_source1 and os.path.exists(local_source1):
            s3_key = s3_source1_key or 'source1_supply_chain.parquet'
            results['source1'] = upload_file_to_s3(s3_client, local_source1, bucket, s3_key)
        else:
            print(f"✗ Source 1 file not found. Skipping...")
            results['source1'] = False
    else:
        results['source1'] = None  # Skipped
    
    # Upload Source 2
    if not skip_source2:
        if source2_path:
            local_source2 = source2_path
        else:
            # Auto-detect source2 file
            local_source2 = find_file_in_directory(data_dir, 'source2_financial.parquet')
            if not local_source2:
                local_source2 = find_file_in_directory(data_dir, 'source2_financial')
        
        if local_source2 and os.path.exists(local_source2):
            s3_key = s3_source2_key or 'source2_financial.parquet'
            results['source2'] = upload_file_to_s3(s3_client, local_source2, bucket, s3_key)
        else:
            print(f"✗ Source 2 file not found. Skipping...")
            results['source2'] = False
    else:
        results['source2'] = None  # Skipped
    
    print()
    print("=" * 60)
    success_count = sum(1 for v in results.values() if v is True)
    total_count = sum(1 for v in results.values() if v is not None)
    
    if success_count == total_count and total_count > 0:
        print(f"✓ Upload complete! {success_count}/{total_count} files uploaded successfully.")
    elif total_count > 0:
        print(f"⚠ Upload completed with errors. {success_count}/{total_count} files uploaded successfully.")
    print("=" * 60)
    
    return results
