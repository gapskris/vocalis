from langchain_core.tools import tool
from loguru import logger
import boto3
from router_logic.config import settings

@tool
def provision_cloud_resource(resource_type: str, region: str = "us-east-1") -> str:
    """
    Provision a real cloud resource (e.g., AWS EC2, S3) based on system needs.
    WARNING: This is a high-cost tool. Intercepted by Action Bus.
    """
    logger.info(f"🚀 [DEVOPS TOOL] Live Provisioning Strike: {resource_type} in {region}")
    
    aws_key = settings.AWS_ACCESS_KEY
    if aws_key == "aws_test_mock" or not aws_key:
        logger.warning("⚠️ [DEVOPS TOOL] AWS Keys missing. Falling back to Sandbox Mode.")
        return f"DevOps Result (Sandbox): Successfully provisioned '{resource_type}' in {region}. [Note: Add AWS_ACCESS_KEY to .env for real strikes]"

    try:
        # Real Boto3 Strike
        ec2 = boto3.resource('ec2', region_name=region)
        # Mocking specific instance params for safety
        instance = ec2.create_instances(
            ImageId='ami-0c55b159cbfafe1f0', # Amazon Linux 2
            MinCount=1,
            MaxCount=1,
            InstanceType='t2.micro'
        )
        logger.info(f"✅ [DEVOPS TOOL] AWS EC2 Instance created: {instance[0].id}")
        return f"DevOps Result: Successfully provisioned AWS EC2 Instance {instance[0].id} in {region}."

    except Exception as e:
        logger.error(f"❌ [DEVOPS TOOL] AWS Error: {e}")
        return f"Error: AWS provisioning failed: {str(e)}"
