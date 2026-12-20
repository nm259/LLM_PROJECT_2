import os
from dotenv import load_dotenv
from smolagents import LiteLLMModel

load_dotenv()

model = LiteLLMModel(
    model_id="groq/openai/gpt-oss-20b",
    api_key=os.environ["GROQ_API_KEY"],
)

reply = model(
    [{"role": "user", "content": [{"type": "text", "text": "Say hello in one sentence."}]}]
)
print(reply.content)