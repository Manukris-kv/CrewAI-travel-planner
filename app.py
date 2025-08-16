import streamlit as st
import os
import json
import re
from main import create_travel_crew, JSON_SCHEMA_STR

st.set_page_config(page_title="AI Travel Planner", layout="centered")

def parse_llm_output_to_json(output: str) -> dict:
    """Parse JSON from LLM output, handling markdown code blocks."""
    pattern = r"```json\s*({.*?})\s*```"
    match = re.search(pattern, output.strip(), re.DOTALL)
    
    if match:
        return json.loads(match.group(1))
    return json.loads(output.strip())

def display_travel_plan(plan_json_str: str, destination: str):
    """Display travel plan in structured format."""
    try:
        data = parse_llm_output_to_json(plan_json_str)

        # Header
        st.markdown(f"""
        <div style='text-align: center; padding: 20px; background: linear-gradient(135deg, #2C3E50 0%, #34495E 100%); 
                    border-radius: 10px; margin-bottom: 30px; color: white; box-shadow: 0 4px 15px rgba(0,0,0,0.3);'>
            <h1>✈️ Your Trip to {destination}</h1>
            <h3>{data.get('duration', 0)} Days • ${data.get('total_estimated_cost', 0):,.2f} Budget</h3>
        </div>
        """, unsafe_allow_html=True)

        # Itinerary
        st.markdown("## 📅 Daily Itinerary")
        for day_plan in data.get("itinerary", []):
            # Day header with timeline style
            st.markdown(f"""
            <div style='background: linear-gradient(90deg, #3498DB 0%, #2C3E50 100%); 
                        padding: 15px; border-radius: 10px; margin: 20px 0 10px 0; 
                        box-shadow: 0 3px 15px rgba(52, 152, 219, 0.3);'>
                <h2 style='margin: 0; color: white; text-align: center;'>
                    📍 Day {day_plan['day']}
                </h2>
            </div>
            """, unsafe_allow_html=True)
            
            # Activities in timeline format
            for idx, activity in enumerate(day_plan.get('activities', [])):
                st.markdown(f"""
                <div style='display: flex; align-items: flex-start; margin: 15px 0; padding: 0;'>
                    <div style='background: #E74C3C; width: 12px; height: 12px; border-radius: 50%; 
                                margin-right: 20px; margin-top: 8px; box-shadow: 0 0 0 4px #2C3E50;'></div>
                    <div style='flex: 1; background: linear-gradient(135deg, #2C3E50 0%, #34495E 100%); 
                                padding: 20px; border-radius: 8px; position: relative;
                                border-left: 3px solid #E74C3C; box-shadow: 0 2px 10px rgba(0,0,0,0.4);'>
                        <h3 style='margin: 0 0 8px 0; color: #3498DB; font-size: 1.3em;'>
                            {activity['name']}
                        </h3>
                        <p style='margin: 5px 0 10px 0; color: #BDC3C7; line-height: 1.4; font-size: 0.95em;'>
                            {activity['details']}
                        </p>
                        <p style='margin: 5px 0 10px 0; color: #BDC3C7; line-height: 1.4; font-size: 0.95em;'>
                            Travel: {activity['travel']}
                        </p>
                        <div style='display: flex; align-items: center; justify-content: space-between;'>
                            <span style='color: #95A5A6; font-size: 0.9em;'>💰 Estimated Cost</span>
                            <span style='color: #27AE60; font-weight: bold; font-size: 1.1em;'>
                                ${activity['estimated_cost']:,.2f}
                            </span>
                        </div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            # Add connecting line between days (except for the last day)
            if day_plan != data.get("itinerary", [])[-1]:
                st.markdown("""
                <div style='display: flex; justify-content: center; margin: 20px 0;'>
                    <div style='width: 2px; height: 30px; background: linear-gradient(180deg, #E74C3C 0%, #3498DB 100%);'></div>
                </div>
                """, unsafe_allow_html=True)

        # Cost Breakdown
        st.markdown("## 💰 Cost Breakdown")
        cost_data = data.get("cost_breakdown", {})
        
        # Calculate daily activity costs for verification
        daily_activity_total = 0
        for day_plan in data.get("itinerary", []):
            for activity in day_plan.get('activities', []):
                daily_activity_total += activity.get('estimated_cost', 0)
        
        # Display costs in organized sections
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 🛫 Travel & Stay")
            for category in ['flights', 'accommodation', 'local_transportation']:
                if category in cost_data:
                    st.metric(
                        category.replace('_', ' ').title(), 
                        f"${cost_data[category]:,.2f}",
                        help=f"Estimated {category.replace('_', ' ')} costs"
                    )
        
        with col2:
            st.markdown("### 🍽️ Daily Expenses")
            for category in ['food_and_drinks', 'activities_total', 'miscellaneous']:
                if category in cost_data:
                    display_name = category.replace('_', ' ').title()
                    if category == 'activities_total':
                        # Show comparison with calculated total
                        help_text = f"Sum of daily activities: ${daily_activity_total:,.2f}"
                        delta = cost_data[category] - daily_activity_total if daily_activity_total > 0 else None
                        st.metric(
                            display_name, 
                            f"${cost_data[category]:,.2f}",
                            delta=f"${delta:,.2f}" if delta else None,
                            help=help_text
                        )
                    else:
                        st.metric(display_name, f"${cost_data[category]:,.2f}")
        
        # Total cost with breakdown verification and budget check
        total_breakdown = sum(cost_data.values())
        reported_total = data.get('total_estimated_cost', 0)
        user_budget = data.get('budget', budget)  # Get budget from data or fallback to input
        
        st.markdown("---")
        
        # Budget Analysis Section
        budget_difference = user_budget - reported_total
        if budget_difference < 0:
            budget_status = "over"
            budget_color = "#E74C3C"
            budget_icon = "⚠️"
            budget_message = f"Over budget by ${abs(budget_difference):,.2f}"
        elif budget_difference > 100:  # Significant under-budget
            budget_status = "under"
            budget_color = "#F39C12"
            budget_icon = "💡"
            budget_message = f"${budget_difference:,.2f} remaining for upgrades"
        else:
            budget_status = "within"
            budget_color = "#27AE60"
            budget_icon = "✅"
            budget_message = "Within budget range"
        
        # Display budget status prominently
        st.markdown(f"""
        <div style='background: {budget_color}20; border: 2px solid {budget_color}; 
                    padding: 15px; border-radius: 10px; text-align: center; margin: 15px 0;'>
            <h3 style='margin: 0; color: {budget_color};'>
                {budget_icon} Budget Status: {budget_message}
            </h3>
            <p style='margin: 5px 0 0 0; color: #BDC3C7;'>
                Budget: ${user_budget:,.2f} | Estimated: ${reported_total:,.2f}
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Cost breakdown metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("**Breakdown Sum**", f"${total_breakdown:,.2f}", help="Sum of all cost categories")
        with col2:
            st.metric("**Estimated Total**", f"${reported_total:,.2f}", help="Total from AI calculation")
        with col3:
            st.metric("**Your Budget**", f"${user_budget:,.2f}", 
                     delta=f"${budget_difference:,.2f}" if budget_difference != 0 else "Perfect match",
                     delta_color="inverse" if budget_difference < 0 else "normal")
        
        # Show discrepancy if exists
        if abs(total_breakdown - reported_total) > 1:
            st.warning(f"⚠️ Cost calculation discrepancy: ${abs(total_breakdown - reported_total):,.2f}")
        
        # Budget recommendations
        if budget_status == "over":
            st.error("💸 **Budget Exceeded** - Consider the money-saving tips below or adjust your itinerary")
        elif budget_status == "under":
            st.info(f"💰 **Room for Upgrades** - You have ${budget_difference:,.2f} left for better hotels or additional activities")
        else:
            st.success("🎯 **Perfect Budget Fit** - Your trip is well-planned within budget!")

        # Recommendations
        st.markdown("## 🏨 Recommendations")
        for rec in data.get("recommended_hotels_activities", []):
            st.info(f"**{rec.get('name')}** ({rec.get('type')}): {rec.get('details')}")

        # Tips
        st.markdown("## 💡 Money-Saving Tips")
        for tip in data.get("cost_saving_tips", []):
            st.success(f"💡 {tip}")

    except Exception as e:
        st.error(f"Error parsing travel plan: {e}")
        with st.expander("Raw Output"):
            st.code(plan_json_str)

def display_agent_conversation(conversation_log):
    """Display agent conversation in structured format."""
    if not conversation_log:
        st.info("No conversation log available.")
        return
    
    st.markdown("## 🤖 Agent Collaboration")
    
    for i, message in enumerate(conversation_log):
        agent_name = message.get('agent', 'Unknown Agent')
        content = message.get('content', '')
        
        # Agent color coding
        color = "#E74C3C" if "Planner" in agent_name else "#1ABC9C"
        bg_color = "#2C3E50" if "Planner" in agent_name else "#34495E"
        icon = "🗺️" if "Planner" in agent_name else "💰"
        
        # Check if content is JSON
        is_json = False
        formatted_content = content
        try:
            if content.strip().startswith('{') and content.strip().endswith('}'):
                json_data = json.loads(content)
                formatted_content = json.dumps(json_data, indent=2)
                is_json = True
        except:
            # If it contains JSON within text, try to extract and format it
            json_pattern = r'(\{.*\})'
            json_match = re.search(json_pattern, content, re.DOTALL)
            if json_match:
                try:
                    json_data = json.loads(json_match.group(1))
                    formatted_json = json.dumps(json_data, indent=2)
                    formatted_content = content.replace(json_match.group(1), f"\n\n```json\n{formatted_json}\n```")
                    is_json = True
                except:
                    pass
        
        st.markdown(f"""
        <div style='background: {bg_color}; border-left: 4px solid {color}; padding: 15px; 
                    margin: 10px 0; border-radius: 0 8px 8px 0; box-shadow: 0 3px 10px rgba(0,0,0,0.4);'>
            <h4 style='margin: 0 0 10px 0; color: {color};'>{icon} {agent_name}</h4>
        """, unsafe_allow_html=True)
        
        if is_json:
            # Display JSON content with syntax highlighting
            st.markdown("**Response:**")
            if formatted_content.startswith('{'):
                # Pure JSON
                st.json(json.loads(formatted_content))
            else:
                # Mixed content with JSON
                st.markdown(formatted_content)
        else:
            # Display regular text content
            st.markdown(f"""
            <div style='background: #1a1a1a; padding: 10px; border-radius: 5px; font-family: monospace; 
                        font-size: 0.9em; max-height: 300px; overflow-y: auto; color: #BDC3C7; 
                        border: 1px solid #34495E;'>
                {content[:1000]}{'...' if len(content) > 1000 else ''}
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("</div>", unsafe_allow_html=True)

# Main UI
st.markdown("""
<style>
/* Dark theme styling */
.stApp {
    background-color: #0E1117;
}

.stButton>button {
    background: linear-gradient(135deg, #2C3E50 0%, #34495E 100%);
    color: white; border: none; padding: 12px 24px; border-radius: 8px;
    font-weight: bold; width: 100%; transition: transform 0.2s;
    box-shadow: 0 4px 15px rgba(0,0,0,0.3);
}
.stButton>button:hover { 
    transform: translateY(-2px); 
    background: linear-gradient(135deg, #34495E 0%, #2C3E50 100%);
}

/* Sidebar styling */
.css-1d391kg {
    background-color: #1E2329;
}

/* Metric styling */
.metric-container {
    background: linear-gradient(135deg, #2C3E50 0%, #34495E 100%);
    padding: 15px;
    border-radius: 8px;
    margin: 5px 0;
    box-shadow: 0 2px 10px rgba(0,0,0,0.5);
}

/* Info and success boxes */
.stAlert > div {
    background-color: #1a1a2e !important;
    border: 1px solid #34495E !important;
    color: #BDC3C7 !important;
}

/* Expanderт styling */
.streamlit-expanderHeader {
    background-color: #2C3E50 !important;
    color: white !important;
}
</style>
""", unsafe_allow_html=True)

st.title("✈️ AI Travel Planner")
st.markdown("*Plan your perfect trip with intelligent AI agents*")

# Sidebar inputs
with st.sidebar:
    st.header("🗺️ Trip Configuration")
    destination = st.text_input("📍 Where to?", "Paris", help="Enter your dream destination")
    duration = st.number_input("📅 How many days?", min_value=1, max_value=30, value=3)
    budget = st.number_input("💰 Total budget ($)", min_value=100, value=1000, step=100)
    
    st.markdown("---")
    if not os.getenv("OPENAI_API_KEY"):
        st.error("⚠️ OpenAI API key required!")

# Planning button
if st.button("🚀 Plan My Trip!", disabled=not os.getenv("OPENAI_API_KEY")):
    with st.spinner(f"🤖 AI agents are planning your {duration}-day trip to {destination}..."):
        try:
            travel_crew = create_travel_crew(destination, duration, budget)
            result = travel_crew.kickoff()
            
            final_output = result.raw if hasattr(result, 'raw') else str(result)
            
            # Extract agent conversations
            conversation_log = []
            if hasattr(result, 'tasks_output'):
                for task_output in result.tasks_output:
                    agent_role = task_output.agent.role if hasattr(task_output.agent, 'role') else "Unknown Agent"
                    content = task_output.raw if hasattr(task_output, 'raw') else str(task_output)
                    conversation_log.append({"agent": agent_role, "content": content})
            
            st.session_state.update({
                'travel_plan': final_output,
                'conversation_log': conversation_log,
                'destination': destination
            })
            
        except Exception as e:
            st.error(f"❌ Planning failed: {str(e)}")

# Display results
if 'travel_plan' in st.session_state:
    display_travel_plan(st.session_state['travel_plan'], st.session_state.get('destination', ''))
    
    with st.expander("🗣️ View Agent Collaboration"):
        display_agent_conversation(st.session_state.get('conversation_log', []))