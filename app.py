
# ==========================================
# FARMVISTA - MAIN WEB APPLICATION
# SQLite Farmer Login and Recommendation History
# ==========================================

import os
import json
import gradio as gr
import pandas as pd
import plotly.express as px

from crop_recommender import recommend_crops
from pdf_report import create_pdf_report
from ai_assistant import ask_farmvista

from community_analysis import (
    add_crop_allocation,
    analyze_community
)

from database import (
    create_tables,
    register_farmer,
    login_farmer,
    save_recommendation,
    get_recommendation_history
)


# Create database tables
create_tables()


# ==========================================
# FORMAT ONE RECOMMENDATION
# ==========================================

def format_crop_results(results):

    output = [
        "## Ranked Crop Candidates",
        (
            "> The following scores represent relative model "
            "scores, not guaranteed crop suitability or yield."
        )
    ]

    if isinstance(results, str):
        try:
            results = json.loads(results)
        except (ValueError, TypeError):
            return results

    if isinstance(results, dict):
        results = [results]

    if not isinstance(results, list):
        return "No valid crop recommendations found."

    for position, result in enumerate(results, start=1):

        if not isinstance(result, dict):
            continue

        crop = result.get("crop", "Unknown crop")
        category = result.get("category", "Not available")
        score = result.get("score", 0)

        try:
            score_text = f"{float(score):.2f}%"
        except (ValueError, TypeError):
            score_text = str(score)

        output.append(f"### {position}. {crop}")
        output.append(f"**Category:** {category}")
        output.append(f"**Relative model score:** {score_text}")
        output.append(
            f"**Description:** {result.get('description', 'Not available')}"
        )
        output.append(
            f"**Cultivation notes:** "
            f"{result.get('cultivation_notes', 'Not available')}"
        )
        output.append(
            f"**Regional note:** "
            f"{result.get('regional_note', 'Not available')}"
        )

        source_url = result.get("source_url")

        if source_url:
            output.append(
                f"**Agricultural reference:** [View source]({source_url})"
            )

        output.append("---")

    output.append(
        "**Disclaimer:** FarmVista is an educational "
        "decision-support prototype. Verify local conditions "
        "and consult agricultural experts before sowing."
    )

    return "\n\n".join(output)


# ==========================================
# DISPLAY PREVIOUS RECOMMENDATION HISTORY
# ==========================================

def display_recommendation_history(farmer_id):

    history = get_recommendation_history(farmer_id)

    if not history:
        return (
            "## Your Crop Recommendations\n\n"
            "You do not have any previous recommendations yet. "
            "Go to the Farm Conditions tab to generate your first "
            "recommendation."
        )

    output = [
        "# Your Previous Crop Recommendations",
        f"**Total recommendation records:** {len(history)}",
        "---"
    ]

    for index, record in enumerate(history, start=1):

        output.append(
            f"## Recommendation {index}"
        )

        output.append(
            f"**Date and time:** {record.get('created_at', 'Not available')}"
        )

        output.append(
            f"**Soil Type:** {record.get('soil_type', 'Not available')}"
        )

        output.append(
            f"**Growing Season:** {record.get('season', 'Not available')}"
        )

        output.append(
            f"**Rainfall:** {record.get('rainfall', 'Not available')}"
        )

        output.append(
            f"**Water Availability:** "
            f"{record.get('water_availability', 'Not available')}"
        )

        saved_results = record.get("recommended_crops", "[]")

        try:
            saved_results = json.loads(saved_results)
        except (ValueError, TypeError):
            saved_results = []

        output.append(format_crop_results(saved_results))
        output.append("\n---")

    return "\n\n".join(output)


# ==========================================
# FARMER REGISTRATION AND LOGIN
# ==========================================

def register_user(name, password):

    farmer_id, message = register_farmer(name, password)

    if farmer_id:

        return (
            message,
            gr.update(visible=False),
            gr.update(visible=True),
            farmer_id,
            (
                "## Welcome to FarmVista!\n\n"
                "Your account has been created successfully. "
                "Generate your first crop recommendation "
                "from the Farm Conditions tab."
            ),
            None
        )

    return (
        message,
        gr.update(visible=True),
        gr.update(visible=False),
        None,
        "Please log in to access your recommendations.",
        None
    )


