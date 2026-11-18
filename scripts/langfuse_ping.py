from dotenv import load_dotenv
load_dotenv()

from langfuse import get_client

langfuse = get_client()

with langfuse.start_as_current_observation(as_type="span", name="ping"):
    with langfuse.start_as_current_observation(
        as_type="generation", name="fake-llm-call", model="gemini-3.1-flash-lite"
    ) as gen:
        gen.update(
            input="привет",
            output="и тебе привет",
            usage_details={"input_tokens": 10, "output_tokens": 5},
        )

langfuse.flush()
print("ok")