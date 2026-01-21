"""
Common S3 client module for ETL operations
"""

import os
import boto3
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
