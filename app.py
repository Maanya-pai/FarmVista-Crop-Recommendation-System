# ==========================================
# FARMVISTA - MAIN WEB APPLICATION
# ==========================================

# STEP 1: Import libraries
import gradio as gr

from crop_recommender import recommend_crops
from pdf_report import create_pdf_report
from ai_assistant import ask_farmvista

import pandas as pd
import plotly.express as px

from community_analysis import (
    add_crop_allocation,
    analyze_community
)

import os


# STEP 2: Create a function to format recommendations

def generate_recommendations(
    soil_type,
    season,
    rainfall,
    water_availability
):

    # Call our existing recommendation engine
    results = recommend_crops(
        soil_type=soil_type,
        season=season,
        rainfall=rainfall,
        water_availability=water_availability
    )

    # Prepare the result heading
    output = [
        "## Ranked Crop Candidates",
        (
            "> The following scores represent relative model "
            "scores, not guaranteed crop suitability or yield."
        )
    ]

    # Display each recommended crop
    for position, result in enumerate(results, start=1):

        output.append(
            f"### {position}. {result['crop']}"
        )

        output.append(
            f"**Category:** {result['category']}"
        )

        output.append(
            f"**Relative model score:** {result['score']:.2f}%"
        )

        output.append(
            f"**Description:** {result['description']}"
        )

        output.append(
            f"**Cultivation notes:** "
            f"{result['cultivation_notes']}"
        )

        output.append(
            f"**Regional note:** {result['regional_note']}"
        )

        if result.get("source_url"):
            output.append(
                f"**Agricultural reference:** "
                f"[View source]({result['source_url']})"
            )

        output.append("---")

    output.append(
        "**Disclaimer:** FarmVista is an educational "
        "decision-support prototype. Verify local conditions "
        "and consult agricultural experts before sowing."
    )
    
    farm_conditions = {
        "Soil Type": soil_type,
        "Growing Season": season,
        "Rainfall": rainfall,
        "Water Availability": water_availability
    }

    pdf_path = create_pdf_report(
        farm_conditions,
        results
    )
    # Convert the list of text sections into Markdown
    return "\n\n".join(output), pdf_path


# STEP 3: Create the Gradio application
def save_community_record(
    farmer_code,
    village,
    season,
    total_land,
    crop,
    area
):

    try:

        message = add_crop_allocation(
            farmer_code,
            village,
            season,
            total_land,
            crop,
            area
        )

        return f"✅ {message}"

    except (ValueError, TypeError) as error:

        return f"❌ Could not save record: {error}"

def refresh_community_dashboard(selected_season, discussion_threshold):

    results = analyze_community(selected_season, discussion_threshold)

    distribution = results["crop_distribution"]

    summary = results["summary"]

    # Handle an empty dataset
    if distribution.empty:

        return (
            "No community records are available for this season.",
            pd.DataFrame(),
            None
        )

    # Prepare the summary
    summary_text = f"""
    ### Community Summary — {selected_season}

    **Participating farmers:** {summary['total_farmers']}

    **Reported total land:** {summary['total_reported_land']} acres

    **Total crop allocation:** {summary['total_allocated_area']} acres

    *A farmer may cultivate more than one crop, so farmer-share
    percentages can overlap.*
    """
    summary_text += f"""

    ### Crop Concentration Observation

    {results['concentration_note']}

    **Largest crop allocation:** {summary['top_crop']}

    **Land share:** {summary['top_crop_land_share']:.2f}%
    """

    # Create the crop allocation chart
    figure = px.bar(
        distribution,
        x="crop",
        y="allocated_area_acres",
        color="crop",
        text="allocated_area_acres",
        title=f"Crop-wise Land Allocation — {selected_season}",
        labels={
            "crop": "Crop",
            "allocated_area_acres": "Allocated land (acres)"
        }
    )

    figure.update_layout(
        showlegend=False,
        yaxis_title="Allocated land (acres)",
        xaxis_title="Crop"
    )

    figure.update_traces(
        texttemplate="%{text:.2f}",
        textposition="outside"
    )

    return summary_text, distribution, figure