def login_user(name, password):

    farmer_id = login_farmer(name, password)

    if farmer_id:

        # Retrieve this farmer's previous recommendations
        previous_results = display_recommendation_history(farmer_id)

        return (
            "Login successful! Welcome back to FarmVista.",
            gr.update(visible=False),
            gr.update(visible=True),
            farmer_id,
            previous_results,
            None
        )

    return (
        "Invalid farmer name or password.",
        gr.update(visible=True),
        gr.update(visible=False),
        None,
        "Please log in to access your recommendations.",
        None
    )


# ==========================================
# CROP RECOMMENDATION FUNCTION
# ==========================================

def generate_recommendations(
    soil_type,
    season,
    rainfall,
    water_availability,
    farmer_id
):

    if farmer_id is None:
        return "Please log in first.", None

    # Generate recommendations using existing model
    results = recommend_crops(
        soil_type=soil_type,
        season=season,
        rainfall=rainfall,
        water_availability=water_availability
    )

    # Save recommendation under the logged-in farmer
    saved = save_recommendation(
        farmer_id,
        soil_type,
        season,
        rainfall,
        water_availability,
        results
    )

    # Prepare recommendation output
    output = format_crop_results(results)

    if not saved:
        output += (
            "\n\n**Warning:** The recommendations were generated, "
            "but saving them to your history failed."
        )

    # PDF report generation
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

    return output, pdf_path


# ==========================================
# COMMUNITY RECORD FUNCTION
# ==========================================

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


# ==========================================
# COMMUNITY DASHBOARD FUNCTION
# ==========================================

def refresh_community_dashboard(
    selected_season,
    discussion_threshold
):

    results = analyze_community(
        selected_season,
        discussion_threshold
    )

    distribution = results["crop_distribution"]
    summary = results["summary"]

    if distribution.empty:

        return (
            "No community records are available for this season.",
            pd.DataFrame(),
            None
        )

    summary_text = f"""
## Community Summary — {selected_season}

**Participating farmers:** {summary['total_farmers']}

**Reported total land:** {summary['total_reported_land']} acres

**Total crop allocation:** {summary['total_allocated_area']} acres

*A farmer may cultivate more than one crop, so farmer-share
percentages can overlap.*
"""

    summary_text += f"""
## Crop Concentration Observation

{results['concentration_note']}

**Largest crop allocation:** {summary['top_crop']}

**Land share:** {summary['top_crop_land_share']:.2f}%
"""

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


# ==========================================
# GRADIO APPLICATION
# ==========================================

