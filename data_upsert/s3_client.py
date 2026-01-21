"""
Common S3 client module for data generation and upload operations
"""

import os
import boto3
from botocore.exceptions import ClientError, NoCredentialsError
from typing import Optional


def create_s3_client(aws_config: dict = None):
    """
    Create and return an S3 client
    
    Args:
        aws_config: Dictionary with AWS credentials
            - access_key_id: AWS access key
            - secret_access_key: AWS secret key
            - region: AWS region (default: us-east-1)
    
    Returns:
        boto3 S3 client
    """
    if aws_config is None:
        aws_config = {
            'access_key_id': os.getenv('AWS_ACCESS_KEY_ID', ''),
            'secret_access_key': os.getenv('AWS_SECRET_ACCESS_KEY', ''),
            'region': os.getenv('AWS_REGION', 'us-east-1'),
        }
    
    if aws_config.get('access_key_id'):
        return boto3.client(
            's3',
            aws_access_key_id=aws_config['access_key_id'],
            aws_secret_access_key=aws_config['secret_access_key'],
            region_name=aws_config.get('region', 'us-east-1')
        )
    else:
        # Use default credentials (from environment or IAM role)
        return boto3.client('s3', region_name=aws_config.get('region', 'us-east-1'))


def upload_file_to_s3(s3_client, local_file_path: str, bucket: str, s3_key: str) -> bool:
    """
    Upload a file to S3
    
    Args:
        s3_client: boto3 S3 client
        local_file_path: Path to local file
        bucket: S3 bucket name
        s3_key: S3 object key (path in bucket)
    
    Returns:
        True if successful, False otherwise
    """
    import os
    
    try:
        print(f"Uploading {local_file_path} to s3://{bucket}/{s3_key}...")
        
        # Check if local file exists
        if not os.path.exists(local_file_path):
            raise FileNotFoundError(f"Local file not found: {local_file_path}")
        
        # Get file size for progress indication
        file_size = os.path.getsize(local_file_path)
        file_size_mb = file_size / (1024 * 1024)
        
        # Upload file
        s3_client.upload_file(local_file_path, bucket, s3_key)
        
        print(f"✓ Successfully uploaded {os.path.basename(local_file_path)} "
              f"({file_size_mb:.2f} MB) to s3://{bucket}/{s3_key}")
        return True
        
    except FileNotFoundError as e:
        print(f"✗ Error: {str(e)}")
        return False
    except NoCredentialsError:
        print("✗ Error: AWS credentials not found. Please configure AWS credentials.")
        return False
    except ClientError as e:
        error_code = e.response.get('Error', {}).get('Code', 'Unknown')
        if error_code == 'NoSuchBucket':
            print(f"✗ Error: S3 bucket '{bucket}' does not exist.")
        elif error_code == 'AccessDenied':
            print(f"✗ Error: Access denied. Check your AWS credentials and bucket permissions.")
        else:
            print(f"✗ Error uploading file: {str(e)}")
        return False
    except Exception as e:
        print(f"✗ Unexpected error: {str(e)}")
        return False
