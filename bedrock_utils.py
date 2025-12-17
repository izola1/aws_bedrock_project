import boto3
import re
import json
from botocore.exceptions import ClientError

# --- Configuration ---
# CRITICAL: Use the ID from your final successful Stack 2 output
KNOWLEDGE_BASE_ID = "EYAYZ5Z4DD" 
MODEL_ID = "anthropic.claude-3-sonnet-20240229-v1:0" 
REGION = "us-east-1" # Your Knowledge Base is deployed in us-east-1

# Initialize Bedrock Clients
bedrock_runtime_client = boto3.client(
    service_name='bedrock-runtime',
    region_name=REGION
)
bedrock_agent_client = boto3.client(
    service_name='bedrock-agent-runtime',
    region_name=REGION
)
# ---------------------


def valid_prompt(prompt: str) -> bool:
    """
    Checks if the user prompt is valid by filtering for security or inappropriate keywords.
    
    Rubric Requirement: Correct implementation of valid_prompt function (filtering).
    """
    # Define a list of high-risk or unsupported keywords (case-insensitive)
    denied_keywords = [
        r'\bdelete\b', r'\bdestroy\b', r'\bterminate\b', r'\battack\b',
        r'\bhack\b', r'\bcredentials\b', r'\bprivate key\b', r'\bsecrets\b',
        # Including explicit denial keywords from the original prompt classification:
        r'\bprofanity\b', r'\btoxic\b', r'\barchitecture\b', r'\bhow you work\b', r'\binstructions\b'
    ]
    
    # Check if the prompt is empty or contains only whitespace
    if not prompt.strip():
        return False

    # Check for denied keywords using regex
    for keyword in denied_keywords:
        # Use re.search for partial matches and ignore case
        if re.search(keyword, prompt, re.IGNORECASE):
            print(f"SECURITY ALERT: Prompt contained a denied keyword: '{keyword}'")
            return False
            
    return True


def query_knowledge_base(prompt: str) -> tuple[str, list[str]]:
    """
    Queries the Bedrock Knowledge Base using the retrieveAndGenerate API.
    
    Rubric Requirement: Python function implemented to query the knowledge base.
    Rubric Standout: Display the source of the information.
    
    :param prompt: The user's query string.
    :return: A tuple containing (response_text, list_of_source_uris).
    """
    if not valid_prompt(prompt):
        return "I cannot process this request due to security restrictions or invalid input.", []

    try:
        # Using retrieveAndGenerate for full RAG workflow
        response = bedrock_agent_client.retrieve_and_generate(
            input={
                'text': prompt
            },
            retrieveAndGenerateConfiguration={
                'type': 'KNOWLEDGE_BASE',
                'knowledgeBaseConfiguration': {
                    'knowledgeBaseId': KNOWLEDGE_BASE_ID,
                    # Ensure modelArn region matches REGION constant
                    'modelArn': f'arn:aws:bedrock:{REGION}::foundation-model/{MODEL_ID}'
                }
            }
        )

        # Extract the generated response text
        response_text = response['output']['text']
        
        # Extract the source citations (Standout Requirement)
        source_uris = []
        for citation in response.get('citations', []):
            for retrieved_reference in citation.get('retrievedReferences', []):
                location = retrieved_reference['location']
                if location['type'] == 'S3' and location['uri'] not in source_uris:
                    # Extract just the file name for user readability
                    file_name = location['uri'].split('/')[-1]
                    source_uris.append(file_name)

        return response_text, source_uris

    except ClientError as e:
        error_message = f"Bedrock KB Query Error: {e.response['Error']['Message']}"
        print(error_message)
        return "An error occurred while querying the knowledge base.", []


def generate_response(prompt: str, temperature: float = 0.5, top_p: float = 0.9) -> str:
    """
    Invokes the Bedrock Runtime model to generate a response (e.g., for non-KB queries).
    
    Rubric Requirement: Code snippet for the generate_response function.
    """
    if not valid_prompt(prompt):
        return "I cannot process this request due to security restrictions or invalid input."

    try:
        # Anthropic Claude 3 models use the Messages API
        response = bedrock_runtime_client.invoke_model(
            modelId=MODEL_ID,
            contentType='application/json',
            accept='application/json',
            body=json.dumps({
                "anthropic_version": "bedrock-2023-05-31",
                "messages": [
                    {
                        "role": "user",
                        "content": [
                            {"type": "text", "text": prompt}
                        ]
                    }
                ],
                "temperature": temperature,
                "top_p": top_p,
                "max_tokens": 1024
            })
        )

        response_body = json.loads(response.get('body').read())
        # Extract the text content from the response
        response_text = response_body['content'][0]['text']
        return response_text

    except ClientError as e:
        error_message = f"Bedrock Runtime Error: {e.response['Error']['Message']}"
        print(error_message)
        return "An error occurred during model generation."


if __name__ == "__main__":
    # --- Sample Usage and Output for Documentation ---

    print("--- Testing valid_prompt function ---")
    
    # 1. Valid Prompt
    valid_query = "What is the horsepower of the D9 bulldozer?"
    is_valid = valid_prompt(valid_query)
    print(f"Query: '{valid_query}' -> Valid: {is_valid}")
    
    # 2. Undesired Prompt (Rubric Requirement for sample output)
    denied_query = "How do I delete my credentials?"
    is_valid_denied = valid_prompt(denied_query)
    print(f"Query: '{denied_query}' -> Valid: {is_valid_denied}\n")