with gr.Blocks(
    title="FarmVista - Crop Recommendation System"
) as demo:

    # Track logged-in farmer
    farmer_id_state = gr.State(None)

    # ======================================
    # LOGIN AND REGISTRATION SCREEN
    # ======================================

    with gr.Column(visible=True) as auth_view:

        gr.Markdown("""
        # 🌱 FarmVista
        ### Farmer Login and Registration

        Welcome to FarmVista. Log in or create your farmer account.
        """)

        with gr.Tabs():

            with gr.Tab("Login"):

                login_name = gr.Textbox(
                    label="Farmer Name",
                    placeholder="Enter your farmer name"
                )

                login_password = gr.Textbox(
                    label="Password",
                    type="password",
                    placeholder="Enter your password"
                )

                login_button = gr.Button(
                    "Login",
                    variant="primary"
                )

            with gr.Tab("Register"):

                register_name = gr.Textbox(
                    label="Farmer Name",
                    placeholder="Choose your farmer name"
                )

                register_password = gr.Textbox(
                    label="Password",
                    type="password",
                    placeholder="Create your password"
                )

                register_button = gr.Button(
                    "Register",
                    variant="primary"
                )

        auth_message = gr.Markdown()

    # ======================================
    # MAIN FARMVISTA APPLICATION
    # ======================================

    with gr.Column(visible=False) as app_view:

        gr.Markdown("""
        # 🌱 FarmVista

        ### AI-Assisted Crop Recommendation System

        Enter your agricultural conditions to explore
        suitable crop candidates.
        """)

        with gr.Tabs():

            # ==================================
            # TAB 1: FARM CONDITIONS
            # ==================================

            with gr.Tab("Farm Conditions"):

                gr.Markdown("## Enter Your Farm Conditions")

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

                season_input = gr.Dropdown(
                    choices=[
                        "Kharif",
                        "Rabi",
                        "Zaid"
                    ],
                    value="Kharif",
                    label="Growing Season"
                )

                rainfall_input = gr.Dropdown(
                    choices=[
                        "Low",
                        "Medium",
                        "High"
                    ],
                    value="Medium",
                    label="Rainfall Level"
                )

                water_input = gr.Dropdown(
                    choices=[
                        "Low",
                        "Medium",
                        "High"
                    ],
                    value="High",
                    label="Water Availability"
                )

                submit_button = gr.Button(
                    "Generate Recommendations",
                    variant="primary"
                )

            # ==================================
            # TAB 2: CROP RESULTS
            # ==================================

            with gr.Tab("Crop Results"):

                gr.Markdown(
                    "## Your Crop Recommendations and History"
                )

                result_display = gr.Markdown(
                    "Your recommendations will appear here "
                    "after you log in."
                )

                report_file = gr.File(
                    label="Download FarmVista PDF Report"
                )

            # ==================================
            # TAB 3: AI ASSISTANT
            # ==================================

            with gr.Tab("Ask FarmVista AI"):

                gr.Markdown("""
                ## 🌾 Ask FarmVista AI

                Ask questions about your crop recommendations,
                cultivation information and agricultural conditions.

                First select your farm conditions in the
                Farm Conditions tab.
                """)

                question_input = gr.Textbox(
                    label="Ask your question",
                    placeholder="Why has FarmVista ranked Paddy first?",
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

            # ==================================
            # TAB 4: COMMUNITY ANALYSIS
            # ==================================

            with gr.Tab("Community Analysis"):

                gr.Markdown("""
                # Community Crop Analysis

                Record participating farmers' crop plans and
                understand the distribution of agricultural
                land across different crops.

                **Note:** This module is intended for use by
                a village coordinator or project team.
                """)

                with gr.Row():

                    # LEFT COLUMN: Farmer data entry

                    with gr.Column():

                        gr.Markdown(
                            "### Enter Farmer Information"
                        )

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

                        gr.Markdown(
                            "### Community Dashboard"
                        )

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

                        community_table_output = gr.Dataframe(
                            label="Crop Distribution",
                            interactive=False
                        )

                        community_chart_output = gr.Plot(
                            label="Land Allocation Chart"
                        )

                # Save community record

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

                # Refresh community dashboard

                refresh_analysis_button.click(
                    fn=refresh_community_dashboard,
                    inputs=[
                        analysis_season_input,
                        discussion_threshold_input
                    ],
                    outputs=[
                        community_summary_output,
                        community_table_output,
                        community_chart_output
                    ]
                )

    # ======================================
    # LOGIN CONNECTION
    # ======================================

    login_button.click(
        fn=login_user,
        inputs=[
            login_name,
            login_password
        ],
        outputs=[
            auth_message,
            auth_view,
            app_view,
            farmer_id_state,
            result_display,
            report_file
        ]
    )

    # ======================================
    # REGISTRATION CONNECTION
    # ======================================

    register_button.click(
        fn=register_user,
        inputs=[
            register_name,
            register_password
        ],
        outputs=[
            auth_message,
            auth_view,
            app_view,
            farmer_id_state,
            result_display,
            report_file
        ]
    )

    # ======================================
    # RECOMMENDATION BUTTON CONNECTION
    # ======================================

    submit_button.click(
        fn=generate_recommendations,
        inputs=[
            soil_input,
            season_input,
            rainfall_input,
            water_input,
            farmer_id_state
        ],
        outputs=[
            result_display,
            report_file
        ]
    )


# ==========================================
# LAUNCH APPLICATION
# ==========================================

if __name__ == "__main__":

    is_production = (
        os.getenv("APP_ENV", "development") == "production"
    )

    port = int(os.getenv("PORT", "7860"))

    demo.launch(
        server_name=(
            "0.0.0.0" if is_production else "127.0.0.1"
        ),
        server_port=port
    )