with gr.Blocks(
    title="FarmVista - Crop Recommendation System"
) as demo:

    # Application heading
    gr.Markdown(
        """
        # 🌱 FarmVista

        ### AI-Assisted Crop Recommendation System

        Enter your agricultural conditions to explore
        suitable crop candidates.
        """
    )

    # Create the two tabs from our synopsis
    with gr.Tabs():

        # TAB 1: Farm Conditions
        with gr.Tab("Farm Conditions"):

            gr.Markdown(
                "## Enter Your Farm Conditions"
            )

            # Soil type dropdown
            soil_input = gr.Dropdown(
                choices=[
                    "Clay",
                    "Sandy",
                    "Loamy",
                    "Black",
                    "Red"
                ],
                value="Loamy",
                label="Soil Type"
            )

            # Growing season dropdown
            season_input = gr.Dropdown(
                choices=[
                    "Kharif",
                    "Rabi",
                    "Zaid"
                ],
                value="Kharif",
                label="Growing Season"
            )

            # Rainfall dropdown
            rainfall_input = gr.Dropdown(
                choices=[
                    "Low",
                    "Medium",
                    "High"
                ],
                value="Medium",
                label="Rainfall Level"
            )

            # Water availability dropdown
            water_input = gr.Dropdown(
                choices=[
                    "Low",
                    "Medium",
                    "High"
                ],
                value="High",
                label="Water Availability"
            )

            # Submit button
            submit_button = gr.Button(
                "Generate Recommendations",
                variant="primary"
            )

        # TAB 2: Crop Results
        with gr.Tab("Crop Results"):

            gr.Markdown(
                "## Your Crop Recommendations"
            )

            result_display = gr.Markdown(
                "Your recommendations will appear here "
                "after you submit the farm conditions."
            )
            report_file = gr.File(
                label="Download FarmVista PDF Report"
            )

         # TAB 3: AI ASSISTANT
        with gr.Tab("Ask FarmVista AI"):
                gr.Markdown(
                    """
                    ## 🌾 Ask FarmVista AI

                    Ask questions about your crop recommendations,
                    cultivation information and agricultural conditions.

                    First select your farm conditions in the
                    Farm Conditions tab.
                    """
                )

                question_input = gr.Textbox(
                   label="Ask your question",
                   placeholder=(
                   "Why has FarmVista ranked Paddy first?"
                ),
                lines=3
               )

                ask_button = gr.Button(
                   "Ask FarmVista AI",
                   variant="primary"
                )

                ai_response = gr.Markdown(
                  "Your AI response will appear here."
                )


                ask_button.click(

                fn=ask_farmvista,

                   inputs=[
                      question_input,
                      soil_input,
                      season_input,
                      rainfall_input,
                      water_input
                    ],

                   outputs=ai_response

                )
        # TAB 4: COMMUNITY ANALYSIS
        with gr.Tab("Community Analysis"):
                gr.Markdown("""# Community Crop Analysis
               Record participating farmers' crop plans and understand the distribution of agricultural land across different crops.
               **Note:** This module is intended for use by a village coordinator or project team."""
                ) 

                with gr.Row():

            # LEFT COLUMN: Farmer data entry
                   with gr.Column():

                      gr.Markdown("### Enter Farmer Information")

                   farmer_code_input = gr.Textbox(
                    label="Farmer Code",
                    placeholder="Example: F005"
                   )

                   village_input = gr.Textbox(
                    label="Village",
                    placeholder="Enter village name"
                   )

                   community_season_input = gr.Dropdown(
                    choices=["Kharif", "Rabi", "Zaid"],
                    value="Kharif",
                    label="Growing Season"
                   )

                   total_land_input = gr.Number(
                    label="Total Land (Acres)",
                    value=2
                   )

                   community_crop_input = gr.Dropdown(
                    choices=[
                    "Paddy",
                    "Ragi",
                    "Maize",
                    "Groundnut",
                    "Jowar",
                    "Chickpea",
                    "Cotton"
                    ],
                    label="Planned Crop"
                   )

                   allocated_area_input = gr.Number(
                    label="Area Allocated to Crop (Acres)",
                    value=1
                   )

                   save_community_button = gr.Button(
                    "Save Farmer Record",
                    variant="primary"
                   )

                   community_status = gr.Markdown(
                   "New records will be confirmed here."
                   )


                   # RIGHT COLUMN: Community analysis
                with gr.Column():

                   gr.Markdown("### Community Dashboard")

                analysis_season_input = gr.Dropdown(
                choices=[
                    "Kharif",
                    "Rabi",
                    "Zaid"
                ],
                value="Kharif",
                label="Select Season for Analysis"
                )
            
                discussion_threshold_input = gr.Slider(
                minimum=25,
                maximum=80,
                value=40,
                step=5,
                label="Crop Concentration Discussion Threshold (%)"
                )
            
                refresh_analysis_button = gr.Button(
                 "Refresh Community Analysis"
                )

                community_summary_output = gr.Markdown(
                 "Community summary will appear here."
                )

                # Crop distribution table
                community_table_output = gr.Dataframe(
                 label="Crop Distribution",
                 interactive=False
                )

                # Crop distribution chart
                community_chart_output = gr.Plot(
                 label="Land Allocation Chart"
                )


                # Connect the save button
                save_community_button.click(

                 fn=save_community_record,

                 inputs=[
                 farmer_code_input,
                 village_input,
                 community_season_input,
                 total_land_input,
                 community_crop_input,
                 allocated_area_input
                ],

                 outputs=community_status

                )


                # Connect the refresh button
                refresh_analysis_button.click(

                 fn=refresh_community_dashboard,

                 inputs=[
                 analysis_season_input, discussion_threshold_input
                 ],

                 outputs=[
                 community_summary_output,
                 community_table_output,
                 community_chart_output
                 ]

               )
         # STEP 4: Connect the button to our function

        submit_button.click(

        fn=generate_recommendations,

        inputs=[
            soil_input,
            season_input,
            rainfall_input,
            water_input
        ],

        outputs=[result_display, report_file]

    )


# STEP 5: Launch the application
if __name__ == "__main__":

    is_production = (
        os.getenv("APP_ENV", "development") == "production"
    )

    username = os.getenv("FARMVISTA_USERNAME")
    password = os.getenv("FARMVISTA_PASSWORD")

    # Require login credentials in production
    if is_production and not (username and password):
        raise RuntimeError(
            "Missing FarmVista deployment credentials."
        )

    app_auth = (
        (username, password)
        if username and password
        else None
    )

    port = int(os.getenv("PORT", "7860"))

    demo.launch(
        server_name=(
            "0.0.0.0" if is_production else "127.0.0.1"
        ),
        server_port=port,
        auth=app_auth
    )