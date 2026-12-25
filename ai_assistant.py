# ==========================================
# FARMVISTA - GROQ AI ASSISTANT
# ==========================================

# STEP 1: Import libraries

import os

from pathlib import Path
from dotenv import load_dotenv
from groq import Groq

from crop_recommender import recommend_crops


# STEP 2: Locate the project folder

PROJECT_FOLDER = Path(__file__).resolve().parent


# STEP 3: Load environment variables

load_dotenv(PROJECT_FOLDER / ".env")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")

GROQ_MODEL = os.getenv(
    "GROQ_MODEL",
    "openai/gpt-oss-20b"
)


# STEP 4: Define the AI's behaviour
SYSTEM_PROMPT = """
You are FarmVista's agricultural information assistant.

FarmVista is an educational crop recommendation prototype.

You have access to:
1. The user's four selected farm conditions.
2. Crop rankings produced by FarmVista's Random Forest.
3. Crop descriptions and cultivation notes from its
   reference CSV file.

FOLLOW THESE RULES STRICTLY:

1. Explain model rankings accurately.
   A higher relative model score means the classifier
   assigned that crop a higher score based on patterns
   learned from its training dataset.

2. Do not invent reasons for a crop's ranking.
   Do not claim that a particular soil, rainfall level,
   season or water availability makes a crop suitable
   unless that specific relationship is supported by
   the supplied agricultural reference.

3. Do not turn a model score into a farming-success
   probability, yield prediction or profitability estimate.

4. Use only the supplied crop descriptions,
   cultivation notes, regional notes and references
   for crop-specific factual explanations.

5. If the supplied information does not establish
   an answer, say so clearly.

6. Do not invent sowing dates, varieties, fertilizer
   doses, pesticide doses, prices or yield figures.

7. Do not claim to have checked live weather,
   market conditions or local agricultural guidelines.

8. Recommend consulting the relevant local KVK or
   agricultural university when location-specific
   verification is needed.

9. Use simple language suitable for farmers,
   students and village coordinators.

10. Clearly distinguish model-generated rankings
    from verified agricultural information.

IMPORTANT:
FarmVista's current training dataset has only
28 manually curated illustrative records.
It is not a field-validated agricultural dataset.

Never present its output as a definitive
agricultural recommendation.
"""


# STEP 5: Create the AI question-answering function

def ask_farmvista(
    question,
    soil_type,
    season,
    rainfall,
    water_availability
):

    # Check whether the user entered a question
    if not question or not question.strip():

        return "Please enter a question first."


    # Check whether the API key is available
    if not GROQ_API_KEY:

        return (
            "Groq API key not found. "
            "Please check your .env file."
        )


    try:

        # STEP 6: Get the current crop recommendations

        recommendations = recommend_crops(

            soil_type=soil_type,

            season=season,

            rainfall=rainfall,

            water_availability=water_availability

        )


        # STEP 7: Prepare context for the AI

        farm_context = f"""
        DATASET LIMITATION:

        FarmVista's model was trained on only 28 illustrative records. Its rankings are not field-validated.
        The model does not independently establish agronomic suitability.
        
        CURRENT FARM CONDITIONS:

        Soil type: {soil_type}
        Growing season: {season}
        Rainfall: {rainfall}
        Water availability: {water_availability}


        CURRENT FARMVISTA RECOMMENDATIONS:
        """

        for item in recommendations:

            farm_context += f"""

            Crop: {item['crop']}
            Category: {item['category']}
            Relative model score: {item['score']}%

            Description: {item['description']}

            Cultivation notes:
            {item['cultivation_notes']}

            Regional note:
            {item['regional_note']}

            Reference:
            {item.get('source_url', 'Not available')}

            """


        # STEP 8: Create the Groq client

        client = Groq(
            api_key=GROQ_API_KEY
        )


        # STEP 9: Send the request to Groq

        response = client.chat.completions.create(

            model=GROQ_MODEL,

            messages=[

                {
                    "role": "system",
                    "content": SYSTEM_PROMPT
                },

                {
                    "role": "user",
                    "content": f"""
                    Here is the current FarmVista context:

                    {farm_context}

                    USER QUESTION:

                    {question}
                    """
                }

            ]

        )


        # STEP 10: Extract the AI response

        answer = response.choices[0].message.content

        return answer or "The AI did not return a text response."


    except Exception as error:

        # Print technical details in the terminal
        print(
            "FarmVista AI error:",
            type(error).__name__
        )

        # Display a friendly message in the interface
        return (
            "I couldn't connect to the AI service. "
            "Please check your internet connection, "
            "Groq API key and API usage limits, then try again."
        )