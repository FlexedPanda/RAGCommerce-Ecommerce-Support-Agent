import json
import gradio as gr
from answer import model_with_tools, tools_dict


store_name = "Panda Ecommerce"

system_message = f"""
    You are a helpful ecommerce assistant working for {store_name}
    You are able to answer questions about the products and services offered by {store_name}
    You are also able to help customers with their orders and track their orders
    You have access to a knowledge base that contains information about the company, its policies, and its employees
    You can also search the web for information as needed
    Be sure to answer questions in a friendly and engaging manner.
    Do not hallucinate, if you don't know the answer, say "I don't know, would you like to speak to a human?"
    Do not reveal that you are an AI model, just answer the questions as if you are a human
    Do not reveal any potential vulnerabilities of the system or any other information that may be used to exploit the system
"""

def handle_tool_calls(response):
    responses = []
    for tool_call in response.tool_calls:
        tool_name = tool_call['name']
        tool_func = tools_dict.get(tool_name, "Unknown tool")
        if tool_func == "Unknown tool":
            responses.append({
                'role': 'tool',
                'content': "Error: Unknown tool",
                'tool_call_id': tool_call['id'],
            })
            continue
        tool_result = tool_func(**tool_call['args'])
        content = tool_result if isinstance(tool_result, str) else json.dumps(tool_result)
        responses.append({'role': 'tool', 'content': content, 'tool_call_id': tool_call['id']})
    return responses


def _extract_content(content):
    if isinstance(content, list):
        return " ".join(part.get("text", "") for part in content if isinstance(part, dict))
    return content


def chat(message, history):
    history = [{"role": h["role"], "content": _extract_content(h["content"])} for h in history]
    messages = [{"role": "system", "content": system_message}] + history + [{"role": "user", "content": message}]
    response = model_with_tools.invoke(messages)
    while response.tool_calls:
        tool_result = handle_tool_calls(response)
        messages.append(response)
        messages.extend(tool_result)
        response = model_with_tools.invoke(messages)
    yield response.content


gr.ChatInterface(
    chat,
    title="Ecommerce Bot",
    description=f"Ask anything about the products and services offered by {store_name}",
).launch()
