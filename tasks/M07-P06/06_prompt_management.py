"""Practice managing prompts and their versions"""

# imports
from dotenv import load_dotenv
from langfuse import get_client

load_dotenv()

fuse = get_client()

# prompts

prompt1_prod_v1 = fuse.create_prompt(
    name='car-assistant',
    type='text',
    prompt='Answer this question shortly: {{question}}',
    labels=['prod'],
)

prompt1_prod_v2 = fuse.create_prompt(
    name='car-assistant',
    type='text',
    prompt='Answer this question fastly, clearly and SHORTLY: {{question}}',
    labels=['prod'],
)

prompt2_dev_v1 = fuse.create_prompt(
    name='car-assistant',
    type='text',
    prompt='Answer this question detailled: {{question}}',
    labels=['dev'],
)

prompt2_dev_v2 = fuse.create_prompt(
    name='car-assistant',
    type='text',
    prompt='Answer this question clearly and detailled: {{question}}',
    labels=['dev'],
)
# use prompts

prod_prompt = fuse.get_prompt('car-assistant', label='prod')
dev_prompt = fuse.get_prompt('car-assistant', label='dev')

print()
print(f'prod (v{prod_prompt.version}): {prod_prompt.compile(question="What is the cost of the car ford?")}')
print(f'dev  (v{dev_prompt.version}): {dev_prompt.compile(question="What is the cost of the car ford?")}')
