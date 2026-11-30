"""Practice evaluation with metrics in Langfuse"""

# imports
import time
from dotenv import load_dotenv
from typing import TypedDict, Annotated
from langgraph.graph.message import add_messages
from langchain_core.tools import tool
from langchain_ollama import ChatOllama
from langgraph.graph import StateGraph, START
from langgraph.prebuilt import ToolNode, tools_condition
from langchain_core.messages import SystemMessage, HumanMessage
from langfuse.langchain import CallbackHandler
from langfuse import get_client, observe

load_dotenv()

fuse = get_client()

# state

class State(TypedDict):
    messages: Annotated[list, add_messages]

# tools

@tool
def get_car_price(car_name: str) -> int|None:
    """Get the car price from the cars name"""

    cars = {
        'ford': 145,
        'lamborguinni': 200,
        'ferrari': 185,
    }

    return cars.get(car_name, None)

all_tools = [get_car_price]

# model

model = ChatOllama(model='llama3.2:3b', temperature=0)
model_with_prices = model.bind_tools(all_tools)

# define nodes

def chatbot(state: State) -> dict:
    result = model_with_prices.invoke(state['messages'])
    return {'messages': [result]}

# connect nodes

builder = StateGraph(State)

builder.add_node('chatbot', chatbot)
builder.add_node('tools', ToolNode(all_tools))

builder.add_edge(START, 'chatbot')
builder.add_conditional_edges('chatbot', tools_condition)
builder.add_edge('tools', 'chatbot')

graph = builder.compile()

# evaluation

dataset = [
    {'question': 'What is the cost of the car ford?', 'expected': '145'},
    {'question': 'What is the cost of the car lamborguinni?', 'expected': '200'},
    {'question': 'What is the cost of the car ferrari?', 'expected': '185'},
]

@observe(name='car-price-eval')
def evaluate(question: str, expected: str) -> int:
    messages = [
        SystemMessage(content='You are a car price assistant. ALWAYS use get_car_price. NEVER invent prices.'),
        HumanMessage(content=question),
    ]

    start = time.time()
    result = graph.invoke({'messages': messages}, config={'callbacks': [CallbackHandler()]})
    latency = time.time() - start

    answer = result['messages'][-1].content
    correct = 1 if expected in answer else 0

    # metrics saved in the trace
    fuse.score_current_trace(name='correct', value=correct)
    fuse.score_current_trace(name='latency_seconds', value=round(latency, 2))

    print()
    print(f'{question} -> {answer} | correct={correct} | latency={latency:.2f}s')

    return correct

results = [evaluate(item['question'], item['expected']) for item in dataset]

print()
print(f'Accuracy: {sum(results)}/{len(results)} = {sum(results) / len(results):.0%}')

fuse.flush()
