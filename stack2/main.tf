provider "aws" {
  region = "us-east-1" # Region must match deployment region (Stack 1)
}

module "bedrock_kb" {
  source = "../modules/bedrock_kb"

  knowledge_base_name        = "my-bedrock-kb"
  knowledge_base_description = "Knowledge base connected to Aurora Serverless database"

  # --- STACK 1 OUTPUTS ---
  aurora_arn                 = "arn:aws:rds:us-east-1:188141153164:cluster:my-aurora-serverless-v3"
  aurora_endpoint            = "my-aurora-serverless-v3.cluster-cq8j9cvbgcur.us-east-1.rds.amazonaws.com"
  aurora_secret_arn          = "arn:aws:secretsmanager:us-east-1:188141153164:secret:my-aurora-serverless-v3-zbsVbj"
  s3_bucket_arn              = "arn:aws:s3:::bedrock-kb-v6-188141153164"
  # ------------------------
  
  aurora_db_name             = "myapp"
  aurora_table_name          = "bedrock_integration.bedrock_kb"
  aurora_primary_key_field   = "id"
  aurora_metadata_field      = "metadata"
  aurora_text_field          = "content"
  
  # CRITICAL FIX: This uses the exact misspelled name the module requires.
  aurora_verctor_field       = "embedding"
  
  # DO NOT INCLUDE: aurora_vector_field = "embedding"
  
  aurora_username            = "dbadmin"
}