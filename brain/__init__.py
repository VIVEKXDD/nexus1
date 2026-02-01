import json

# Load long_term_memory.json
with open('brain/long_term_memory.json', 'r') as f:
    long_term_memory = json.load(f)

def get_error_explanation(error_code):
    return long_term_memory.get('error_explanations', {}).get(error_code, 'Unknown error')

def get_bank_info(bank_id):
    return long_term_memory.get('bank_info', {}).get(bank_id, 'Unknown bank')