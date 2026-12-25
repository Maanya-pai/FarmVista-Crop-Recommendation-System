# 1. Import the required libraries
import os
from dotenv import load_dotenv
from groq import Groq


# 2. Load the environment variables from .env
load_dotenv()


# 3. Retrieve the API key and model name
api_key = os.getenv("GROQ_API_KEY")
model_id = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")


# 4. Check whether the API key exists
if not api_key:
    raise ValueError(
        "API key not found. Check your .env file."
    )


# 5. Create a connection to Groq
client = Groq(api_key=api_key)


# 6. Send a question to the AI model
try:
    response = client.chat.completions.create(

        model=model_id,

        messages=[
            {
                "role": "system",
                "content": (
                    "You are FarmVista's agricultural "
                    "information assistant. Give clear, "
                    "educational explanations. Do not invent "
                    "crop suitability, local prices or yield "
                    "predictions. State when local verification "
                    "is needed."
                )
            },
            {
                "role": "user",
                "content": (
                    "In two short sentences, explain why "
                    "soil type matters when choosing a crop."
                )
            }
        ]
    )

    # 7. Extract and display the AI's answer
    answer = response.choices[0].message.content

    print("\nFarmVista AI Response:")
    print("----------------------")
    print(answer)

except Exception as error:
    print("\nSomething went wrong:")
    print(error)