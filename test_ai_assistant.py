# ==========================================
# FARMVISTA - AI ASSISTANT TEST
# ==========================================

from ai_assistant import ask_farmvista


answer = ask_farmvista(

    question="Why has FarmVista ranked Paddy first?",

    soil_type="Loamy",

    season="Kharif",

    rainfall="Medium",

    water_availability="High"

)


print("\n========== FARMVISTA AI ==========")

print(answer)

print("\n==================================")